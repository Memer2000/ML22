"""
Configuration management for the autonomous business system.
"""

import os
from dataclasses import dataclass
from typing import Optional, Dict, Any
import json


@dataclass
class APIConfig:
    """API configuration settings."""
    openai_api_key: Optional[str] = None
    google_trends_api_key: Optional[str] = None
    google_ads_client_id: Optional[str] = None
    google_ads_client_secret: Optional[str] = None
    google_ads_refresh_token: Optional[str] = None
    facebook_ads_access_token: Optional[str] = None
    affiliate_network_apis: Dict[str, str] = None


@dataclass
class SystemConfig:
    """System configuration settings."""
    database_path: str = "autonomous_business.db"
    log_level: str = "INFO"
    max_concurrent_tasks: int = 5
    cycle_interval_hours: int = 24
    min_roi_threshold: float = 1.2
    max_budget_per_campaign: float = 100.0
    content_output_dir: str = "generated_content"
    plugin_dir: str = "plugins"
    enable_self_improvement: bool = True


@dataclass
class ComplianceConfig:
    """Compliance and safety configuration."""
    require_affiliate_disclosure: bool = True
    max_affiliate_links_per_content: int = 5
    enable_content_review: bool = True
    gdpr_compliance_mode: bool = True
    rate_limit_requests_per_minute: int = 30
    blacklisted_keywords: list = None


class Config:
    """Main configuration manager."""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or os.getenv("CONFIG_FILE", "config.json")
        self.api = APIConfig()
        self.system = SystemConfig()
        self.compliance = ComplianceConfig()
        
        self.load_from_env()
        if os.path.exists(self.config_file):
            self.load_from_file()
    
    def load_from_env(self):
        """Load configuration from environment variables."""
        # API Configuration
        self.api.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.api.google_trends_api_key = os.getenv("GOOGLE_TRENDS_API_KEY")
        self.api.google_ads_client_id = os.getenv("GOOGLE_ADS_CLIENT_ID")
        self.api.google_ads_client_secret = os.getenv("GOOGLE_ADS_CLIENT_SECRET")
        self.api.google_ads_refresh_token = os.getenv("GOOGLE_ADS_REFRESH_TOKEN")
        self.api.facebook_ads_access_token = os.getenv("FACEBOOK_ADS_ACCESS_TOKEN")
        
        # System Configuration
        self.system.database_path = os.getenv("DATABASE_PATH", self.system.database_path)
        self.system.log_level = os.getenv("LOG_LEVEL", self.system.log_level)
        self.system.max_concurrent_tasks = int(os.getenv("MAX_CONCURRENT_TASKS", str(self.system.max_concurrent_tasks)))
        self.system.cycle_interval_hours = int(os.getenv("CYCLE_INTERVAL_HOURS", str(self.system.cycle_interval_hours)))
        self.system.min_roi_threshold = float(os.getenv("MIN_ROI_THRESHOLD", str(self.system.min_roi_threshold)))
        self.system.max_budget_per_campaign = float(os.getenv("MAX_BUDGET_PER_CAMPAIGN", str(self.system.max_budget_per_campaign)))
        
        # Compliance Configuration
        self.compliance.require_affiliate_disclosure = os.getenv("REQUIRE_AFFILIATE_DISCLOSURE", "true").lower() == "true"
        self.compliance.max_affiliate_links_per_content = int(os.getenv("MAX_AFFILIATE_LINKS", str(self.compliance.max_affiliate_links_per_content)))
        self.compliance.enable_content_review = os.getenv("ENABLE_CONTENT_REVIEW", "true").lower() == "true"
        self.compliance.gdpr_compliance_mode = os.getenv("GDPR_COMPLIANCE", "true").lower() == "true"
        self.compliance.rate_limit_requests_per_minute = int(os.getenv("RATE_LIMIT_RPM", str(self.compliance.rate_limit_requests_per_minute)))
    
    def load_from_file(self):
        """Load configuration from JSON file."""
        try:
            with open(self.config_file, 'r') as f:
                data = json.load(f)
                
            # Update API config
            if 'api' in data:
                for key, value in data['api'].items():
                    if hasattr(self.api, key):
                        setattr(self.api, key, value)
            
            # Update system config
            if 'system' in data:
                for key, value in data['system'].items():
                    if hasattr(self.system, key):
                        setattr(self.system, key, value)
            
            # Update compliance config
            if 'compliance' in data:
                for key, value in data['compliance'].items():
                    if hasattr(self.compliance, key):
                        setattr(self.compliance, key, value)
                        
        except Exception as e:
            print(f"Warning: Could not load config file {self.config_file}: {e}")
    
    def validate(self) -> list:
        """Validate configuration and return list of errors."""
        errors = []
        
        # Check required API keys
        if not self.api.openai_api_key:
            errors.append("OPENAI_API_KEY is required")
        
        # Validate system settings
        if self.system.min_roi_threshold <= 0:
            errors.append("MIN_ROI_THRESHOLD must be positive")
        
        if self.system.max_budget_per_campaign <= 0:
            errors.append("MAX_BUDGET_PER_CAMPAIGN must be positive")
        
        if self.compliance.max_affiliate_links_per_content <= 0:
            errors.append("MAX_AFFILIATE_LINKS must be positive")
        
        return errors
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            'api': {
                'openai_api_key': '***' if self.api.openai_api_key else None,
                'google_trends_api_key': '***' if self.api.google_trends_api_key else None,
                'google_ads_client_id': self.api.google_ads_client_id,
                'facebook_ads_access_token': '***' if self.api.facebook_ads_access_token else None,
            },
            'system': {
                'database_path': self.system.database_path,
                'log_level': self.system.log_level,
                'max_concurrent_tasks': self.system.max_concurrent_tasks,
                'cycle_interval_hours': self.system.cycle_interval_hours,
                'min_roi_threshold': self.system.min_roi_threshold,
                'max_budget_per_campaign': self.system.max_budget_per_campaign,
            },
            'compliance': {
                'require_affiliate_disclosure': self.compliance.require_affiliate_disclosure,
                'max_affiliate_links_per_content': self.compliance.max_affiliate_links_per_content,
                'enable_content_review': self.compliance.enable_content_review,
                'gdpr_compliance_mode': self.compliance.gdpr_compliance_mode,
                'rate_limit_requests_per_minute': self.compliance.rate_limit_requests_per_minute,
            }
        }