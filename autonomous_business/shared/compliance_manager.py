#!/usr/bin/env python3
"""
Comprehensive compliance management for the Autonomous Business System.

This module provides:
1. FTC compliance checking (affiliate disclosures)
2. GDPR compliance features
3. Platform terms of service validation
4. Content policy enforcement
5. Legal requirement monitoring
"""

import re
import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

from .logging_config import AuditLogger


@dataclass
class ComplianceCheck:
    """Result of a compliance check."""
    check_type: str
    status: str  # 'pass', 'fail', 'warning'
    message: str
    details: Dict[str, Any]
    timestamp: str
    remediation_suggested: Optional[str] = None


@dataclass
class AffiliateDisclosure:
    """Affiliate disclosure information."""
    content_id: str
    disclosure_text: str
    position: str  # 'top', 'inline', 'bottom'
    is_prominent: bool
    timestamp: str


@dataclass
class ContentPolicyViolation:
    """Content policy violation details."""
    violation_type: str
    severity: str  # 'low', 'medium', 'high', 'critical'
    description: str
    content_excerpt: str
    suggested_fix: Optional[str] = None


class FTCComplianceChecker:
    """Federal Trade Commission compliance checker."""
    
    def __init__(self):
        self.required_disclosures = [
            "This post contains affiliate links",
            "I earn from qualifying purchases",
            "Paid partnership",
            "Sponsored content",
            "Advertisement",
            "#ad",
            "#sponsored",
            "#affiliate"
        ]
        
        self.affiliate_link_patterns = [
            r'amazon\.com/.*[?&]tag=',
            r'amzn\.to/',
            r'commission-junction\.com',
            r'shareasale\.com',
            r'clickbank\.net',
            r'\?aff=',
            r'\?ref=',
            r'/ref/'
        ]
    
    def check_affiliate_disclosure(self, content: str, 
                                 affiliate_links: List[str]) -> ComplianceCheck:
        """Check if content has proper affiliate disclosure."""
        if not affiliate_links:
            return ComplianceCheck(
                check_type="affiliate_disclosure",
                status="pass",
                message="No affiliate links found, disclosure not required",
                details={"affiliate_links_count": 0},
                timestamp=datetime.now().isoformat()
            )
        
        # Check for disclosure in content
        content_lower = content.lower()
        has_disclosure = any(
            disclosure.lower() in content_lower 
            for disclosure in self.required_disclosures
        )
        
        if has_disclosure:
            return ComplianceCheck(
                check_type="affiliate_disclosure",
                status="pass",
                message="Affiliate disclosure found in content",
                details={
                    "affiliate_links_count": len(affiliate_links),
                    "disclosure_found": True
                },
                timestamp=datetime.now().isoformat()
            )
        else:
            return ComplianceCheck(
                check_type="affiliate_disclosure",
                status="fail",
                message="Affiliate links present but no disclosure found",
                details={
                    "affiliate_links_count": len(affiliate_links),
                    "disclosure_found": False,
                    "affiliate_links": affiliate_links[:5]  # First 5 for reference
                },
                timestamp=datetime.now().isoformat(),
                remediation_suggested="Add affiliate disclosure at the beginning of content"
            )
    
    def detect_affiliate_links(self, content: str) -> List[str]:
        """Detect affiliate links in content."""
        affiliate_links = []
        
        for pattern in self.affiliate_link_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            affiliate_links.extend(matches)
        
        # Also look for common affiliate URL patterns
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        urls = re.findall(url_pattern, content)
        
        for url in urls:
            if any(re.search(pattern, url, re.IGNORECASE) 
                  for pattern in self.affiliate_link_patterns):
                affiliate_links.append(url)
        
        return list(set(affiliate_links))  # Remove duplicates
    
    def suggest_disclosure_text(self, content_type: str = "general") -> str:
        """Suggest appropriate disclosure text based on content type."""
        disclosures = {
            "product_review": "This post contains affiliate links. I earn from qualifying purchases.",
            "blog_post": "Some links in this post are affiliate links, which means I earn from qualifying purchases.",
            "comparison": "This comparison includes affiliate links. I may earn a commission from purchases.",
            "general": "Disclosure: This post contains affiliate links."
        }
        
        return disclosures.get(content_type, disclosures["general"])
    
    def add_disclosure_to_content(self, content: str, 
                                 content_type: str = "general") -> str:
        """Add FTC-compliant disclosure to content."""
        disclosure = self.suggest_disclosure_text(content_type)
        
        # Add disclosure at the beginning of the content
        disclosure_block = f"**{disclosure}**\n\n"
        
        return disclosure_block + content


