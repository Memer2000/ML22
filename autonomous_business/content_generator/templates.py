"""
Content templates for different types of generated content.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class ContentTemplate(ABC):
    """Abstract base class for content templates."""
    
    @abstractmethod
    def generate_prompt(self, keyword: str, context: Dict[str, Any]) -> str:
        """Generate AI prompt for this content type."""
        pass
    
    @abstractmethod
    def format_content(self, ai_content: str, context: Dict[str, Any]) -> Dict[str, str]:
        """Format AI-generated content into structured output."""
        pass
    
    @abstractmethod
    def get_required_disclosures(self) -> List[str]:
        """Get required legal/compliance disclosures for this content type."""
        pass


class BlogPostTemplate(ContentTemplate):
    """Template for blog post content generation."""
    
    def generate_prompt(self, keyword: str, context: Dict[str, Any]) -> str:
        """Generate blog post prompt."""
        search_volume = context.get('search_volume', 0)
        competition = context.get('competition_score', 0)
        related_keywords = context.get('related_keywords', [])
        
        prompt = f"""
Write a comprehensive, SEO-optimized blog post about "{keyword}".

Requirements:
- Target keyword: {keyword}
- Search volume: {search_volume:,} monthly searches
- Competition level: {competition:.2f} (0-1 scale)
- Related keywords to include: {', '.join(related_keywords[:5])}

Content Guidelines:
1. Write a compelling, click-worthy title (60 characters max)
2. Create an engaging meta description (150-160 characters)
3. Structure with clear H2 and H3 headings
4. Include 1,500-2,500 words of valuable, actionable content
5. Use natural keyword integration (avoid keyword stuffing)
6. Include practical tips, examples, or case studies
7. Write in a conversational, helpful tone
8. Include a strong call-to-action at the end

Format your response as:
TITLE: [Your title here]
META_DESCRIPTION: [Your meta description here]
CONTENT: [Your full blog post content here]

Focus on providing genuine value to readers while naturally incorporating opportunities for affiliate recommendations where relevant.
"""
        return prompt
    
    def format_content(self, ai_content: str, context: Dict[str, Any]) -> Dict[str, str]:
        """Format AI blog post content."""
        lines = ai_content.strip().split('\n')
        
        title = ""
        meta_description = ""
        content = ""
        
        current_section = None
        content_lines = []
        
        for line in lines:
            line = line.strip()
            if line.startswith('TITLE:'):
                title = line[6:].strip()
                current_section = 'title'
            elif line.startswith('META_DESCRIPTION:'):
                meta_description = line[17:].strip()
                current_section = 'meta'
            elif line.startswith('CONTENT:'):
                current_section = 'content'
            elif current_section == 'content' and line:
                content_lines.append(line)
        
        content = '\n'.join(content_lines)
        
        return {
            'title': title or f"Complete Guide to {context.get('keyword', 'Your Topic')}",
            'meta_description': meta_description or f"Discover everything you need to know about {context.get('keyword', 'your topic')}. Expert tips, recommendations, and actionable advice.",
            'content': content,
            'content_type': 'blog_post'
        }
    
    def get_required_disclosures(self) -> List[str]:
        """Get required disclosures for blog posts."""
        return [
            "This post may contain affiliate links. We may earn a commission if you make a purchase through these links, at no additional cost to you.",
            "All opinions expressed are our own and we only recommend products we genuinely believe in."
        ]


class ReviewTemplate(ContentTemplate):
    """Template for product review content generation."""
    
    def generate_prompt(self, keyword: str, context: Dict[str, Any]) -> str:
        """Generate product review prompt."""
        avg_price = context.get('avg_price', 0)
        top_platforms = context.get('top_platforms', ['Amazon'])
        
        prompt = f"""
Write a detailed, honest product review for "{keyword}".

Product Context:
- Average price: ${avg_price:.2f}
- Available on: {', '.join(top_platforms)}

Review Requirements:
1. Write an engaging title (include "Review" or "Honest Review")
2. Create compelling meta description (150-160 characters)
3. Include the following sections:
   - Quick verdict/rating (out of 10)
   - Key features and benefits
   - Pros and cons list
   - Who this product is best for
   - Comparison with similar products
   - Where to buy (include platform recommendations)
   - Final recommendation

Content Guidelines:
- Be honest and balanced - include both positives and negatives
- Write 1,000-1,500 words
- Use specific details and examples
- Include practical use cases
- Address common customer concerns
- Maintain credibility and trustworthiness
- Use conversational, helpful tone

Format your response as:
TITLE: [Your review title here]
META_DESCRIPTION: [Your meta description here]
RATING: [X/10]
CONTENT: [Your full review content here]

Remember: Reviews should be helpful to consumers, not just promotional.
"""
        return prompt
    
    def format_content(self, ai_content: str, context: Dict[str, Any]) -> Dict[str, str]:
        """Format AI review content."""
        lines = ai_content.strip().split('\n')
        
        title = ""
        meta_description = ""
        rating = ""
        content = ""
        
        current_section = None
        content_lines = []
        
        for line in lines:
            line = line.strip()
            if line.startswith('TITLE:'):
                title = line[6:].strip()
            elif line.startswith('META_DESCRIPTION:'):
                meta_description = line[17:].strip()
            elif line.startswith('RATING:'):
                rating = line[7:].strip()
            elif line.startswith('CONTENT:'):
                current_section = 'content'
            elif current_section == 'content' and line:
                content_lines.append(line)
        
        content = '\n'.join(content_lines)
        
        return {
            'title': title or f"{context.get('keyword', 'Product')} Review: Honest Opinion",
            'meta_description': meta_description or f"Read our detailed {context.get('keyword', 'product')} review. Pros, cons, and honest recommendation.",
            'content': content,
            'rating': rating,
            'content_type': 'product_review'
        }
    
    def get_required_disclosures(self) -> List[str]:
        """Get required disclosures for product reviews."""
        return [
            "This is an honest review. We may earn a commission if you purchase through our affiliate links, but this doesn't affect our review or recommendation.",
            "We only recommend products we believe provide value to our readers.",
            "Prices and availability are subject to change."
        ]


class EmailTemplate(ContentTemplate):
    """Template for email marketing content generation."""
    
    def generate_prompt(self, keyword: str, context: Dict[str, Any]) -> str:
        """Generate email marketing prompt."""
        content_title = context.get('content_title', keyword)
        
        prompt = f"""
