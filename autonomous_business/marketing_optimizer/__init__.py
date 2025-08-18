"""
Marketing Optimizer module for automated advertising and affiliate management.
"""

from .optimizer import MarketingOptimizer
from .platforms import GoogleAdsManager, FacebookAdsManager, AffiliateManager
from .campaigns import CampaignManager
from .bidding import BiddingStrategy, SmartBiddingOptimizer

__all__ = [
    'MarketingOptimizer', 'GoogleAdsManager', 'FacebookAdsManager', 
    'AffiliateManager', 'CampaignManager', 'BiddingStrategy', 'SmartBiddingOptimizer'
]