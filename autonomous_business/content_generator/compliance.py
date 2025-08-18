"""
Compliance checker for content generation to ensure legal and ethical standards.
"""

import re
import logging
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ComplianceIssue:
    """Represents a compliance issue found in content."""
    severity: str  # 'error', 'warning', 'info'
    category: str  # 'disclosure', 'claims', 'links', etc.
    message: str
    suggestion: str = ""
    line_number: int = 0


class ComplianceChecker:
    """Checks content for compliance with legal and platform requirements."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize compliance checker with configuration.
        
        Args:
            config: Configuration dictionary with compliance settings
        """
        self.config = config or {}
        
        # Default compliance settings
        self.max_affiliate_links = self.config.get('max_affiliate_links', 5)
        self.require_disclosure = self.config.get('require_disclosure', True)
        self.blacklisted_keywords = self.config.get('blacklisted_keywords', [])
        self.gdpr_compliance = self.config.get('gdpr_compliance', True)
        
        # Disclosure patterns
        self.disclosure_patterns = [
            r'affiliate\s+link',
            r'commission\s+if\s+you',
            r'earn\s+from\s+qualifying',
            r'paid\s+partnership',
            r'sponsored\s+content',
            r'#ad\b',
            r'#affiliate\b',
            r'#sponsored\b'
        ]
        
        # Problematic claim patterns
        self.claim_patterns = [
            r'guaranteed\s+income',
            r'get\s+rich\s+quick',
            r'instant\s+money',
            r'100%\s+guaranteed',
            r'risk[-\s]?free',
            r'make\s+\$\d+\s+per\s+day',
            r'passive\s+income\s+overnight',
            r'secret\s+formula',
            r'miracle\s+cure',
            r'lose\s+\d+\s+pounds?\s+in\s+\d+\s+days?'
        ]
        
        # Medical/health claim patterns
        self.medical_patterns = [
            r'cure\s+(?:cancer|diabetes|arthritis)',
            r'FDA\s+approved\s+(?:to\s+treat|for\s+curing)',
            r'doctor\s+recommended\s+(?:cure|treatment)',
            r'clinical\s+proof\s+of\s+curing'
        ]
        
        logger.info("ComplianceChecker initialized with compliance settings")
    
    def check_content(self, content: str, content_type: str = "blog_post") -> List[ComplianceIssue]:
        """
        Perform comprehensive compliance check on content.
        
        Args:
            content: The content to check
            content_type: Type of content (blog_post, email, social_media, etc.)
        
        Returns:
            List of compliance issues found
        """
        issues = []
        
        try:
            # Check for required disclosures
            issues.extend(self._check_disclosures(content, content_type))
            
            # Check affiliate link compliance
            issues.extend(self._check_affiliate_links(content))
            
            # Check for problematic claims
            issues.extend(self._check_claims(content))
            
            # Check for blacklisted keywords
            issues.extend(self._check_blacklisted_keywords(content))
            
            # Check GDPR compliance
            if self.gdpr_compliance:
                issues.extend(self._check_gdpr_compliance(content, content_type))
            
            # Content-type specific checks
            if content_type == "email_copy":
                issues.extend(self._check_email_compliance(content))
            elif content_type == "social_media":
                issues.extend(self._check_social_media_compliance(content))
            
            logger.info(f"Compliance check completed: {len(issues)} issues found")
            
        except Exception as e:
            logger.error(f"Error during compliance check: {e}")
            issues.append(ComplianceIssue(
                severity="error",
                category="system",
                message=f"Compliance check failed: {e}"
            ))
        
        return issues
    
    def _check_disclosures(self, content: str, content_type: str) -> List[ComplianceIssue]:
        """Check for required affiliate/sponsored content disclosures."""
        issues = []
        
        if not self.require_disclosure:
            return issues
        
        # Check if content has affiliate links
        has_affiliate_indicators = any([
            'affiliate' in content.lower(),
            'commission' in content.lower(),
            'earn from' in content.lower(),
            'buy now' in content.lower(),
            'purchase' in content.lower() and 'link' in content.lower()
        ])
        
        if has_affiliate_indicators:
            # Check for disclosure presence
            has_disclosure = any(
                re.search(pattern, content, re.IGNORECASE) 
                for pattern in self.disclosure_patterns
            )
            
            if not has_disclosure:
                issues.append(ComplianceIssue(
                    severity="error",
                    category="disclosure",
                    message="Content appears to contain affiliate content but lacks required disclosure",
                    suggestion="Add clear affiliate disclosure such as: 'This post contains affiliate links. We may earn a commission if you make a purchase through these links, at no additional cost to you.'"
                ))
        
        # Check disclosure placement (should be near the top)
        if content_type in ["blog_post", "email_copy"]:
            lines = content.split('\n')
            disclosure_line = -1
            
            for i, line in enumerate(lines[:10]):  # Check first 10 lines
                if any(re.search(pattern, line, re.IGNORECASE) for pattern in self.disclosure_patterns):
                    disclosure_line = i
                    break
            
            if disclosure_line > 5 and has_affiliate_indicators:
                issues.append(ComplianceIssue(
                    severity="warning",
                    category="disclosure",
                    message="Affiliate disclosure should appear earlier in the content",
                    suggestion="Move disclosure to within the first 2-3 paragraphs for better compliance"
                ))
        
        return issues
    
    def _check_affiliate_links(self, content: str) -> List[ComplianceIssue]:
        """Check affiliate link compliance."""
        issues = []
        
        # Count potential affiliate links
        link_patterns = [
            r'https?://[^\s]+(?:amazon\.com|amzn\.to)',
            r'https?://[^\s]+\?[^\s]*(?:tag=|affiliate_id=|ref=)',
            r'\[buy\s+now\]',
            r'\[purchase\s+here\]'
        ]
        
        total_links = 0
        for pattern in link_patterns:
            total_links += len(re.findall(pattern, content, re.IGNORECASE))
        
        if total_links > self.max_affiliate_links:
            issues.append(ComplianceIssue(
                severity="warning",
                category="links",
                message=f"Content contains {total_links} affiliate links, which exceeds the recommended maximum of {self.max_affiliate_links}",
                suggestion="Consider reducing the number of affiliate links to improve user experience and compliance"
            ))
        
        # Check for proper link formatting
        raw_amazon_links = re.findall(r'https?://(?:www\.)?amazon\.com/[^\s]+', content, re.IGNORECASE)
        for link in raw_amazon_links:
            if 'tag=' not in link and 'ref=' not in link:
                issues.append(ComplianceIssue(
                    severity="info",
                    category="links",
                    message="Found Amazon link without affiliate tag",
                    suggestion="Ensure all Amazon links include proper affiliate tags"
                ))
        
        return issues
    
    def _check_claims(self, content: str) -> List[ComplianceIssue]:
        """Check for problematic or illegal claims."""
        issues = []
        
        # Check for get-rich-quick claims
        for pattern in self.claim_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                issues.append(ComplianceIssue(
                    severity="error",
                    category="claims",
                    message=f"Potentially misleading claim detected: '{match.group()}'",
                    suggestion="Remove or modify exaggerated claims. Focus on realistic expectations and honest recommendations"
                ))
        
        # Check for medical claims
        for pattern in self.medical_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                issues.append(ComplianceIssue(
                    severity="error",
                    category="medical",
                    message=f"Potentially illegal medical claim detected: '{match.group()}'",
                    suggestion="Remove medical claims. Consider adding disclaimer: 'This content is for informational purposes only and should not be considered medical advice.'"
                ))
        
        # Check for superlatives without support
        superlative_patterns = [
            r'\b(?:best|top|#1|greatest|ultimate|perfect)\b',
            r'\bonly\s+way\b',
            r'\bguaranteed\s+to\s+work\b'
        ]
        
        for pattern in superlative_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            if len(matches) > 5:  # Too many superlatives
                issues.append(ComplianceIssue(
                    severity="warning",
                    category="claims",
                    message="Content contains many superlative claims that may appear exaggerated",
                    suggestion="Consider moderating claims and providing supporting evidence"
                ))
        
        return issues
    
    def _check_blacklisted_keywords(self, content: str) -> List[ComplianceIssue]:
        """Check for blacklisted keywords."""
        issues = []
        
        for keyword in self.blacklisted_keywords:
            if keyword.lower() in content.lower():
                issues.append(ComplianceIssue(
                    severity="error",
                    category="blacklist",
                    message=f"Content contains blacklisted keyword: '{keyword}'",
                    suggestion=f"Remove or replace the keyword '{keyword}' as it's not allowed"
                ))
        
        return issues
    
    def _check_gdpr_compliance(self, content: str, content_type: str) -> List[ComplianceIssue]:
        """Check GDPR compliance requirements."""
        issues = []
        
        # Check for data collection mentions
        data_collection_terms = [
            'collect your data',
            'personal information',
            'email address',
            'subscribe',
            'newsletter signup'
        ]
        
        has_data_collection = any(term in content.lower() for term in data_collection_terms)
        
        if has_data_collection:
            privacy_mentions = [
                'privacy policy',
                'data protection',
                'GDPR',
                'opt-out',
                'unsubscribe'
            ]
            
            has_privacy_info = any(mention in content.lower() for mention in privacy_mentions)
            
            if not has_privacy_info:
                issues.append(ComplianceIssue(
                    severity="warning",
                    category="gdpr",
                    message="Content mentions data collection but lacks privacy information",
                    suggestion="Include links to privacy policy and mention user rights under GDPR"
                ))
        
        return issues
    
    def _check_email_compliance(self, content: str) -> List[ComplianceIssue]:
        """Check email-specific compliance requirements."""
        issues = []
        
        # Check for unsubscribe information
        unsubscribe_terms = ['unsubscribe', 'opt out', 'remove me']
        has_unsubscribe = any(term in content.lower() for term in unsubscribe_terms)
        
        if not has_unsubscribe:
            issues.append(ComplianceIssue(
                severity="error",
                category="email",
                message="Email content lacks unsubscribe information",
                suggestion="Include clear unsubscribe instructions as required by CAN-SPAM Act"
            ))
        
        # Check for sender identification
        if not any(term in content.lower() for term in ['company', 'organization', 'from']):
            issues.append(ComplianceIssue(
                severity="warning",
                category="email",
                message="Email should clearly identify the sender",
                suggestion="Include company name and contact information"
            ))
        
        return issues
    
    def _check_social_media_compliance(self, content: str) -> List[ComplianceIssue]:
        """Check social media-specific compliance."""
        issues = []
        
        # Check for proper hashtag disclosures
        has_ad_hashtags = any(tag in content.lower() for tag in ['#ad', '#sponsored', '#affiliate'])
        has_promotional_content = any(term in content.lower() for term in ['buy', 'purchase', 'deal', 'discount'])
        
        if has_promotional_content and not has_ad_hashtags:
            issues.append(ComplianceIssue(
                severity="warning",
                category="social",
                message="Promotional social media content should include appropriate disclosure hashtags",
                suggestion="Add #ad, #sponsored, or #affiliate hashtags as appropriate"
            ))
        
        return issues
    
    def fix_compliance_issues(self, content: str, issues: List[ComplianceIssue]) -> str:
        """
        Automatically fix simple compliance issues where possible.
        
        Args:
            content: Original content
            issues: List of compliance issues
        
        Returns:
            Content with automatic fixes applied
        """
        fixed_content = content
        
        for issue in issues:
            if issue.category == "disclosure" and issue.severity == "error":
                # Add basic affiliate disclosure
                disclosure = "\nDisclosure: This post contains affiliate links. We may earn a commission if you make a purchase through these links, at no additional cost to you.\n"
                
                # Add at the beginning
                if not any(pattern in fixed_content.lower() for pattern in ['disclosure', 'affiliate']):
                    lines = fixed_content.split('\n')
                    if len(lines) > 2:
                        lines.insert(2, disclosure)
                        fixed_content = '\n'.join(lines)
        
        return fixed_content
    
    def get_compliance_summary(self, issues: List[ComplianceIssue]) -> Dict[str, Any]:
        """
        Generate a summary of compliance check results.
        
        Args:
            issues: List of compliance issues
        
        Returns:
            Summary dictionary
        """
        summary = {
            'total_issues': len(issues),
            'errors': len([i for i in issues if i.severity == 'error']),
            'warnings': len([i for i in issues if i.severity == 'warning']),
            'info': len([i for i in issues if i.severity == 'info']),
            'categories': {},
            'is_compliant': len([i for i in issues if i.severity == 'error']) == 0
        }
        
        # Count issues by category
        for issue in issues:
            if issue.category not in summary['categories']:
                summary['categories'][issue.category] = 0
            summary['categories'][issue.category] += 1
        
        return summary