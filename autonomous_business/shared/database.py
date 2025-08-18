"""
Database abstraction layer for the autonomous business system.
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

from .models import (
    Opportunity, Content, Campaign, Metrics, Plugin, SystemState,
    OpportunityStatus, ContentType, CampaignStatus
)


class Database:
    """SQLite database manager with JSON serialization for complex fields."""
    
    def __init__(self, db_path: str = "autonomous_business.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS opportunities (
                    id TEXT PRIMARY KEY,
                    keyword TEXT NOT NULL,
                    search_volume INTEGER DEFAULT 0,
                    competition_score REAL DEFAULT 0.0,
                    commercial_intent REAL DEFAULT 0.0,
                    estimated_revenue REAL DEFAULT 0.0,
                    confidence_score REAL DEFAULT 0.0,
                    status TEXT DEFAULT 'discovered',
                    discovered_at TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS content (
                    id TEXT PRIMARY KEY,
                    opportunity_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content_type TEXT DEFAULT 'blog_post',
                    body TEXT NOT NULL,
                    meta_description TEXT DEFAULT '',
                    keywords TEXT DEFAULT '[]',
                    affiliate_links TEXT DEFAULT '[]',
                    has_disclosure INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    published_at TEXT,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    id TEXT PRIMARY KEY,
                    content_id TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    name TEXT NOT NULL,
                    budget REAL DEFAULT 0.0,
                    target_audience TEXT DEFAULT '{}',
                    status TEXT DEFAULT 'draft',
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    ended_at TEXT,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id TEXT PRIMARY KEY,
                    opportunity_id TEXT NOT NULL,
                    content_id TEXT NOT NULL,
                    campaign_id TEXT,
                    page_views INTEGER DEFAULT 0,
                    unique_visitors INTEGER DEFAULT 0,
                    bounce_rate REAL DEFAULT 0.0,
                    avg_session_duration REAL DEFAULT 0.0,
                    clicks INTEGER DEFAULT 0,
                    conversions INTEGER DEFAULT 0,
                    conversion_rate REAL DEFAULT 0.0,
                    revenue REAL DEFAULT 0.0,
                    cost REAL DEFAULT 0.0,
                    roi REAL DEFAULT 0.0,
                    measured_at TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS plugins (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    version TEXT DEFAULT '1.0.0',
                    enabled INTEGER DEFAULT 0,
                    validated INTEGER DEFAULT 0,
                    code_hash TEXT NOT NULL,
                    performance_score REAL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_state (
                    id TEXT PRIMARY KEY,
                    total_revenue REAL DEFAULT 0.0,
                    total_cost REAL DEFAULT 0.0,
                    roi REAL DEFAULT 0.0,
                    active_opportunities INTEGER DEFAULT 0,
                    active_campaigns INTEGER DEFAULT 0,
                    enabled_plugins INTEGER DEFAULT 0,
                    last_cycle_at TEXT,
                    updated_at TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            conn.commit()
    
    def save_opportunity(self, opportunity: Opportunity) -> None:
        """Save an opportunity to the database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO opportunities 
                (id, keyword, search_volume, competition_score, commercial_intent,
                 estimated_revenue, confidence_score, status, discovered_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                opportunity.id, opportunity.keyword, opportunity.search_volume,
                opportunity.competition_score, opportunity.commercial_intent,
                opportunity.estimated_revenue, opportunity.confidence_score,
                opportunity.status.value, opportunity.discovered_at.isoformat(),
                json.dumps(opportunity.metadata)
            ))
            conn.commit()
    
    def get_opportunities(self, status: Optional[OpportunityStatus] = None) -> List[Opportunity]:
        """Retrieve opportunities, optionally filtered by status."""
        with sqlite3.connect(self.db_path) as conn:
            if status:
                cursor = conn.execute(
                    "SELECT * FROM opportunities WHERE status = ? ORDER BY discovered_at DESC",
                    (status.value,)
                )
            else:
                cursor = conn.execute(
                    "SELECT * FROM opportunities ORDER BY discovered_at DESC"
                )
            
            opportunities = []
            for row in cursor.fetchall():
                opportunities.append(Opportunity(
                    id=row[0], keyword=row[1], search_volume=row[2],
                    competition_score=row[3], commercial_intent=row[4],
                    estimated_revenue=row[5], confidence_score=row[6],
                    status=OpportunityStatus(row[7]),
                    discovered_at=datetime.fromisoformat(row[8]),
                    metadata=json.loads(row[9])
                ))
            return opportunities
    
    def save_content(self, content: Content) -> None:
        """Save content to the database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO content 
                (id, opportunity_id, title, content_type, body, meta_description,
                 keywords, affiliate_links, has_disclosure, created_at, published_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                content.id, content.opportunity_id, content.title,
                content.content_type.value, content.body, content.meta_description,
                json.dumps(content.keywords), json.dumps(content.affiliate_links),
                int(content.has_disclosure), content.created_at.isoformat(),
                content.published_at.isoformat() if content.published_at else None,
                json.dumps(content.metadata)
            ))
            conn.commit()
    
    def save_metrics(self, metrics: Metrics) -> None:
        """Save metrics to the database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO metrics 
                (id, opportunity_id, content_id, campaign_id, page_views, unique_visitors,
                 bounce_rate, avg_session_duration, clicks, conversions, conversion_rate,
                 revenue, cost, roi, measured_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metrics.id, metrics.opportunity_id, metrics.content_id,
                metrics.campaign_id, metrics.page_views, metrics.unique_visitors,
                metrics.bounce_rate, metrics.avg_session_duration, metrics.clicks,
                metrics.conversions, metrics.conversion_rate, metrics.revenue,
                metrics.cost, metrics.roi, metrics.measured_at.isoformat(),
                json.dumps(metrics.metadata)
            ))
            conn.commit()
    
    def get_system_performance(self, days: int = 30) -> Dict[str, Any]:
        """Get system performance metrics for the last N days."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total_opportunities,
                    SUM(revenue) as total_revenue,
                    SUM(cost) as total_cost,
                    AVG(roi) as avg_roi,
                    AVG(conversion_rate) as avg_conversion_rate
                FROM metrics 
                WHERE measured_at >= datetime('now', '-{} days')
            """.format(days))
            
            row = cursor.fetchone()
            return {
                'total_opportunities': row[0] or 0,
                'total_revenue': row[1] or 0.0,
                'total_cost': row[2] or 0.0,
                'avg_roi': row[3] or 0.0,
                'avg_conversion_rate': row[4] or 0.0
            }