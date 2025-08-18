"""
Campaign management and automation for the marketing optimizer.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field

from .platforms import GoogleAdsManager, FacebookAdsManager, AffiliateManager
from .bidding import SmartBiddingOptimizer, BiddingObjective, BiddingStrategy
from ..shared.models import Campaign, Content, Opportunity, CampaignStatus
from ..shared.database import Database

logger = logging.getLogger(__name__)


@dataclass
class CampaignPerformance:
    """Campaign performance metrics."""
    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    cost: float = 0.0
    revenue: float = 0.0
    ctr: float = 0.0
    conversion_rate: float = 0.0
    cpc: float = 0.0
    roi: float = 0.0
    quality_score: float = 0.0


class CampaignManager:
    """Manages campaign lifecycle and optimization across platforms."""
    
    def __init__(
        self, 
        database: Database,
        google_ads_manager: Optional[GoogleAdsManager] = None,
        facebook_ads_manager: Optional[FacebookAdsManager] = None,
        affiliate_manager: Optional[AffiliateManager] = None
    ):
        """
        Initialize campaign manager.
        
        Args:
            database: Database instance for storing campaign data
            google_ads_manager: Google Ads platform manager
            facebook_ads_manager: Facebook Ads platform manager
            affiliate_manager: Affiliate network manager
        """
        self.database = database
        self.google_ads = google_ads_manager
        self.facebook_ads = facebook_ads_manager
        self.affiliate_manager = affiliate_manager
        
        # Initialize bidding optimizer
        self.bidding_optimizer = SmartBiddingOptimizer()
        
        # Campaign automation settings
        self.auto_pause_threshold = 0.5  # Pause if ROI < 0.5
        self.auto_optimize_interval = 24  # Hours between optimizations
        self.min_data_threshold = 100  # Minimum clicks before optimization
        
        logger.info("CampaignManager initialized with platform integrations")
    
    def create_campaign_from_content(
        self, 
        content: Content, 
        platform: str = "google_ads",
        budget: float = 50.0,
        objective: str = "conversions"
    ) -> Optional[Campaign]:
        """
        Create a new marketing campaign for content.
        
        Args:
            content: Content object to promote
            platform: Platform to run campaign on
            budget: Daily budget for the campaign
            objective: Campaign objective (clicks, conversions, etc.)
        
        Returns:
            Created campaign object or None if creation fails
        """
        try:
            # Generate campaign configuration
            campaign_config = self._generate_campaign_config(content, budget, objective)
            
            # Create campaign on platform
            platform_campaign_id = None
            
            if platform == "google_ads" and self.google_ads:
                platform_campaign_id = self.google_ads.create_campaign(campaign_config)
            elif platform == "facebook_ads" and self.facebook_ads:
                platform_campaign_id = self.facebook_ads.create_campaign(campaign_config)
            else:
                logger.error(f"Unsupported platform or manager not available: {platform}")
                return None
            
            if not platform_campaign_id:
                logger.error(f"Failed to create campaign on {platform}")
                return None
            
            # Create campaign record
            campaign = Campaign(
                content_id=content.id,
                platform=platform,
                name=campaign_config['name'],
                budget=budget,
                target_audience=campaign_config.get('target_audience', {}),
                status=CampaignStatus.ACTIVE,
                metadata={
                    'platform_campaign_id': platform_campaign_id,
                    'objective': objective,
                    'keywords': campaign_config.get('keywords', []),
                    'ad_copy': campaign_config.get('ad_copy', {}),
                    'automation_settings': {
                        'auto_optimize': True,
                        'auto_pause_enabled': True,
                        'bidding_strategy': objective
                    }
                }
            )
            
            # Save to database
            # Note: In a real implementation, you'd have a save_campaign method
            logger.info(
                f"Created campaign '{campaign.name}' on {platform} "
                f"for content '{content.title}' with budget ${budget}"
            )
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error creating campaign for content {content.id}: {e}")
            return None
    
    def _generate_campaign_config(
        self, 
        content: Content, 
        budget: float, 
        objective: str
    ) -> Dict[str, Any]:
        """Generate platform-specific campaign configuration."""
        
        # Extract keywords from content
        keywords = content.keywords[:10]  # Limit to top 10 keywords
        
        # Generate ad copy from content
        ad_copy = self._generate_ad_copy(content)
        
        # Define target audience based on content topic
        target_audience = self._generate_target_audience(content)
        
        config = {
            'name': f"{content.title[:50]} - Auto Campaign",
            'budget': budget,
            'keywords': keywords,
            'ad_copy': ad_copy,
            'target_audience': target_audience,
            'objective': objective,
            'landing_page': f"/content/{content.id}",  # Assume content has a URL
            'campaign_type': 'SEARCH' if objective == 'clicks' else 'PERFORMANCE_MAX'
        }
        
        return config
    
    def _generate_ad_copy(self, content: Content) -> Dict[str, str]:
        """Generate ad copy variations from content."""
        title = content.title
        meta_description = content.meta_description
        
        # Create ad variations
        headlines = [
            title[:30] if len(title) <= 30 else title[:27] + "...",
            f"Best {content.keywords[0]}" if content.keywords else "Expert Guide",
            f"Complete {content.keywords[0]} Guide" if content.keywords else "Learn More"
        ]
        
        descriptions = [
            meta_description[:90] if len(meta_description) <= 90 else meta_description[:87] + "...",
            f"Discover the best {content.keywords[0]} options. Expert reviews and recommendations." if content.keywords else "Expert recommendations and reviews.",
            f"Get the complete guide to {content.keywords[0]}. Trusted advice from experts." if content.keywords else "Trusted expert advice and guidance."
        ]
        
        return {
            'headlines': headlines,
            'descriptions': descriptions,
            'display_url': 'expertguide.com',
            'final_url': f"/content/{content.id}"
        }
    
    def _generate_target_audience(self, content: Content) -> Dict[str, Any]:
        """Generate target audience configuration based on content."""
        
        audience_config = {
            'age_range': '25-54',  # Default target age
            'interests': content.keywords[:5],  # Use content keywords as interests
            'locations': ['United States', 'Canada', 'United Kingdom'],
            'languages': ['English']
        }
        
        # Adjust based on content type
        if content.content_type.value == 'product_review':
            audience_config['in_market_segments'] = ['shopping', 'product_research']
            audience_config['custom_intent'] = [f"buy {kw}" for kw in content.keywords[:3]]
            
        elif content.content_type.value == 'blog_post':
            audience_config['affinity_segments'] = ['how_to', 'education']
            
        return audience_config
    
    def optimize_active_campaigns(self) -> Dict[str, Any]:
        """
        Optimize all active campaigns across platforms.
        
        Returns:
            Summary of optimization actions taken
        """
        try:
            optimization_summary = {
                'campaigns_optimized': 0,
                'campaigns_paused': 0,
                'bid_adjustments': 0,
                'budget_adjustments': 0,
                'errors': []
            }
            
            # Get active campaigns from database
            # Note: In a real implementation, you'd fetch from database
            active_campaigns = []  # self.database.get_active_campaigns()
            
            for campaign in active_campaigns:
                try:
                    # Get campaign performance
                    performance = self._get_campaign_performance(campaign)
                    
                    # Check if campaign should be paused
                    if self._should_pause_campaign(campaign, performance):
                        self._pause_campaign(campaign)
                        optimization_summary['campaigns_paused'] += 1
                        continue
                    
                    # Optimize campaign if it has sufficient data
                    if performance.clicks >= self.min_data_threshold:
                        optimization_actions = self._optimize_campaign(campaign, performance)
                        
                        optimization_summary['campaigns_optimized'] += 1
                        optimization_summary['bid_adjustments'] += optimization_actions.get('bid_adjustments', 0)
                        optimization_summary['budget_adjustments'] += optimization_actions.get('budget_adjustments', 0)
                    
                except Exception as e:
                    error_msg = f"Error optimizing campaign {campaign.id}: {e}"
                    logger.error(error_msg)
                    optimization_summary['errors'].append(error_msg)
            
            logger.info(f"Campaign optimization completed: {optimization_summary}")
            return optimization_summary
            
        except Exception as e:
            logger.error(f"Error during campaign optimization: {e}")
            return {'error': str(e)}
    
    def _get_campaign_performance(self, campaign: Campaign) -> CampaignPerformance:
        """Get current performance metrics for a campaign."""
        
        platform_campaign_id = campaign.metadata.get('platform_campaign_id')
        
        try:
            if campaign.platform == 'google_ads' and self.google_ads:
                metrics = self.google_ads.get_campaign_metrics(platform_campaign_id)
            elif campaign.platform == 'facebook_ads' and self.facebook_ads:
                metrics = self.facebook_ads.get_campaign_metrics(platform_campaign_id)
            else:
                # Fallback to simulated metrics
                metrics = self._generate_simulated_metrics(campaign)
            
            # Convert to CampaignPerformance object
            performance = CampaignPerformance(
                impressions=metrics.get('impressions', 0),
                clicks=metrics.get('clicks', 0),
                conversions=metrics.get('conversions', 0),
                cost=metrics.get('cost', 0.0),
                ctr=metrics.get('ctr', 0.0),
                conversion_rate=metrics.get('conversion_rate', 0.0),
                cpc=metrics.get('cpc', 0.0),
                quality_score=metrics.get('quality_score', 5.0)
            )
            
            # Calculate revenue and ROI (would come from affiliate tracking)
            estimated_revenue = performance.conversions * 25.0  # $25 average commission
            performance.revenue = estimated_revenue
            performance.roi = estimated_revenue / performance.cost if performance.cost > 0 else 0
            
            return performance
            
        except Exception as e:
            logger.error(f"Error getting campaign performance for {campaign.id}: {e}")
            return CampaignPerformance()
    
    def _generate_simulated_metrics(self, campaign: Campaign) -> Dict[str, Any]:
        """Generate simulated metrics for demonstration purposes."""
        
        # Use campaign ID as seed for consistent "random" metrics
        seed = hash(campaign.id) % 10000
        
        impressions = seed + 1000
        clicks = int(impressions * 0.02)  # 2% CTR
        cost = clicks * 1.25  # $1.25 CPC
        conversions = int(clicks * 0.05)  # 5% conversion rate
        
        return {
            'impressions': impressions,
            'clicks': clicks,
            'conversions': conversions,
            'cost': round(cost, 2),
            'ctr': round(clicks / impressions * 100, 2),
            'conversion_rate': round(conversions / clicks * 100 if clicks > 0 else 0, 2),
            'cpc': round(cost / clicks if clicks > 0 else 0, 2),
            'quality_score': 5.0 + (seed % 5)
        }
    
    def _should_pause_campaign(self, campaign: Campaign, performance: CampaignPerformance) -> bool:
        """Determine if a campaign should be automatically paused."""
        
        # Check automation settings
        auto_pause_enabled = campaign.metadata.get('automation_settings', {}).get('auto_pause_enabled', True)
        if not auto_pause_enabled:
            return False
        
        # Pause if ROI is below threshold
        if performance.roi < self.auto_pause_threshold:
            logger.warning(f"Campaign {campaign.id} ROI ({performance.roi:.2f}) below threshold ({self.auto_pause_threshold})")
            return True
        
        # Pause if cost exceeds budget by more than 20%
        if performance.cost > campaign.budget * 1.2:
            logger.warning(f"Campaign {campaign.id} cost (${performance.cost}) exceeds budget (${campaign.budget})")
            return True
        
        # Pause if conversion rate is extremely low (< 1%) with sufficient data
        if performance.clicks > 200 and performance.conversion_rate < 1.0:
            logger.warning(f"Campaign {campaign.id} conversion rate ({performance.conversion_rate}%) critically low")
            return True
        
        return False
    
    def _pause_campaign(self, campaign: Campaign):
        """Pause a campaign on the platform."""
        
        platform_campaign_id = campaign.metadata.get('platform_campaign_id')
        
        try:
            if campaign.platform == 'google_ads' and self.google_ads:
                success = self.google_ads.pause_campaign(platform_campaign_id)
            elif campaign.platform == 'facebook_ads' and self.facebook_ads:
                success = self.facebook_ads.pause_campaign(platform_campaign_id)
            else:
                success = True  # Simulate success
            
            if success:
                campaign.status = CampaignStatus.PAUSED
                # In a real implementation, you'd update the database
                logger.info(f"Paused campaign {campaign.id} due to poor performance")
            else:
                logger.error(f"Failed to pause campaign {campaign.id}")
                
        except Exception as e:
            logger.error(f"Error pausing campaign {campaign.id}: {e}")
    
    def _optimize_campaign(self, campaign: Campaign, performance: CampaignPerformance) -> Dict[str, int]:
        """Apply optimizations to a campaign."""
        
        optimization_actions = {
            'bid_adjustments': 0,
            'budget_adjustments': 0,
            'keyword_optimizations': 0
        }
        
        try:
            platform_campaign_id = campaign.metadata.get('platform_campaign_id')
            
            # Determine bidding objective
            objective_map = {
                'clicks': BiddingObjective.MAXIMIZE_CLICKS,
                'conversions': BiddingObjective.MAXIMIZE_CONVERSIONS,
                'revenue': BiddingObjective.TARGET_ROAS
            }
            objective = objective_map.get(
                campaign.metadata.get('objective', 'conversions'),
                BiddingObjective.MAXIMIZE_CONVERSIONS
            )
            
            # Optimize bids using smart bidding
            bid_optimizations = self._optimize_bids(campaign, performance, objective)
            if bid_optimizations:
                optimization_actions['bid_adjustments'] = len(bid_optimizations)
            
            # Adjust budget based on performance
            budget_adjustment = self._optimize_budget(campaign, performance)
            if budget_adjustment != 1.0:
                optimization_actions['budget_adjustments'] = 1
            
            # Apply optimizations to platform
            if campaign.platform == 'google_ads' and self.google_ads:
                self.google_ads.optimize_campaign(platform_campaign_id, {
                    'type': 'comprehensive',
                    'bid_adjustments': bid_optimizations,
                    'budget_multiplier': budget_adjustment
                })
            elif campaign.platform == 'facebook_ads' and self.facebook_ads:
                self.facebook_ads.optimize_campaign(platform_campaign_id, {
                    'type': 'performance_optimization',
                    'budget_multiplier': budget_adjustment
                })
            
            logger.info(f"Applied optimizations to campaign {campaign.id}: {optimization_actions}")
            
        except Exception as e:
            logger.error(f"Error optimizing campaign {campaign.id}: {e}")
        
        return optimization_actions
    
    def _optimize_bids(
        self, 
        campaign: Campaign, 
        performance: CampaignPerformance,
        objective: BiddingObjective
    ) -> Dict[str, float]:
        """Optimize keyword bids for a campaign."""
        
        try:
            # Prepare campaign data for optimization
            campaign_data = {
                'keywords': {},
                'performance': {
                    'roi': performance.roi,
                    'avg_ctr': performance.ctr / 100,
                    'avg_conversion_rate': performance.conversion_rate / 100,
                    'budget_utilization': min(1.0, performance.cost / campaign.budget)
                }
            }
            
            # Add keyword data (simplified for this example)
            keywords = campaign.metadata.get('keywords', [])
            for keyword in keywords:
                campaign_data['keywords'][keyword] = {
                    'current_bid': 1.5,  # Default bid
                    'avg_cpc': performance.cpc,
                    'conversion_rate': performance.conversion_rate / 100,
                    'quality_score': performance.quality_score,
                    'competition': 0.6,  # Default competition
                    'search_volume': 5000  # Default search volume
                }
            
            # Optimize bids
            constraints = {
                'max_bid': campaign.budget * 0.1,  # Max 10% of budget per keyword
                'min_bid': 0.25,
                'target_roas': 4.0,
                'avg_order_value': 50.0
            }
            
            optimized_bids = self.bidding_optimizer.optimize_campaign_bids(
                campaign_data, objective, constraints
            )
            
            return optimized_bids
            
        except Exception as e:
            logger.error(f"Error optimizing bids for campaign {campaign.id}: {e}")
            return {}
    
    def _optimize_budget(self, campaign: Campaign, performance: CampaignPerformance) -> float:
        """Calculate optimal budget adjustment multiplier."""
        
        try:
            current_roi = performance.roi
            
            # Increase budget for profitable campaigns
            if current_roi > 2.0:
                return 1.2  # Increase by 20%
            elif current_roi > 1.5:
                return 1.1  # Increase by 10%
            
            # Decrease budget for unprofitable campaigns
            elif current_roi < 0.8:
                return 0.8  # Decrease by 20%
            elif current_roi < 1.0:
                return 0.9  # Decrease by 10%
            
            # No change for campaigns with ROI between 1.0-1.5
            return 1.0
            
        except Exception as e:
            logger.error(f"Error calculating budget optimization for campaign {campaign.id}: {e}")
            return 1.0
    
    def get_campaign_insights(self, campaign_id: str) -> Dict[str, Any]:
        """Get detailed insights and recommendations for a campaign."""
        
        try:
            # In a real implementation, you'd fetch the campaign from database
            # For now, we'll return example insights
            
            insights = {
                'campaign_id': campaign_id,
                'performance_summary': {
                    'status': 'performing_well',
                    'key_metrics': {
                        'roi': 2.3,
                        'conversion_rate': 4.2,
                        'cost_efficiency': 'good'
                    }
                },
                'recommendations': [
                    'Consider increasing budget by 15% to capture more conversions',
                    'Test new ad copy variations to improve CTR',
                    'Add negative keywords to reduce irrelevant traffic'
                ],
                'optimization_opportunities': [
                    {
                        'type': 'bid_adjustment',
                        'impact': 'medium',
                        'description': 'Increase bids on high-converting keywords'
                    },
                    {
                        'type': 'audience_expansion',
                        'impact': 'high',
                        'description': 'Target lookalike audiences based on converters'
                    }
                ],
                'generated_at': datetime.now().isoformat()
            }
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating insights for campaign {campaign_id}: {e}")
            return {'error': str(e)}