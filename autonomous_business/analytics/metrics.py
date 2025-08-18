"""
Metrics collection and KPI calculation for the autonomous business system.
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import numpy as np

from ..shared.models import Opportunity, Content, Campaign, Metrics
from ..shared.database import Database

logger = logging.getLogger(__name__)


@dataclass
class KPISnapshot:
    """Snapshot of key performance indicators."""
    timestamp: datetime
    total_revenue: float
    total_cost: float
    roi: float
    conversion_rate: float
    customer_acquisition_cost: float
    lifetime_value: float
    content_performance_score: float
    campaign_efficiency: float


class MetricsCollector:
    """Collects and aggregates performance metrics from various sources."""
    
    def __init__(self, database: Database):
        """
        Initialize metrics collector.
        
        Args:
            database: Database instance for storing and retrieving metrics
        """
        self.database = database
        
        logger.info("MetricsCollector initialized")
    
    def collect_opportunity_metrics(self, opportunity_id: str) -> Dict[str, Any]:
        """
        Collect comprehensive metrics for an opportunity.
        
        Args:
            opportunity_id: ID of the opportunity to analyze
        
        Returns:
            Dictionary containing all metrics for the opportunity
        """
        try:
            # In a real implementation, these would come from database queries
            # For now, we'll simulate the data collection process
            
            metrics = {
                'opportunity_id': opportunity_id,
                'discovery_date': datetime.now() - timedelta(days=30),
                'content_created': 1,
                'campaigns_launched': 2,
                'total_investment': 150.0,
                'total_revenue': 350.0,
                'roi': 2.33,
                'content_metrics': self._collect_content_metrics(opportunity_id),
                'campaign_metrics': self._collect_campaign_metrics(opportunity_id),
                'affiliate_metrics': self._collect_affiliate_metrics(opportunity_id),
                'organic_metrics': self._collect_organic_metrics(opportunity_id)
            }
            
            logger.info(f"Collected metrics for opportunity {opportunity_id}")
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting metrics for opportunity {opportunity_id}: {e}")
            return {}
    
    def _collect_content_metrics(self, opportunity_id: str) -> Dict[str, Any]:
        """Collect metrics related to content performance."""
        
        # Simulated content metrics
        return {
            'page_views': 15000,
            'unique_visitors': 12000,
            'bounce_rate': 0.35,
            'avg_session_duration': 245,  # seconds
            'social_shares': 150,
            'comments': 25,
            'time_on_page': 180,
            'scroll_depth': 0.75,
            'ctr_to_affiliates': 0.03,
            'seo_ranking': {
                'avg_position': 8.5,
                'impressions': 50000,
                'clicks': 1500,
                'ctr': 0.03
            }
        }
    
    def _collect_campaign_metrics(self, opportunity_id: str) -> Dict[str, Any]:
        """Collect metrics from advertising campaigns."""
        
        # Simulated campaign metrics aggregated across platforms
        return {
            'total_spend': 120.0,
            'impressions': 45000,
            'clicks': 900,
            'conversions': 45,
            'ctr': 0.02,
            'conversion_rate': 0.05,
            'cpc': 0.133,
            'cpa': 2.67,
            'quality_score': 7.2,
            'platform_breakdown': {
                'google_ads': {
                    'spend': 80.0,
                    'conversions': 30,
                    'roi': 2.5
                },
                'facebook_ads': {
                    'spend': 40.0,
                    'conversions': 15,
                    'roi': 2.0
                }
            }
        }
    
    def _collect_affiliate_metrics(self, opportunity_id: str) -> Dict[str, Any]:
        """Collect metrics from affiliate programs."""
        
        # Simulated affiliate metrics
        return {
            'total_clicks': 450,
            'conversions': 22,
            'conversion_rate': 0.049,
            'commission_earned': 330.0,
            'average_order_value': 65.0,
            'epc': 0.73,  # Earnings per click
            'network_breakdown': {
                'amazon': {
                    'clicks': 300,
                    'conversions': 15,
                    'commission': 225.0
                },
                'other_networks': {
                    'clicks': 150,
                    'conversions': 7,
                    'commission': 105.0
                }
            }
        }
    
    def _collect_organic_metrics(self, opportunity_id: str) -> Dict[str, Any]:
        """Collect organic traffic and engagement metrics."""
        
        # Simulated organic metrics
        return {
            'organic_traffic': 8500,
            'direct_traffic': 2000,
            'referral_traffic': 1500,
            'social_traffic': 1000,
            'email_traffic': 500,
            'search_rankings': {
                'primary_keyword': 8,
                'secondary_keywords': [12, 15, 22, 7],
                'featured_snippets': 1
            },
            'backlinks': 25,
            'domain_authority_boost': 0.5
        }
    
    def collect_system_metrics(self, time_period: int = 30) -> Dict[str, Any]:
        """
        Collect system-wide performance metrics.
        
        Args:
            time_period: Number of days to analyze
        
        Returns:
            System-wide metrics dictionary
        """
        try:
            # Get system performance data from database
            performance_data = self.database.get_system_performance(days=time_period)
            
            # Calculate additional system metrics
            system_metrics = {
                'time_period_days': time_period,
                'total_opportunities': performance_data.get('total_opportunities', 0),
                'successful_opportunities': 0,  # Would calculate from database
                'success_rate': 0.0,
                'average_roi': performance_data.get('avg_roi', 0),
                'total_revenue': performance_data.get('total_revenue', 0),
                'total_cost': performance_data.get('total_cost', 0),
                'profit_margin': 0.0,
                'content_velocity': 0.0,  # Content pieces per day
                'campaign_efficiency': 0.0,  # ROI per campaign
                'automation_rate': 0.95,  # Percentage of automated tasks
                'error_rate': 0.02,  # System error rate
                'uptime': 0.999  # System uptime percentage
            }
            
            # Calculate derived metrics
            total_revenue = system_metrics['total_revenue']
            total_cost = system_metrics['total_cost']
            
            if total_revenue > 0:
                system_metrics['profit_margin'] = (total_revenue - total_cost) / total_revenue
            
            if system_metrics['total_opportunities'] > 0:
                system_metrics['success_rate'] = system_metrics['successful_opportunities'] / system_metrics['total_opportunities']
            
            system_metrics['content_velocity'] = system_metrics['total_opportunities'] / time_period
            
            logger.info(f"Collected system metrics for {time_period} days")
            return system_metrics
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            return {}
    
    def track_user_journey(self, user_id: str, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Track and analyze user journey through content and conversion funnel.
        
        Args:
            user_id: Unique user identifier
            session_data: Session tracking data
        
        Returns:
            User journey analytics
        """
        try:
            journey_metrics = {
                'user_id': user_id,
                'session_start': session_data.get('start_time'),
                'session_duration': session_data.get('duration', 0),
                'pages_visited': len(session_data.get('pages', [])),
                'content_interactions': session_data.get('interactions', 0),
                'affiliate_clicks': session_data.get('affiliate_clicks', 0),
                'conversions': session_data.get('conversions', 0),
                'revenue_generated': session_data.get('revenue', 0.0),
                'traffic_source': session_data.get('source', 'direct'),
                'device_type': session_data.get('device', 'desktop'),
                'conversion_path': session_data.get('conversion_path', [])
            }
            
            # Calculate engagement score
            engagement_score = self._calculate_engagement_score(journey_metrics)
            journey_metrics['engagement_score'] = engagement_score
            
            # Determine user segment
            user_segment = self._categorize_user(journey_metrics)
            journey_metrics['user_segment'] = user_segment
            
            return journey_metrics
            
        except Exception as e:
            logger.error(f"Error tracking user journey for {user_id}: {e}")
            return {}
    
    def _calculate_engagement_score(self, journey_metrics: Dict[str, Any]) -> float:
        """Calculate user engagement score based on journey metrics."""
        
        score = 0.0
        
        # Session duration (max 10 points)
        duration = journey_metrics.get('session_duration', 0)
        score += min(10, duration / 60)  # 1 point per minute, max 10
        
        # Pages visited (max 5 points)
        pages = journey_metrics.get('pages_visited', 0)
        score += min(5, pages)
        
        # Content interactions (max 5 points)
        interactions = journey_metrics.get('content_interactions', 0)
        score += min(5, interactions)
        
        # Affiliate clicks (max 5 points)
        affiliate_clicks = journey_metrics.get('affiliate_clicks', 0)
        score += min(5, affiliate_clicks * 2)
        
        # Conversions (max 10 points)
        conversions = journey_metrics.get('conversions', 0)
        score += min(10, conversions * 10)
        
        return round(score, 2)
    
    def _categorize_user(self, journey_metrics: Dict[str, Any]) -> str:
        """Categorize user based on behavior patterns."""
        
        engagement_score = journey_metrics.get('engagement_score', 0)
        conversions = journey_metrics.get('conversions', 0)
        affiliate_clicks = journey_metrics.get('affiliate_clicks', 0)
        
        if conversions > 0:
            return 'converter'
        elif affiliate_clicks > 2:
            return 'high_intent'
        elif engagement_score > 15:
            return 'engaged_browser'
        elif engagement_score > 5:
            return 'casual_visitor'
        else:
            return 'bouncer'


