"""
Main content generator that orchestrates AI content creation with compliance checking.
"""

import openai
import logging
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

from .templates import (
    ContentTemplate, BlogPostTemplate, ReviewTemplate, 
    EmailTemplate, SocialMediaTemplate
)
from .compliance import ComplianceChecker, ComplianceIssue
from ..shared.models import Content, Opportunity, ContentType
from ..shared.database import Database

logger = logging.getLogger(__name__)


class ContentGenerator:
    """Main content generation system with AI and compliance integration."""
    
    def __init__(
        self, 
        database: Database,
        openai_api_key: str,
        compliance_config: Optional[Dict[str, Any]] = None,
        rate_limit_delay: float = 1.0
    ):
        """
        Initialize the content generator.
        
        Args:
            database: Database instance for storing content
            openai_api_key: OpenAI API key for content generation
            compliance_config: Configuration for compliance checking
            rate_limit_delay: Delay between API calls to respect rate limits
        """
        self.database = database
        self.openai_client = openai.OpenAI(api_key=openai_api_key)
        self.compliance_checker = ComplianceChecker(compliance_config)
        self.rate_limit_delay = rate_limit_delay
        
        # Initialize content templates
        self.templates = {
            'blog_post': BlogPostTemplate(),
            'product_review': ReviewTemplate(),
            'email_copy': EmailTemplate(),
            'social_media': SocialMediaTemplate()
        }
        
        self.last_api_call = 0
        
        logger.info("ContentGenerator initialized with AI and compliance systems")
    
    def generate_content(
        self, 
        opportunity: Opportunity, 
        content_type: str = "blog_post",
        custom_context: Optional[Dict[str, Any]] = None
    ) -> Optional[Content]:
        """
        Generate content for a given opportunity.
        
        Args:
            opportunity: The opportunity to generate content for
            content_type: Type of content to generate
            custom_context: Additional context for content generation
        
        Returns:
            Generated content object or None if generation fails
        """
        try:
            logger.info(f"Starting content generation for '{opportunity.keyword}' ({content_type})")
            
            # Prepare context for content generation
            context = self._prepare_context(opportunity, custom_context)
            
            # Get appropriate template
            template = self.templates.get(content_type)
            if not template:
                logger.error(f"Unknown content type: {content_type}")
                return None
            
            # Generate AI content
            ai_content = self._generate_ai_content(opportunity.keyword, template, context)
            if not ai_content:
                return None
            
            # Format content using template
            formatted_content = template.format_content(ai_content, context)
            
            # Add required disclosures
            content_with_disclosures = self._add_disclosures(
                formatted_content['content'], 
                template.get_required_disclosures()
            )
            
            # Perform compliance check
            compliance_issues = self.compliance_checker.check_content(
                content_with_disclosures, content_type
            )
            
            # Handle compliance issues
            if compliance_issues:
                content_with_disclosures = self._handle_compliance_issues(
                    content_with_disclosures, compliance_issues
                )
            
            # Create content object
            content = Content(
                opportunity_id=opportunity.id,
                title=formatted_content['title'],
                content_type=ContentType(content_type),
                body=content_with_disclosures,
                meta_description=formatted_content['meta_description'],
                keywords=[opportunity.keyword] + context.get('related_keywords', [])[:5],
                has_disclosure=True,
                metadata={
                    'ai_model': 'gpt-4',
                    'template_used': content_type,
                    'compliance_check': self.compliance_checker.get_compliance_summary(compliance_issues),
                    'generation_context': context,
                    'word_count': len(content_with_disclosures.split()),
                    'estimated_reading_time': max(1, len(content_with_disclosures.split()) // 200)
                }
            )
            
            # Save to database
            self.database.save_content(content)
            
            logger.info(
                f"Successfully generated {len(content_with_disclosures.split())} word "
                f"{content_type} for '{opportunity.keyword}'"
            )
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating content for '{opportunity.keyword}': {e}")
            return None
    
    def _prepare_context(
        self, 
        opportunity: Opportunity, 
        custom_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Prepare context data for content generation."""
        context = {
            'keyword': opportunity.keyword,
            'search_volume': opportunity.search_volume,
            'competition_score': opportunity.competition_score,
            'commercial_intent': opportunity.commercial_intent,
            'estimated_revenue': opportunity.estimated_revenue,
            'confidence_score': opportunity.confidence_score
        }
        
        # Extract data from opportunity metadata
        if opportunity.metadata:
            data_sources = opportunity.metadata.get('data_sources', {})
            
            # Add trends data
            trends_data = data_sources.get('trends', {})
            context['related_keywords'] = trends_data.get('related_keywords', [])
            context['trend_direction'] = trends_data.get('trend_direction', 'stable')
            
            # Add e-commerce data
            ecommerce_data = data_sources.get('ecommerce', {})
            context['avg_price'] = ecommerce_data.get('avg_price', 0)
            context['commission_rate'] = ecommerce_data.get('commission_rate', 5)
            context['top_platforms'] = ecommerce_data.get('top_platforms', [])
            
            # Add social media data
            social_data = data_sources.get('social', {})
            context['engagement_rate'] = social_data.get('engagement_rate', 0.05)
        
        # Merge with custom context
        if custom_context:
            context.update(custom_context)
        
        return context
    
    def _generate_ai_content(
        self, 
        keyword: str, 
        template: ContentTemplate, 
        context: Dict[str, Any]
    ) -> Optional[str]:
        """Generate content using OpenAI API."""
        try:
            # Rate limiting
            self._enforce_rate_limit()
            
            # Generate prompt using template
            prompt = template.generate_prompt(keyword, context)
            
            # Call OpenAI API
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert content writer specializing in SEO-optimized, valuable content that helps readers make informed decisions. Always prioritize providing genuine value over promotional content. Be honest, helpful, and compliant with FTC guidelines."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=3000,
                temperature=0.7,
                top_p=1.0,
                frequency_penalty=0.1,
                presence_penalty=0.1
            )
            
            ai_content = response.choices[0].message.content.strip()
            
            logger.info(f"Generated {len(ai_content)} characters of AI content for '{keyword}'")
            return ai_content
            
        except Exception as e:
            logger.error(f"Error generating AI content for '{keyword}': {e}")
            return None
    
    def _enforce_rate_limit(self):
        """Enforce rate limiting between API calls."""
        elapsed = time.time() - self.last_api_call
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_api_call = time.time()
    
    def _add_disclosures(self, content: str, disclosures: List[str]) -> str:
        """Add required legal disclosures to content."""
        if not disclosures:
            return content
        
        # Add disclosures at the beginning
        disclosure_text = "\n".join(disclosures)
        disclosure_section = f"\n\n**Disclosure:** {disclosure_text}\n\n"
        
        # Insert after the first paragraph or at the beginning
        lines = content.split('\n')
        if len(lines) > 2:
            # Find first substantial paragraph
            insert_index = 0
            for i, line in enumerate(lines):
                if len(line.strip()) > 50:  # Substantial content
                    insert_index = i + 1
                    break
            
            lines.insert(insert_index, disclosure_section)
            return '\n'.join(lines)
        else:
            return disclosure_section + content
    
    def _handle_compliance_issues(
        self, 
        content: str, 
        issues: List[ComplianceIssue]
    ) -> str:
        """Handle compliance issues in generated content."""
        # Count severe issues
        errors = [issue for issue in issues if issue.severity == 'error']
        warnings = [issue for issue in issues if issue.severity == 'warning']
        
        if errors:
            logger.warning(f"Found {len(errors)} compliance errors, attempting fixes")
            # Try automatic fixes
            content = self.compliance_checker.fix_compliance_issues(content, errors)
        
        if warnings:
            logger.info(f"Found {len(warnings)} compliance warnings")
        
        # Log all issues for review
        for issue in issues:
            logger.log(
                logging.WARNING if issue.severity == 'error' else logging.INFO,
                f"Compliance {issue.severity}: {issue.message}"
            )
        
        return content
    
    def generate_content_batch(
        self, 
        opportunities: List[Opportunity],
        content_types: List[str] = None,
        max_concurrent: int = 3
    ) -> List[Content]:
        """
        Generate content for multiple opportunities.
        
        Args:
            opportunities: List of opportunities to generate content for
            content_types: List of content types to generate for each opportunity
            max_concurrent: Maximum number of concurrent generations
        
        Returns:
            List of generated content objects
        """
        if not content_types:
            content_types = ['blog_post']
        
        generated_content = []
        
        for opportunity in opportunities:
            for content_type in content_types:
                try:
                    content = self.generate_content(opportunity, content_type)
                    if content:
                        generated_content.append(content)
                        
                    # Rate limiting between generations
                    time.sleep(self.rate_limit_delay)
                    
                except Exception as e:
                    logger.error(
                        f"Error generating {content_type} for opportunity "
                        f"'{opportunity.keyword}': {e}"
                    )
        
        logger.info(f"Generated {len(generated_content)} pieces of content")
        return generated_content
    
    def regenerate_content(
        self, 
        content_id: str, 
        feedback: Optional[str] = None
    ) -> Optional[Content]:
        """
        Regenerate content with optional feedback.
        
        Args:
            content_id: ID of content to regenerate
            feedback: Optional feedback for improvement
        
        Returns:
            Regenerated content or None if not found
        """
        try:
            # In a real implementation, we'd fetch the original content
            # For now, this is a placeholder for the regeneration logic
            logger.info(f"Regenerating content {content_id} with feedback: {feedback}")
            
            # This would involve:
            # 1. Fetching original content and opportunity
            # 2. Modifying the generation context based on feedback
            # 3. Regenerating with improved prompts
            # 4. Saving the new version
            
            return None
            
        except Exception as e:
            logger.error(f"Error regenerating content {content_id}: {e}")
            return None
    
    def get_content_analytics(self, content_id: str) -> Dict[str, Any]:
        """
        Get analytics and performance data for generated content.
        
        Args:
            content_id: ID of the content
        
        Returns:
            Analytics dictionary
        """
        try:
            # This would fetch performance metrics from the database
            # and provide insights on content performance
            
            return {
                'content_id': content_id,
                'performance_score': 0.0,
                'engagement_metrics': {},
                'revenue_attribution': 0.0,
                'suggestions': []
            }
            
        except Exception as e:
            logger.error(f"Error getting analytics for content {content_id}: {e}")
            return {}