class GDPRComplianceChecker:
    """General Data Protection Regulation compliance checker."""
    
    def __init__(self):
        self.sensitive_data_patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b',  # Credit card
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'\b\d{3}[- ]?\d{3}[- ]?\d{4}\b',  # Phone number
        ]
    
    def check_data_collection(self, data_collected: List[str],
                            purpose: str, consent_obtained: bool) -> ComplianceCheck:
        """Check GDPR compliance for data collection."""
        if not data_collected:
            return ComplianceCheck(
                check_type="gdpr_data_collection",
                status="pass",
                message="No personal data collected",
                details={"data_types": []},
                timestamp=datetime.now().isoformat()
            )
        
        # Check if consent was obtained for data collection
        if not consent_obtained:
            return ComplianceCheck(
                check_type="gdpr_data_collection",
                status="fail",
                message="Personal data collected without explicit consent",
                details={
                    "data_types": data_collected,
                    "purpose": purpose,
                    "consent_obtained": False
                },
                timestamp=datetime.now().isoformat(),
                remediation_suggested="Obtain explicit consent before collecting personal data"
            )
        
        return ComplianceCheck(
            check_type="gdpr_data_collection",
            status="pass",
            message="Data collection complies with GDPR",
            details={
                "data_types": data_collected,
                "purpose": purpose,
                "consent_obtained": True
            },
            timestamp=datetime.now().isoformat()
        )
    
    def scan_for_sensitive_data(self, content: str) -> List[str]:
        """Scan content for sensitive personal data."""
        found_data = []
        
        for pattern in self.sensitive_data_patterns:
            matches = re.findall(pattern, content)
            if matches:
                found_data.extend(matches)
        
        return found_data
    
    def check_data_retention(self, data_age_days: int, 
                           retention_policy_days: int) -> ComplianceCheck:
        """Check if data retention complies with GDPR."""
        if data_age_days <= retention_policy_days:
            return ComplianceCheck(
                check_type="gdpr_data_retention",
                status="pass",
                message="Data retention within policy limits",
                details={
                    "data_age_days": data_age_days,
                    "retention_policy_days": retention_policy_days
                },
                timestamp=datetime.now().isoformat()
            )
        else:
            return ComplianceCheck(
                check_type="gdpr_data_retention",
                status="fail",
                message="Data retention exceeds policy limits",
                details={
                    "data_age_days": data_age_days,
                    "retention_policy_days": retention_policy_days
                },
                timestamp=datetime.now().isoformat(),
                remediation_suggested="Delete or anonymize data exceeding retention period"
            )


class ContentPolicyChecker:
    """Content policy and platform terms compliance checker."""
    
    def __init__(self):
        self.prohibited_content = {
            "hate_speech": [
                "racial slurs", "hate speech", "discriminatory content"
            ],
            "violence": [
                "graphic violence", "terrorism", "self-harm"
            ],
            "illegal_content": [
                "illegal drugs", "illegal activities", "counterfeit goods"
            ],
            "spam": [
                "clickbait", "misleading titles", "excessive promotion"
            ],
            "adult_content": [
                "explicit content", "adult material", "inappropriate content"
            ]
        }
        
        self.restricted_claims = [
            "guaranteed results", "get rich quick", "miracle cure",
            "no risk", "100% guaranteed", "instant success"
        ]
    
    def check_content_policy(self, content: str, 
                           platform: str = "general") -> List[ComplianceCheck]:
        """Check content against platform policies."""
        checks = []
        content_lower = content.lower()
        
        # Check for prohibited content
        for category, terms in self.prohibited_content.items():
            violations = [term for term in terms if term in content_lower]
            
            if violations:
                checks.append(ComplianceCheck(
                    check_type=f"content_policy_{category}",
                    status="fail",
                    message=f"Content may contain {category.replace('_', ' ')}",
                    details={
                        "category": category,
                        "detected_terms": violations,
                        "platform": platform
                    },
                    timestamp=datetime.now().isoformat(),
                    remediation_suggested=f"Review and remove {category.replace('_', ' ')} content"
                ))
        
        # Check for restricted claims
        detected_claims = [claim for claim in self.restricted_claims 
                          if claim in content_lower]
        
        if detected_claims:
            checks.append(ComplianceCheck(
                check_type="content_policy_claims",
                status="warning",
                message="Content contains potentially misleading claims",
                details={
                    "detected_claims": detected_claims,
                    "platform": platform
                },
                timestamp=datetime.now().isoformat(),
                remediation_suggested="Review claims for accuracy and compliance"
            ))
        
        # If no violations found
        if not checks:
            checks.append(ComplianceCheck(
                check_type="content_policy_general",
                status="pass",
                message="Content appears to comply with platform policies",
                details={"platform": platform},
                timestamp=datetime.now().isoformat()
            ))
        
        return checks
    
    def check_advertising_compliance(self, ad_content: str,
                                   target_audience: str) -> ComplianceCheck:
        """Check advertising content compliance."""
        issues = []
        
        # Check for misleading claims
        misleading_terms = ["guaranteed", "instant", "effortless", "magic"]
        found_misleading = [term for term in misleading_terms 
                          if term in ad_content.lower()]
        
        if found_misleading:
            issues.append(f"Potentially misleading terms: {found_misleading}")
        
        # Check for age-appropriate content
        if "children" in target_audience.lower():
            adult_terms = ["alcohol", "gambling", "adult", "mature"]
            found_adult = [term for term in adult_terms 
                          if term in ad_content.lower()]
            if found_adult:
                issues.append(f"Adult content targeting children: {found_adult}")
        
        if issues:
            return ComplianceCheck(
                check_type="advertising_compliance",
                status="fail",
                message="Advertising content compliance issues found",
                details={
                    "issues": issues,
                    "target_audience": target_audience
                },
                timestamp=datetime.now().isoformat(),
                remediation_suggested="Review and modify advertising content"
            )
        else:
            return ComplianceCheck(
                check_type="advertising_compliance",
                status="pass",
                message="Advertising content appears compliant",
                details={"target_audience": target_audience},
                timestamp=datetime.now().isoformat()
            )