class KPICalculator:
    """Calculates key performance indicators and business metrics."""
    
    def __init__(self, database: Database):
        """
        Initialize KPI calculator.
        
        Args:
            database: Database instance for data access
        """
        self.database = database
        
        logger.info("KPICalculator initialized")
    
    def calculate_current_kpis(self) -> KPISnapshot:
        """
        Calculate current KPIs for the system.
        
        Returns:
            KPISnapshot object with current metrics
        """
        try:
            # Get recent performance data
            performance_data = self.database.get_system_performance(days=30)
            
            # Calculate KPIs
            total_revenue = performance_data.get('total_revenue', 0)
            total_cost = performance_data.get('total_cost', 0)
            roi = total_revenue / total_cost if total_cost > 0 else 0
            
            conversion_rate = performance_data.get('avg_conversion_rate', 0)
            
            # Calculate additional KPIs
            customer_acquisition_cost = self._calculate_cac(performance_data)
            lifetime_value = self._calculate_ltv(performance_data)
            content_performance_score = self._calculate_content_score(performance_data)
            campaign_efficiency = self._calculate_campaign_efficiency(performance_data)
            
            kpi_snapshot = KPISnapshot(
                timestamp=datetime.now(),
                total_revenue=total_revenue,
                total_cost=total_cost,
                roi=roi,
                conversion_rate=conversion_rate,
                customer_acquisition_cost=customer_acquisition_cost,
                lifetime_value=lifetime_value,
                content_performance_score=content_performance_score,
                campaign_efficiency=campaign_efficiency
            )
            
            logger.info(f"Calculated current KPIs: ROI={roi:.2f}, Revenue=${total_revenue:.2f}")
            return kpi_snapshot
            
        except Exception as e:
            logger.error(f"Error calculating KPIs: {e}")
            return KPISnapshot(
                timestamp=datetime.now(),
                total_revenue=0, total_cost=0, roi=0, conversion_rate=0,
                customer_acquisition_cost=0, lifetime_value=0,
                content_performance_score=0, campaign_efficiency=0
            )
    
    def _calculate_cac(self, performance_data: Dict[str, Any]) -> float:
        """Calculate Customer Acquisition Cost."""
        
        total_marketing_cost = performance_data.get('total_cost', 0)
        new_customers = performance_data.get('total_opportunities', 1)  # Simplified
        
        return total_marketing_cost / new_customers if new_customers > 0 else 0
    
    def _calculate_ltv(self, performance_data: Dict[str, Any]) -> float:
        """Calculate Customer Lifetime Value."""
        
        # Simplified LTV calculation
        avg_order_value = 50.0  # Estimated
        purchase_frequency = 2.0  # Purchases per year
        customer_lifespan = 2.0  # Years
        
        return avg_order_value * purchase_frequency * customer_lifespan
    
    def _calculate_content_score(self, performance_data: Dict[str, Any]) -> float:
        """Calculate overall content performance score."""
        
        # This would be based on content engagement, conversions, etc.
        # For now, we'll use a simplified calculation
        
        conversion_rate = performance_data.get('avg_conversion_rate', 0)
        roi = performance_data.get('avg_roi', 0)
        
        # Score based on conversion rate and ROI
        score = (conversion_rate * 10) + (roi * 20)
        return min(100, max(0, score))  # Normalize to 0-100
    
    def _calculate_campaign_efficiency(self, performance_data: Dict[str, Any]) -> float:
        """Calculate campaign efficiency score."""
        
        total_revenue = performance_data.get('total_revenue', 0)
        total_cost = performance_data.get('total_cost', 1)
        
        # Efficiency score based on revenue per dollar spent
        efficiency = total_revenue / total_cost
        
        # Normalize to 0-100 scale
        return min(100, efficiency * 20)
    
    def calculate_trend_analysis(self, days: int = 90) -> Dict[str, Any]:
        """
        Calculate trend analysis for key metrics over time.
        
        Args:
            days: Number of days to analyze
        
        Returns:
            Trend analysis data
        """
        try:
            # This would involve time-series analysis of metrics
            # For now, we'll simulate trend data
            
            trend_data = {
                'analysis_period': days,
                'revenue_trend': {
                    'direction': 'increasing',
                    'rate': 0.15,  # 15% growth
                    'confidence': 0.85
                },
                'roi_trend': {
                    'direction': 'stable',
                    'rate': 0.02,  # 2% growth
                    'confidence': 0.90
                },
                'conversion_rate_trend': {
                    'direction': 'increasing',
                    'rate': 0.08,  # 8% improvement
                    'confidence': 0.75
                },
                'cost_efficiency_trend': {
                    'direction': 'improving',
                    'rate': 0.12,  # 12% improvement
                    'confidence': 0.80
                },
                'seasonal_patterns': {
                    'peak_months': [11, 12],  # November, December
                    'low_months': [1, 2],     # January, February
                    'growth_months': [9, 10]  # September, October
                }
            }
            
            logger.info(f"Calculated trend analysis for {days} days")
            return trend_data
            
        except Exception as e:
            logger.error(f"Error calculating trend analysis: {e}")
            return {}
    
    def generate_performance_report(self, period: str = "monthly") -> Dict[str, Any]:
        """
        Generate comprehensive performance report.
        
        Args:
            period: Report period (daily, weekly, monthly, quarterly)
        
        Returns:
            Performance report data
        """
        try:
            period_days = {
                'daily': 1,
                'weekly': 7,
                'monthly': 30,
                'quarterly': 90
            }.get(period, 30)
            
            # Get current KPIs
            current_kpis = self.calculate_current_kpis()
            
            # Get system metrics
            system_metrics = self.database.get_system_performance(days=period_days)
            
            # Generate report
            report = {
                'report_period': period,
                'generated_at': datetime.now(),
                'executive_summary': {
                    'total_revenue': current_kpis.total_revenue,
                    'total_cost': current_kpis.total_cost,
                    'net_profit': current_kpis.total_revenue - current_kpis.total_cost,
                    'roi': current_kpis.roi,
                    'key_wins': self._identify_key_wins(system_metrics),
                    'areas_for_improvement': self._identify_improvements(system_metrics)
                },
                'detailed_metrics': {
                    'revenue_breakdown': self._breakdown_revenue(system_metrics),
                    'cost_breakdown': self._breakdown_costs(system_metrics),
                    'conversion_metrics': self._analyze_conversions(system_metrics),
                    'content_performance': self._analyze_content_performance(system_metrics)
                },
                'recommendations': self._generate_recommendations(current_kpis, system_metrics),
                'forecast': self._generate_forecast(current_kpis, period_days)
            }
            
            logger.info(f"Generated {period} performance report")
            return report
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return {}
    
    def _identify_key_wins(self, metrics: Dict[str, Any]) -> List[str]:
        """Identify key wins from metrics data."""
        
        wins = []
        
        roi = metrics.get('avg_roi', 0)
        if roi > 2.0:
            wins.append(f"Strong ROI of {roi:.1f}x achieved")
        
        revenue = metrics.get('total_revenue', 0)
        if revenue > 1000:
            wins.append(f"Generated ${revenue:.0f} in revenue")
        
        conversion_rate = metrics.get('avg_conversion_rate', 0)
        if conversion_rate > 3.0:
            wins.append(f"High conversion rate of {conversion_rate:.1f}%")
        
        return wins
    
    def _identify_improvements(self, metrics: Dict[str, Any]) -> List[str]:
        """Identify areas for improvement from metrics data."""
        
        improvements = []
        
        roi = metrics.get('avg_roi', 0)
        if roi < 1.5:
            improvements.append("Improve ROI through better targeting and optimization")
        
        cost = metrics.get('total_cost', 0)
        revenue = metrics.get('total_revenue', 0)
        if cost / revenue > 0.6:
            improvements.append("Reduce marketing costs relative to revenue")
        
        conversion_rate = metrics.get('avg_conversion_rate', 0)
        if conversion_rate < 2.0:
            improvements.append("Optimize conversion funnel to increase conversion rate")
        
        return improvements
    
    def _breakdown_revenue(self, metrics: Dict[str, Any]) -> Dict[str, float]:
        """Break down revenue by source."""
        
        total_revenue = metrics.get('total_revenue', 0)
        
        return {
            'affiliate_commissions': total_revenue * 0.7,
            'advertising_revenue': total_revenue * 0.2,
            'direct_sales': total_revenue * 0.1
        }
    
    def _breakdown_costs(self, metrics: Dict[str, Any]) -> Dict[str, float]:
        """Break down costs by category."""
        
        total_cost = metrics.get('total_cost', 0)
        
        return {
            'advertising_spend': total_cost * 0.8,
            'content_creation': total_cost * 0.15,
            'platform_fees': total_cost * 0.05
        }
    
    def _analyze_conversions(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze conversion metrics."""
        
        return {
            'total_conversions': metrics.get('total_opportunities', 0) * 20,  # Estimated
            'conversion_rate': metrics.get('avg_conversion_rate', 0),
            'average_order_value': 50.0,  # Estimated
            'conversion_value': metrics.get('total_revenue', 0)
        }
    
    def _analyze_content_performance(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze content performance metrics."""
        
        return {
            'total_content_pieces': metrics.get('total_opportunities', 0),
            'avg_revenue_per_content': metrics.get('total_revenue', 0) / max(1, metrics.get('total_opportunities', 1)),
            'top_performing_categories': ['technology', 'lifestyle', 'health'],
            'content_roi': metrics.get('avg_roi', 0)
        }
    
    def _generate_recommendations(self, kpis: KPISnapshot, metrics: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on performance data."""
        
        recommendations = []
        
        if kpis.roi < 2.0:
            recommendations.append("Focus on higher-converting keywords and audiences")
        
        if kpis.customer_acquisition_cost > kpis.lifetime_value * 0.3:
            recommendations.append("Reduce customer acquisition costs or increase lifetime value")
        
        if kpis.conversion_rate < 3.0:
            recommendations.append("Optimize landing pages and calls-to-action")
        
        recommendations.append("Continue testing and iterating on successful strategies")
        
        return recommendations
    
    def _generate_forecast(self, kpis: KPISnapshot, period_days: int) -> Dict[str, Any]:
        """Generate performance forecast based on current trends."""
        
        # Simple linear projection
        daily_revenue = kpis.total_revenue / period_days
        daily_cost = kpis.total_cost / period_days
        
        next_period_revenue = daily_revenue * period_days * 1.1  # 10% growth
        next_period_cost = daily_cost * period_days * 1.05      # 5% cost increase
        
        return {
            'next_period_revenue': next_period_revenue,
            'next_period_cost': next_period_cost,
            'forecasted_roi': next_period_revenue / next_period_cost if next_period_cost > 0 else 0,
            'confidence_level': 0.7,
            'assumptions': [
                'Current growth trends continue',
                'No major market changes',
                'Continued optimization efforts'
            ]
        }