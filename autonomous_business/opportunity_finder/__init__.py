"""
Opportunity Finder module for discovering and scoring potential content opportunities.
"""

from .finder import OpportunityFinder
from .scorer import OpportunityScorer
from .sources import TrendsSource, EcommerceSource

__all__ = ['OpportunityFinder', 'OpportunityScorer', 'TrendsSource', 'EcommerceSource']