class ComplianceManager:
    """Central compliance management system."""
    
    def __init__(self, config: Dict[str, Any], audit_logger: AuditLogger):
        self.config = config
        self.audit_logger = audit_logger
        
        # Initialize compliance checkers
        self.ftc_checker = FTCComplianceChecker()
        self.gdpr_checker = GDPRComplianceChecker()
        self.content_checker = ContentPolicyChecker()
        
        # Compliance tracking
        self.compliance_history = []
        
        self.logger = logging.getLogger('autonomous_business.compliance')
    
    def run_full_compliance_check(self, content: str, 
                                metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Run comprehensive compliance check on content."""
        self.logger.info(f"Running full compliance check on content")
        
        results = {
            "overall_status": "pass",
            "checks": [],
            "warnings": [],
            "failures": [],
            "timestamp": datetime.now().isoformat()
        }
        
        metadata = metadata or {}
        
        # FTC compliance check
        affiliate_links = self.ftc_checker.detect_affiliate_links(content)
        ftc_check = self.ftc_checker.check_affiliate_disclosure(content, affiliate_links)
        results["checks"].append(asdict(ftc_check))
        
        if ftc_check.status == "fail":
            results["failures"].append(ftc_check.message)
            results["overall_status"] = "fail"
        elif ftc_check.status == "warning":
            results["warnings"].append(ftc_check.message)
            if results["overall_status"] == "pass":
                results["overall_status"] = "warning"
        
        # GDPR compliance check
        sensitive_data = self.gdpr_checker.scan_for_sensitive_data(content)
        if sensitive_data:
            gdpr_check = ComplianceCheck(
                check_type="gdpr_sensitive_data",
                status="warning",
                message="Sensitive personal data detected in content",
                details={"detected_data": sensitive_data[:3]},  # First 3 for privacy
                timestamp=datetime.now().isoformat(),
                remediation_suggested="Remove or anonymize sensitive personal data"
            )
            results["checks"].append(asdict(gdpr_check))
            results["warnings"].append(gdpr_check.message)
            if results["overall_status"] == "pass":
                results["overall_status"] = "warning"
        
        # Content policy checks
        platform = metadata.get("platform", "general")
        content_checks = self.content_checker.check_content_policy(content, platform)
        
        for check in content_checks:
            results["checks"].append(asdict(check))
            
            if check.status == "fail":
                results["failures"].append(check.message)
                results["overall_status"] = "fail"
            elif check.status == "warning":
                results["warnings"].append(check.message)
                if results["overall_status"] == "pass":
                    results["overall_status"] = "warning"
        
        # Log compliance check results
        self.audit_logger.log_compliance_check(
            check_type="full_compliance_check",
            result=(results["overall_status"] != "fail"),
            details={
                "checks_run": len(results["checks"]),
                "warnings": len(results["warnings"]),
                "failures": len(results["failures"]),
                "content_length": len(content),
                "platform": platform
            }
        )
        
        # Store in compliance history
        self.compliance_history.append(results)
        
        return results
    
    def auto_fix_compliance_issues(self, content: str, 
                                 compliance_results: Dict[str, Any]) -> str:
        """Automatically fix compliance issues where possible."""
        fixed_content = content
        
        # Auto-fix affiliate disclosure
        for check in compliance_results["checks"]:
            if (check["check_type"] == "affiliate_disclosure" and 
                check["status"] == "fail"):
                
                disclosure_text = self.ftc_checker.suggest_disclosure_text()
                fixed_content = f"**{disclosure_text}**\n\n{fixed_content}"
                
                self.audit_logger.log_action(
                    action="auto_fix_affiliate_disclosure",
                    component="compliance",
                    details={"disclosure_added": disclosure_text}
                )
                break
        
        return fixed_content
    
    def generate_compliance_report(self, days_back: int = 30) -> Dict[str, Any]:
        """Generate compliance report for the specified period."""
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        recent_checks = [
            check for check in self.compliance_history
            if datetime.fromisoformat(check["timestamp"]) >= cutoff_date
        ]
        
        if not recent_checks:
            return {
                "period_days": days_back,
                "total_checks": 0,
                "overall_compliance_rate": 100.0,
                "message": "No compliance checks in the specified period"
            }
        
        total_checks = len(recent_checks)
        passed_checks = len([c for c in recent_checks if c["overall_status"] == "pass"])
        warning_checks = len([c for c in recent_checks if c["overall_status"] == "warning"])
        failed_checks = len([c for c in recent_checks if c["overall_status"] == "fail"])
        
        compliance_rate = (passed_checks + warning_checks) / total_checks * 100
        
        return {
            "period_days": days_back,
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "warning_checks": warning_checks,
            "failed_checks": failed_checks,
            "overall_compliance_rate": compliance_rate,
            "most_common_issues": self._get_common_issues(recent_checks),
            "recommendations": self._get_compliance_recommendations(recent_checks)
        }
    
    def _get_common_issues(self, checks: List[Dict[str, Any]]) -> List[str]:
        """Get most common compliance issues."""
        issue_counts = {}
        
        for check in checks:
            for failure in check.get("failures", []):
                issue_counts[failure] = issue_counts.get(failure, 0) + 1
            for warning in check.get("warnings", []):
                issue_counts[warning] = issue_counts.get(warning, 0) + 1
        
        # Return top 5 most common issues
        return sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    def _get_compliance_recommendations(self, checks: List[Dict[str, Any]]) -> List[str]:
        """Get compliance improvement recommendations."""
        recommendations = []
        
        # Analyze patterns in compliance issues
        affiliate_failures = sum(1 for check in checks 
                               if any("affiliate" in failure.lower() 
                                     for failure in check.get("failures", [])))
        
        if affiliate_failures > len(checks) * 0.3:  # More than 30% have affiliate issues
            recommendations.append(
                "Consider implementing automatic affiliate disclosure insertion"
            )
        
        content_policy_issues = sum(1 for check in checks 
                                  if any("content_policy" in c["check_type"] 
                                        for c in check.get("checks", [])))
        
        if content_policy_issues > len(checks) * 0.2:  # More than 20% have content issues
            recommendations.append(
                "Review content generation templates for policy compliance"
            )
        
        if not recommendations:
            recommendations.append("Continue monitoring compliance. Current performance is good.")
        
        return recommendations


# Example usage and testing
if __name__ == "__main__":
    import sys
    import os
    
    # Add parent directory to path for imports
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from logging_config import AuditLogger
    
    # Test configuration
    test_config = {
        "require_affiliate_disclosure": True,
        "max_affiliate_links": 5,
        "gdpr_compliance": True
    }
    
    # Initialize components
    audit_logger = AuditLogger("test_logs")
    compliance_manager = ComplianceManager(test_config, audit_logger)
    
    # Test content with affiliate links but no disclosure
    test_content = """
    Check out this amazing product on Amazon: https://amazon.com/product?tag=myaffiliate
    
    This is a great deal and you should definitely buy it. It's the best product ever!
    """
    
    # Run compliance check
    results = compliance_manager.run_full_compliance_check(test_content)
    print("Compliance Check Results:")
    print(f"Overall Status: {results['overall_status']}")
    print(f"Warnings: {len(results['warnings'])}")
    print(f"Failures: {len(results['failures'])}")
    
    for check in results['checks']:
        print(f"- {check['check_type']}: {check['status']} - {check['message']}")
    
    # Test auto-fix
    if results['overall_status'] == 'fail':
        fixed_content = compliance_manager.auto_fix_compliance_issues(
            test_content, results
        )
        print("\nFixed Content:")
        print(fixed_content[:200] + "..." if len(fixed_content) > 200 else fixed_content)
    
    print("\nCompliance testing completed.")