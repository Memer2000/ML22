"""
Core data models for the autonomous business system.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
import uuid


class OpportunityStatus(Enum):
    DISCOVERED = "discovered"
    ANALYZING = "analyzing"
    CONTENT_CREATED = "content_created"
    PUBLISHED = "published"
    PROMOTED = "promoted"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentType(Enum):
    BLOG_POST = "blog_post"
    PRODUCT_REVIEW = "product_review"
    EMAIL_COPY = "email_copy"
    SOCIAL_MEDIA = "social_media"


class CampaignStatus(Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Opportunity:
    """Represents a potential content/monetization opportunity."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    keyword: str = ""
    search_volume: int = 0
    competition_score: float = 0.0
    commercial_intent: float = 0.0
    estimated_revenue: float = 0.0
    confidence_score: float = 0.0
    status: OpportunityStatus = OpportunityStatus.DISCOVERED
    discovered_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Content:
    """Represents generated content."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    opportunity_id: str = ""
    title: str = ""
    content_type: ContentType = ContentType.BLOG_POST
    body: str = ""
    meta_description: str = ""
    keywords: List[str] = field(default_factory=list)
    affiliate_links: List[str] = field(default_factory=list)
    has_disclosure: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
    published_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Campaign:
    """Represents a marketing campaign."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content_id: str = ""
    platform: str = ""  # google_ads, facebook_ads, etc.
    name: str = ""
    budget: float = 0.0
    target_audience: Dict[str, Any] = field(default_factory=dict)
    status: CampaignStatus = CampaignStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Metrics:
    """Performance metrics for tracking ROI and optimization."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    opportunity_id: str = ""
    content_id: str = ""
    campaign_id: Optional[str] = None
    
    # Traffic metrics
    page_views: int = 0
    unique_visitors: int = 0
    bounce_rate: float = 0.0
    avg_session_duration: float = 0.0
    
    # Conversion metrics
    clicks: int = 0
    conversions: int = 0
    conversion_rate: float = 0.0
    
    # Revenue metrics
    revenue: float = 0.0
    cost: float = 0.0
    roi: float = 0.0
    
    # Timestamp
    measured_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Plugin:
    """Represents a system plugin for self-improvement."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    version: str = "1.0.0"
    enabled: bool = False
    validated: bool = False
    code_hash: str = ""
    performance_score: float = 0.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemState:
    """Represents the current state of the autonomous system."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    total_revenue: float = 0.0
    total_cost: float = 0.0
    roi: float = 0.0
    active_opportunities: int = 0
    active_campaigns: int = 0
    enabled_plugins: int = 0
    last_cycle_at: Optional[datetime] = None
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)