Write a compelling email marketing campaign for content about "{keyword}".

Email Context:
- Related content: {content_title}
- Target: People interested in {keyword}

Email Requirements:
1. Write a compelling subject line (under 50 characters)
2. Create a preview text (under 90 characters)
3. Write email body (300-500 words) with:
   - Personal greeting
   - Hook that grabs attention
   - Brief content teaser
   - Clear value proposition
   - Strong call-to-action
   - Professional signature

Tone Guidelines:
- Conversational and friendly
- Create urgency without being pushy
- Focus on value to the reader
- Use "you" language
- Include social proof if relevant

Format your response as:
SUBJECT: [Your subject line here]
PREVIEW: [Your preview text here]
CONTENT: [Your email body here]

Make it feel personal and valuable, not salesy.
"""
        return prompt
    
    def format_content(self, ai_content: str, context: Dict[str, Any]) -> Dict[str, str]:
        """Format AI email content."""
        lines = ai_content.strip().split('\n')
        
        subject = ""
        preview = ""
        content = ""
        
        current_section = None
        content_lines = []
        
        for line in lines:
            line = line.strip()
            if line.startswith('SUBJECT:'):
                subject = line[8:].strip()
            elif line.startswith('PREVIEW:'):
                preview = line[8:].strip()
            elif line.startswith('CONTENT:'):
                current_section = 'content'
            elif current_section == 'content' and line:
                content_lines.append(line)
        
        content = '\n'.join(content_lines)
        
        return {
            'title': subject or f"About {context.get('keyword', 'Your Interest')}",
            'meta_description': preview or f"Valuable insights about {context.get('keyword', 'your topic')}",
            'content': content,
            'content_type': 'email_copy'
        }
    
    def get_required_disclosures(self) -> List[str]:
        """Get required disclosures for email marketing."""
        return [
            "This email may contain affiliate links. We may earn a commission from purchases made through these links.",
            "You're receiving this email because you subscribed to our newsletter.",
            "You can unsubscribe at any time using the link below."
        ]


class SocialMediaTemplate(ContentTemplate):
    """Template for social media content generation."""
    
    def generate_prompt(self, keyword: str, context: Dict[str, Any]) -> str:
        """Generate social media content prompt."""
        platform = context.get('platform', 'Instagram')
        engagement_rate = context.get('engagement_rate', 0.05)
        
        prompt = f"""
Create engaging {platform} content about "{keyword}".

Content Requirements:
1. Write a compelling caption (150-300 words)
2. Include relevant hashtags (15-25 for Instagram, 5-10 for other platforms)
3. Include a clear call-to-action
4. Suggest visual elements or content ideas

Platform-specific guidelines:
- {platform} best practices
- Optimal engagement tactics
- Community-appropriate tone

Content should:
- Be authentic and relatable
- Provide value or entertainment
- Encourage interaction (comments, shares)
- Include subtle promotional elements if relevant
- Use trending terminology appropriately

Format your response as:
CAPTION: [Your caption here]
HASHTAGS: [Your hashtags here]
CTA: [Your call-to-action here]
VISUAL_SUGGESTIONS: [Ideas for images/videos]

Keep it engaging and shareable!
"""
        return prompt
    
    def format_content(self, ai_content: str, context: Dict[str, Any]) -> Dict[str, str]:
        """Format AI social media content."""
        lines = ai_content.strip().split('\n')
        
        caption = ""
        hashtags = ""
        cta = ""
        visual_suggestions = ""
        
        current_section = None
        content_lines = []
        
        for line in lines:
            line = line.strip()
            if line.startswith('CAPTION:'):
                current_section = 'caption'
                caption = line[8:].strip()
            elif line.startswith('HASHTAGS:'):
                hashtags = line[9:].strip()
                current_section = 'hashtags'
            elif line.startswith('CTA:'):
                cta = line[4:].strip()
                current_section = 'cta'
            elif line.startswith('VISUAL_SUGGESTIONS:'):
                current_section = 'visual'
                visual_suggestions = line[19:].strip()
            elif current_section == 'caption' and line:
                caption += " " + line
            elif current_section == 'visual' and line:
                visual_suggestions += " " + line
        
        # Combine caption and CTA
        full_content = caption
        if cta:
            full_content += f"\n\n{cta}"
        if hashtags:
            full_content += f"\n\n{hashtags}"
        
        return {
            'title': f"Social Media Post: {context.get('keyword', 'Topic')}",
            'meta_description': caption[:150] + "..." if len(caption) > 150 else caption,
            'content': full_content,
            'visual_suggestions': visual_suggestions,
            'content_type': 'social_media'
        }
    
    def get_required_disclosures(self) -> List[str]:
        """Get required disclosures for social media."""
        return [
            "#ad #affiliate - This post contains affiliate links",
            "Recommendations are based on personal experience"
        ]