"""
Main marketing optimizer that orchestrates all marketing activities.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .platforms import GoogleAdsManager, FacebookAdsManager, AffiliateManager
from .campaigns import CampaignManager
from .bidding import SmartBiddingOptimizer, BiddingObjective
from ..shared.models import Content, Opportunity, Campaign
from ..shared.database import Database

logger = logging.getLogger(__name__)


class MarketingOptimizer:
    """Main marketing optimizer that coordinates all marketing activities."""
    
    def __init__(
        self,
        database: Database,
        platform_configs: Dict[str, Dict[str, str]],
        optimization_settings: Dict[str, Any] = None
    ):
        """
        Initialize marketing optimizer.
        
        Args:
            database: Database instance
            platform_configs: Configuration for different platforms
            optimization_settings: Global optimization settings
        """
        self.database = database
        self.optimization_settings = optimization_settings or {}
        
        # Initialize platform managers
        self.google_ads = self._init_google_ads(platform_configs.get('google_ads', {}))
        self.facebook_ads = self._init_facebook_ads(platform_configs.get('facebook_ads', {}))
        self.affiliate_manager = self._init_affiliate_manager(platform_configs.get('affiliate', {}))
        
        # Initialize campaign manager
        self.campaign_manager = CampaignManager(
            database=database,
            google_ads_manager=self.google_ads,
            facebook_ads_manager=self.facebook_ads,
            affiliate_manager=self.affiliate_manager
        )
        
        # Marketing automation settings
        self.auto_create_campaigns = self.optimization_settings.get('auto_create_campaigns', True)
        self.default_campaign_budget = self.optimization_settings.get('default_campaign_budget', 50.0)
        self.max_campaigns_per_content = self.optimization_settings.get('max_campaigns_per_content', 2)
        self.roi_threshold = self.optimization_settings.get('roi_threshold', 1.2)
        
        logger.info("MarketingOptimizer initialized with platform integrations")
    
    def _init_google_ads(self, config: Dict[str, str]) -> Optional[GoogleAdsManager]:
        """Initialize Google Ads manager if configuration is provided."""
        if all(key in config for key in ['client_id', 'client_secret', 'refresh_token', 'customer_id']):
            try:
                return GoogleAdsManager(
                    client_id=config['client_id'],
                    client_secret=config['client_secret'],
                    refresh_token=config['refresh_token'],
                    customer_id=config['customer_id']
                )
            except Exception as e:
                logger.error(f"Failed to initialize Google Ads manager: {e}")
        return None
    
    def _init_facebook_ads(self, config: Dict[str, str]) -> Optional[FacebookAdsManager]:
        """Initialize Facebook Ads manager if configuration is provided."""
        if all(key in config for key in ['access_token', 'ad_account_id']):
            try:
                return FacebookAdsManager(
                    access_token=config['access_token'],
                    ad_account_id=config['ad_account_id']
                )
            except Exception as e:
                logger.error(f"Failed to initialize Facebook Ads manager: {e}")
        return None
    
    def _init_affiliate_manager(self, config: Dict[str, Dict[str, str]]) -> Optional[AffiliateManager]:
        """Initialize affiliate manager if configuration is provided."""
        if config:
            try:
                return AffiliateManager(affiliate_configs=config)
            except Exception as e:
                logger.error(f"Failed to initialize Affiliate manager: {e}")
        return None
    
    def promote_content(
        self, 
        content: Content, 
        promotion_strategy: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Create and launch marketing campaigns for content.
        
        Args:
            content: Content to promote
            promotion_strategy: Custom promotion strategy settings
        
        Returns:
            Summary of promotion actions taken
        """
        try:
            strategy = promotion_strategy or self._generate_promotion_strategy(content)
            
            promotion_results = {
                'content_id': content.id,
                'campaigns_created': [],
                'affiliate_links_added': [],
                'total_budget_allocated': 0.0,
                'estimated_reach': 0,
                'errors': []
            }
            
            # Create affiliate links for content
            if self.affiliate_manager and strategy.get('use_affiliate_links', True):
                affiliate_results = self._add_affiliate_links(content, strategy)
                promotion_results['affiliate_links_added'] = affiliate_results
            
            # Create advertising campaigns
            if strategy.get('create_campaigns', True):
                campaign_results = self._create_advertising_campaigns(content, strategy)
                promotion_results['campaigns_created'] = campaign_results['campaigns']
                promotion_results['total_budget_allocated'] = campaign_results['total_budget']
                promotion_results['estimated_reach'] = campaign_results['estimated_reach']
                promotion_results['errors'].extend(campaign_results['errors'])
            
            # Schedule content for social media
            if strategy.get('social_media_promotion', True):
                social_results = self._schedule_social_media(content, strategy)
                promotion_results['social_scheduled'] = social_results
            
            logger.info(
                f"Content promotion completed for '{content.title}': "
                f"{len(promotion_results['campaigns_created'])} campaigns, "
                f"${promotion_results['total_budget_allocated']} budget"
            )
            
            return promotion_results
            
        except Exception as e:
            logger.error(f"Error promoting content {content.id}: {e}")
            return {'error': str(e)}
    
    def _generate_promotion_strategy(self, content: Content) -> Dict[str, Any]:
        """Generate promotion strategy based on content characteristics."""
        
        strategy = {
            'use_affiliate_links': True,
            'create_campaigns': True,
            'social_media_promotion': True,
            'platforms': [],
            'budget_allocation': {},
            'target_demographics': {},
            'campaign_objectives': []
        }
        
        # Determine platforms based on content type
        if content.content_type.value == 'product_review':
            strategy['platforms'] = ['google_ads', 'facebook_ads']
            strategy['campaign_objectives'] = ['conversions']
            strategy['budget_allocation'] = {'google_ads': 0.7, 'facebook_ads': 0.3}
            
        elif content.content_type.value == 'blog_post':
            strategy['platforms'] = ['google_ads']
            strategy['campaign_objectives'] = ['clicks', 'conversions']
            strategy['budget_allocation'] = {'google_ads': 1.0}
            
        elif content.content_type.value == 'social_media':
            strategy['platforms'] = ['facebook_ads']
            strategy['campaign_objectives'] = ['engagement']
            strategy['budget_allocation'] = {'facebook_ads': 1.0}
        
        # Adjust budget based on content confidence score
        base_budget = self.default_campaign_budget
        if hasattr(content, 'opportunity_id'):
            # In a real implementation, you'd fetch the opportunity
            # and use its confidence score to adjust budget
            confidence_multiplier = 1.0  # Default
            base_budget *= confidence_multiplier
        
        strategy['total_budget'] = base_budget
        
        return strategy
    
    def _add_affiliate_links(self, content: Content, strategy: Dict[str, Any]) -> List[Dict[str, str]]:
        """Add affiliate links to content where appropriate."""
        
        affiliate_links = []
        
        try:
            if not self.affiliate_manager:
                return affiliate_links
            
            # Identify products mentioned in content that could have affiliate links
            # This is a simplified example - in production, you'd use NLP to identify products
            
            keywords = content.keywords
            for keyword in keywords[:3]:  # Limit to top 3 keywords
                
                # Generate example product URLs (in production, these would come from product APIs)
                if 'amazon' in keyword.lower() or any(term in keyword.lower() for term in ['product', 'review', 'buy']):
                    product_url = f"https://amazon.com/dp/EXAMPLE123"  # Example URL
                    
                    affiliate_link = self.affiliate_manager.generate_affiliate_link(
                        product_url=product_url,
                        network='amazon',
                        campaign_id=f"content_{content.id}"
                    )
                    
                    affiliate_links.append({
                        'keyword': keyword,
                        'original_url': product_url,
                        'affiliate_url': affiliate_link,
                        'network': 'amazon'
                    })
            
            # Update content with affiliate links (in production, you'd update the content)
            content.affiliate_links = [link['affiliate_url'] for link in affiliate_links]
            
            logger.info(f"Added {len(affiliate_links)} affiliate links to content {content.id}")
            
        except Exception as e:
            logger.error(f"Error adding affiliate links to content {content.id}: {e}")
        
        return affiliate_links
    
    def _create_advertising_campaigns(self, content: Content, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Create advertising campaigns across platforms."""
        
        results = {
            'campaigns': [],
            'total_budget': 0.0,
            'estimated_reach': 0,
            'errors': []
        }
        
        try:
            total_budget = strategy['total_budget']
            budget_allocation = strategy['budget_allocation']
            platforms = strategy['platforms']
            objectives = strategy['campaign_objectives']
            
            for platform in platforms:
                if platform not in budget_allocation:
                    continue
                
                platform_budget = total_budget * budget_allocation[platform]
                
                # Create campaigns for each objective
                for objective in objectives:
                    try:
                        campaign = self.campaign_manager.create_campaign_from_content(
                            content=content,
                            platform=platform,
                            budget=platform_budget / len(objectives),
                            objective=objective
                        )
                        
                        if campaign:
                            results['campaigns'].append({
                                'campaign_id': campaign.id,
                                'platform': platform,
                                'objective': objective,
                                'budget': platform_budget / len(objectives)
                            })
                            results['total_budget'] += platform_budget / len(objectives)
                            results['estimated_reach'] += self._estimate_campaign_reach(
                                platform, platform_budget / len(objectives)
                            )
                        
                    except Exception as e:
                        error_msg = f"Error creating {objective} campaign on {platform}: {e}"
                        logger.error(error_msg)
                        results['errors'].append(error_msg)
            
        except Exception as e:
            logger.error(f"Error creating advertising campaigns: {e}")
            results['errors'].append(str(e))
        
        return results
    
    def _estimate_campaign_reach(self, platform: str, budget: float) -> int:
        """Estimate campaign reach based on platform and budget."""
        
        # Simplified reach estimation
        if platform == 'google_ads':
            # Assume $1 CPC and 2% CTR
            clicks = budget / 1.0
            impressions = clicks / 0.02
            return int(impressions)
            
        elif platform == 'facebook_ads':
            # Assume $0.50 CPC and 1.5% CTR
            clicks = budget / 0.50
            impressions = clicks / 0.015
            return int(impressions)
        
        return int(budget * 100)  # Default estimate
    
    def _schedule_social_media(self, content: Content, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule social media promotion for content."""
        
        # This is a placeholder for social media scheduling
        # In production, this would integrate with social media management tools
        
        social_schedule = {
            'platforms': ['twitter', 'linkedin', 'instagram'],
            'posts_scheduled': 3,
            'schedule_dates': [
                datetime.now() + timedelta(hours=1),
                datetime.now() + timedelta(days=1),
                datetime.now() + timedelta(days=3)
            ]
        }
        
        logger.info(f"Scheduled {social_schedule['posts_scheduled']} social media posts for content {content.id}")
        
        return social_schedule
    
    def optimize_marketing_performance(self) -> Dict[str, Any]:
        """Run comprehensive marketing optimization across all campaigns."""
        
        try:
            optimization_results = {
                'timestamp': datetime.now(),
                'campaigns_optimized': 0,
                'total_savings': 0.0,
                'performance_improvements': {},
                'recommendations': []
            }
            
            # Optimize active campaigns
            campaign_optimization = self.campaign_manager.optimize_active_campaigns()
            optimization_results['campaigns_optimized'] = campaign_optimization.get('campaigns_optimized', 0)
            
            # Analyze affiliate performance
            if self.affiliate_manager:
                affiliate_optimization = self._optimize_affiliate_performance()
                optimization_results['affiliate_optimizations'] = affiliate_optimization
            
            # Generate strategic recommendations
            recommendations = self._generate_marketing_recommendations()
            optimization_results['recommendations'] = recommendations
            
            # Calculate estimated savings/improvements
            optimization_results['total_savings'] = self._calculate_optimization_impact(
                campaign_optimization
            )
            
            logger.info(f"Marketing optimization completed: {optimization_results}")
            
            return optimization_results
            
        except Exception as e:
            logger.error(f"Error during marketing optimization: {e}")
            return {'error': str(e)}
    
    def _optimize_affiliate_performance(self) -> Dict[str, Any]:
        """Optimize affiliate link performance across content."""
        
        optimization_results = {
            'links_analyzed': 0,
            'underperforming_links': 0,
            'optimization_suggestions': []
        }
        
        try:
            if not self.affiliate_manager:
                return optimization_results
            
            # Get network statistics
            network_stats = self.affiliate_manager.get_network_statistics()
            
            # Analyze performance and generate suggestions
            if network_stats.get('overall_conversion_rate', 0) < 3.0:
                optimization_results['optimization_suggestions'].append(
                    "Overall affiliate conversion rate is low. Consider improving product selection and placement."
                )
            
            if network_stats.get('average_epc', 0) < 1.0:
                optimization_results['optimization_suggestions'].append(
                    "Low earnings per click. Focus on higher-commission products or improve traffic quality."
                )
            
            optimization_results['links_analyzed'] = network_stats.get('total_clicks', 0)
            
        except Exception as e:
            logger.error(f"Error optimizing affiliate performance: {e}")
        
        return optimization_results
    
    def _generate_marketing_recommendations(self) -> List[str]:
        """Generate strategic marketing recommendations based on current performance."""
        
        recommendations = []
        
        try:
            # Get overall system performance
            performance_data = self.database.get_system_performance(days=30)
            
            avg_roi = performance_data.get('avg_roi', 0)
            total_revenue = performance_data.get('total_revenue', 0)
            total_cost = performance_data.get('total_cost', 0)
            
            if avg_roi < self.roi_threshold:
                recommendations.append(
                    f"Average ROI ({avg_roi:.2f}) is below target ({self.roi_threshold}). "
                    "Consider pausing underperforming campaigns and reallocating budget."
                )
            
            if total_revenue > 0 and total_cost > 0:
                if total_cost / total_revenue > 0.7:
                    recommendations.append(
                        "Marketing costs are high relative to revenue. Focus on improving conversion rates and reducing CPC."
                    )
            
            # Platform-specific recommendations
            if self.google_ads:
                recommendations.append(
                    "Consider expanding Google Ads campaigns to include Display and YouTube for broader reach."
                )
            
            if not self.facebook_ads:
                recommendations.append(
                    "Consider adding Facebook Ads to diversify traffic sources and reach different demographics."
                )
            
            # Seasonal recommendations
            current_month = datetime.now().month
            if current_month in [10, 11]:  # Q4
                recommendations.append(
                    "Increase budgets for holiday season. Focus on gift guides and seasonal content."
                )
            elif current_month in [1, 2]:  # New Year
                recommendations.append(
                    "Focus on New Year resolution-related content and products."
                )
            
        except Exception as e:
            logger.error(f"Error generating marketing recommendations: {e}")
        
        return recommendations
    
    def _calculate_optimization_impact(self, campaign_optimization: Dict[str, Any]) -> float:
        """Calculate estimated financial impact of optimizations."""
        
        try:
            campaigns_optimized = campaign_optimization.get('campaigns_optimized', 0)
            bid_adjustments = campaign_optimization.get('bid_adjustments', 0)
            
            # Estimate savings from bid optimizations (5% average improvement)
            estimated_savings = campaigns_optimized * self.default_campaign_budget * 0.05
            
            # Add savings from bid adjustments (2% per adjustment)
            estimated_savings += bid_adjustments * self.default_campaign_budget * 0.02
            
            return round(estimated_savings, 2)
            
        except Exception as e:
            logger.error(f"Error calculating optimization impact: {e}")
            return 0.0
    
    def get_marketing_dashboard(self) -> Dict[str, Any]:
        """Generate marketing performance dashboard data."""
        
        try:
            dashboard_data = {
                'overview': {
                    'total_campaigns': 0,
                    'active_campaigns': 0,
                    'total_spend': 0.0,
                    'total_revenue': 0.0,
                    'overall_roi': 0.0
                },
                'platform_performance': {},
                'top_performing_content': [],
                'optimization_opportunities': [],
                'recent_activity': []
            }
            
            # Get system performance data
            performance_data = self.database.get_system_performance(days=30)
            
            dashboard_data['overview'].update({
                'total_revenue': performance_data.get('total_revenue', 0),
                'total_spend': performance_data.get('total_cost', 0),
                'overall_roi': performance_data.get('avg_roi', 0)
            })
            
            # Platform performance (simulated data)
            if self.google_ads:
                dashboard_data['platform_performance']['google_ads'] = {
                    'spend': performance_data.get('total_cost', 0) * 0.6,
                    'revenue': performance_data.get('total_revenue', 0) * 0.6,
                    'roi': performance_data.get('avg_roi', 0) * 1.1
                }
            
            if self.facebook_ads:
                dashboard_data['platform_performance']['facebook_ads'] = {
                    'spend': performance_data.get('total_cost', 0) * 0.4,
                    'revenue': performance_data.get('total_revenue', 0) * 0.4,
                    'roi': performance_data.get('avg_roi', 0) * 0.9
                }
            
            # Add optimization opportunities
            dashboard_data['optimization_opportunities'] = self._generate_marketing_recommendations()
            
            return dashboard_data
            
        except Exception as e:
            logger.error(f"Error generating marketing dashboard: {e}")
            return {'error': str(e)}