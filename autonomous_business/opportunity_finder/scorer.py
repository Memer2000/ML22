"""
Opportunity scoring system for ranking potential content opportunities.
"""

import math
import logging
from typing import Dict, Any, List
from datetime import datetime

from ..shared.models import Opportunity

logger = logging.getLogger(__name__)


class OpportunityScorer:
    """Scores opportunities based on multiple factors for commercial viability."""
    
    def __init__(self, weights: Dict[str, float] = None):
        """
        Initialize scorer with configurable weights.
        
        Args:
            weights: Dictionary of scoring weights for different factors
        """
        self.weights = weights or {
            'search_volume': 0.25,
            'competition': 0.20,
            'commercial_intent': 0.30,
            'trend_momentum': 0.15,
            'content_gap': 0.10
        }
        
        # Normalize weights to sum to 1.0
        total_weight = sum(self.weights.values())
        self.weights = {k: v / total_weight for k, v in self.weights.items()}
    
    def score_opportunity(
        self, 
        keyword: str, 
        trends_data: Dict[str, Any], 
        ecommerce_data: Dict[str, Any], 
        social_data: Dict[str, Any] = None
    ) -> Opportunity:
        """
        Score a keyword opportunity based on multiple data sources.
        
        Args:
            keyword: The keyword to score
            trends_data: Google Trends data
            ecommerce_data: E-commerce platform data
            social_data: Social media data (optional)
        
        Returns:
            Opportunity object with calculated scores
        """
        try:
            # Extract metrics from data sources
            search_volume = trends_data.get('search_volume', 0)
            competition = ecommerce_data.get('competition', 0.5)
            avg_price = ecommerce_data.get('avg_price', 0)
            commission_rate = ecommerce_data.get('commission_rate', 5) / 100
            
            # Calculate individual scores
            search_score = self._score_search_volume(search_volume)
            competition_score = self._score_competition(competition)
            commercial_score = self._score_commercial_intent(avg_price, commission_rate)
            trend_score = self._score_trend_momentum(trends_data)
            content_gap_score = self._score_content_gap(keyword, competition)
            
            # Calculate weighted overall score
            confidence_score = (
                self.weights['search_volume'] * search_score +
                self.weights['competition'] * competition_score +
                self.weights['commercial_intent'] * commercial_score +
                self.weights['trend_momentum'] * trend_score +
                self.weights['content_gap'] * content_gap_score
            )
            
            # Estimate potential revenue
            estimated_revenue = self._estimate_revenue(
                search_volume, avg_price, commission_rate, confidence_score
            )
            
            # Create opportunity object
            opportunity = Opportunity(
                keyword=keyword,
                search_volume=search_volume,
                competition_score=competition,
                commercial_intent=commercial_score,
                estimated_revenue=estimated_revenue,
                confidence_score=confidence_score,
                metadata={
                    'scores': {
                        'search_volume': search_score,
                        'competition': competition_score,
                        'commercial_intent': commercial_score,
                        'trend_momentum': trend_score,
                        'content_gap': content_gap_score
                    },
                    'data_sources': {
                        'trends': trends_data,
                        'ecommerce': ecommerce_data,
                        'social': social_data or {}
                    },
                    'scoring_weights': self.weights
                }
            )
            
            logger.info(
                f"Scored opportunity '{keyword}': "
                f"confidence={confidence_score:.3f}, "
                f"revenue_est=${estimated_revenue:.2f}"
            )
            
            return opportunity
            
        except Exception as e:
            logger.error(f"Error scoring opportunity for keyword '{keyword}': {e}")
            return Opportunity(keyword=keyword, confidence_score=0.0)
    
    def _score_search_volume(self, volume: int) -> float:
        """
        Score based on search volume using logarithmic scale.
        
        Args:
            volume: Monthly search volume
        
        Returns:
            Score between 0.0 and 1.0
        """
        if volume <= 0:
            return 0.0
        
        # Use log scale to normalize large variations in search volume
        # Target range: 1K to 1M searches
        log_volume = math.log10(max(volume, 1))
        log_min = math.log10(1000)  # 1K searches
        log_max = math.log10(1000000)  # 1M searches
        
        score = (log_volume - log_min) / (log_max - log_min)
        return max(0.0, min(1.0, score))
    
    def _score_competition(self, competition: float) -> float:
        """
        Score based on competition level (lower competition = higher score).
        
        Args:
            competition: Competition level between 0.0 and 1.0
        
        Returns:
            Score between 0.0 and 1.0
        """
        # Invert competition score (lower competition is better)
        return max(0.0, min(1.0, 1.0 - competition))
    
    def _score_commercial_intent(self, avg_price: float, commission_rate: float) -> float:
        """
        Score based on commercial potential.
        
        Args:
            avg_price: Average product price
            commission_rate: Commission rate (0.0 to 1.0)
        
        Returns:
            Score between 0.0 and 1.0
        """
        if avg_price <= 0 or commission_rate <= 0:
            return 0.0
        
        # Calculate potential commission per sale
        commission_per_sale = avg_price * commission_rate
        
        # Score based on commission potential
        # Target range: $1 to $50 commission per sale
        score = math.log10(max(commission_per_sale, 1)) / math.log10(50)
        return max(0.0, min(1.0, score))
    
    def _score_trend_momentum(self, trends_data: Dict[str, Any]) -> float:
        """
        Score based on trend momentum and direction.
        
        Args:
            trends_data: Trends data dictionary
        
        Returns:
            Score between 0.0 and 1.0
        """
        growth = trends_data.get('growth', 0)
        trend_direction = trends_data.get('trend_direction', 'stable')
        
        # Base score from growth rate
        if growth > 0:
            # Positive growth, use log scale
            growth_score = math.log10(growth + 1) / math.log10(101)  # Max 100% growth
        else:
            growth_score = 0.0
        
        # Adjust based on trend direction
        direction_multiplier = {
            'up': 1.0,
            'stable': 0.7,
            'down': 0.3
        }.get(trend_direction, 0.5)
        
        return max(0.0, min(1.0, growth_score * direction_multiplier))
    
    def _score_content_gap(self, keyword: str, competition: float) -> float:
        """
        Score based on estimated content gap (opportunity for new content).
        
        Args:
            keyword: The target keyword
            competition: Competition level
        
        Returns:
            Score between 0.0 and 1.0
        """
        # Simple heuristic: longer, more specific keywords often have content gaps
        keyword_specificity = len(keyword.split())
        specificity_score = min(1.0, keyword_specificity / 5.0)  # Max 5 words
        
        # Lower competition suggests content gaps
        competition_gap = 1.0 - competition
        
        # Combine factors
        content_gap_score = (specificity_score * 0.4) + (competition_gap * 0.6)
        return max(0.0, min(1.0, content_gap_score))
    
    def _estimate_revenue(
        self, 
        search_volume: int, 
        avg_price: float, 
        commission_rate: float, 
        confidence_score: float
    ) -> float:
        """
        Estimate monthly revenue potential.
        
        Args:
            search_volume: Monthly search volume
            avg_price: Average product price
            commission_rate: Commission rate
            confidence_score: Overall confidence score
        
        Returns:
            Estimated monthly revenue in dollars
        """
        if search_volume <= 0 or avg_price <= 0 or commission_rate <= 0:
            return 0.0
        
        # Conservative conversion estimates
        traffic_capture_rate = 0.001  # 0.1% of search volume
        conversion_rate = 0.02  # 2% of traffic converts
        
        # Calculate potential metrics
        monthly_traffic = search_volume * traffic_capture_rate * confidence_score
        monthly_conversions = monthly_traffic * conversion_rate
        commission_per_sale = avg_price * commission_rate
        
        estimated_revenue = monthly_conversions * commission_per_sale
        
        return round(estimated_revenue, 2)
    
    def rank_opportunities(self, opportunities: List[Opportunity]) -> List[Opportunity]:
        """
        Rank a list of opportunities by confidence score.
        
        Args:
            opportunities: List of opportunity objects
        
        Returns:
            Sorted list of opportunities (highest score first)
        """
        return sorted(
            opportunities, 
            key=lambda x: x.confidence_score, 
            reverse=True
        )
    
    def filter_opportunities(
        self, 
        opportunities: List[Opportunity], 
        min_confidence: float = 0.5,
        min_revenue: float = 10.0,
        max_competition: float = 0.8
    ) -> List[Opportunity]:
        """
        Filter opportunities based on minimum criteria.
        
        Args:
            opportunities: List of opportunity objects
            min_confidence: Minimum confidence score
            min_revenue: Minimum estimated revenue
            max_competition: Maximum competition level
        
        Returns:
            Filtered list of opportunities
        """
        filtered = []
        
        for opp in opportunities:
            if (opp.confidence_score >= min_confidence and 
                opp.estimated_revenue >= min_revenue and 
                opp.competition_score <= max_competition):
                filtered.append(opp)
        
        logger.info(
            f"Filtered {len(filtered)} opportunities from {len(opportunities)} total "
            f"(min_confidence={min_confidence}, min_revenue=${min_revenue}, "
            f"max_competition={max_competition})"
        )
        
        return filtered