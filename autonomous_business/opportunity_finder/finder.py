"""
Main opportunity finder that orchestrates data collection and scoring.
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from .sources import TrendsSource, EcommerceSource, SocialMediaSource
from .scorer import OpportunityScorer
from ..shared.models import Opportunity
from ..shared.database import Database

logger = logging.getLogger(__name__)


class OpportunityFinder:
    """Main class for discovering and scoring content opportunities."""
    
    def __init__(
        self, 
        database: Database,
        google_trends_api_key: Optional[str] = None,
        scoring_weights: Optional[Dict[str, float]] = None,
        max_workers: int = 5
    ):
        """
        Initialize the opportunity finder.
        
        Args:
            database: Database instance for storing opportunities
            google_trends_api_key: Google Trends API key
            scoring_weights: Custom scoring weights
            max_workers: Maximum number of concurrent workers
        """
        self.database = database
        self.max_workers = max_workers
        
        # Initialize data sources
        self.trends_source = TrendsSource(google_trends_api_key)
        self.ecommerce_source = EcommerceSource()
        self.social_source = SocialMediaSource()
        
        # Initialize scorer
        self.scorer = OpportunityScorer(scoring_weights)
        
        logger.info("OpportunityFinder initialized with all data sources")
    
    def discover_opportunities(
        self, 
        limit: int = 50,
        min_confidence: float = 0.5,
        save_to_db: bool = True
    ) -> List[Opportunity]:
        """
        Discover and score new opportunities from all data sources.
        
        Args:
            limit: Maximum number of opportunities to discover
            min_confidence: Minimum confidence score to include
            save_to_db: Whether to save opportunities to database
        
        Returns:
            List of scored opportunities
        """
        logger.info(f"Starting opportunity discovery (limit={limit})")
        
        try:
            # Collect keywords from all sources
            all_keywords = self._collect_keywords(limit)
            
            # Score opportunities in parallel
            opportunities = self._score_keywords_parallel(all_keywords)
            
            # Filter and rank opportunities
            filtered_opportunities = self.scorer.filter_opportunities(
                opportunities, 
                min_confidence=min_confidence
            )
            ranked_opportunities = self.scorer.rank_opportunities(filtered_opportunities)
            
            # Save to database if requested
            if save_to_db:
                self._save_opportunities(ranked_opportunities)
            
            logger.info(
                f"Discovered {len(ranked_opportunities)} high-quality opportunities "
                f"from {len(all_keywords)} keywords"
            )
            
            return ranked_opportunities[:limit]
            
        except Exception as e:
            logger.error(f"Error during opportunity discovery: {e}")
            return []
    
    def _collect_keywords(self, limit: int) -> Dict[str, Dict[str, Any]]:
        """
        Collect keywords from all data sources.
        
        Args:
            limit: Total number of keywords to collect
        
        Returns:
            Dictionary mapping keywords to source data
        """
        all_keywords = {}
        keywords_per_source = limit // 3  # Distribute across sources
        
        try:
            # Collect from Google Trends
            logger.info("Collecting keywords from Google Trends...")
            trends_keywords = self.trends_source.get_trending_keywords(keywords_per_source)
            for kw_data in trends_keywords:
                keyword = kw_data['keyword']
                all_keywords[keyword] = {
                    'trends': kw_data,
                    'ecommerce': {},
                    'social': {}
                }
            
            # Collect from E-commerce sources
            logger.info("Collecting keywords from e-commerce sources...")
            ecommerce_keywords = self.ecommerce_source.get_trending_keywords(keywords_per_source)
            for kw_data in ecommerce_keywords:
                keyword = kw_data['keyword']
                if keyword in all_keywords:
                    all_keywords[keyword]['ecommerce'] = kw_data
                else:
                    all_keywords[keyword] = {
                        'trends': {},
                        'ecommerce': kw_data,
                        'social': {}
                    }
            
            # Collect from Social Media sources
            logger.info("Collecting keywords from social media sources...")
            social_keywords = self.social_source.get_trending_keywords(keywords_per_source)
            for kw_data in social_keywords:
                keyword = kw_data['keyword']
                if keyword in all_keywords:
                    all_keywords[keyword]['social'] = kw_data
                else:
                    all_keywords[keyword] = {
                        'trends': {},
                        'ecommerce': {},
                        'social': kw_data
                    }
            
            logger.info(f"Collected {len(all_keywords)} unique keywords from all sources")
            
        except Exception as e:
            logger.error(f"Error collecting keywords: {e}")
        
        return all_keywords
    
    def _score_keywords_parallel(self, keywords_data: Dict[str, Dict[str, Any]]) -> List[Opportunity]:
        """
        Score keywords in parallel for faster processing.
        
        Args:
            keywords_data: Dictionary of keyword data from sources
        
        Returns:
            List of scored opportunities
        """
        opportunities = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit scoring tasks
            future_to_keyword = {}
            for keyword, data in keywords_data.items():
                future = executor.submit(
                    self._score_single_keyword, 
                    keyword, 
                    data
                )
                future_to_keyword[future] = keyword
            
            # Collect results
            for future in as_completed(future_to_keyword):
                keyword = future_to_keyword[future]
                try:
                    opportunity = future.result()
                    if opportunity and opportunity.confidence_score > 0:
                        opportunities.append(opportunity)
                except Exception as e:
                    logger.error(f"Error scoring keyword '{keyword}': {e}")
        
        logger.info(f"Successfully scored {len(opportunities)} opportunities")
        return opportunities
    
    def _score_single_keyword(self, keyword: str, data: Dict[str, Any]) -> Optional[Opportunity]:
        """
        Score a single keyword using all available data.
        
        Args:
            keyword: The keyword to score
            data: Combined data from all sources
        
        Returns:
            Scored opportunity or None if scoring fails
        """
        try:
            # Get detailed metrics from sources if not already available
            trends_data = data.get('trends', {})
            if not trends_data:
                trends_data = self.trends_source.get_keyword_metrics(keyword)
            
            ecommerce_data = data.get('ecommerce', {})
            if not ecommerce_data:
                ecommerce_data = self.ecommerce_source.get_keyword_metrics(keyword)
            
            social_data = data.get('social', {})
            if not social_data:
                social_data = self.social_source.get_keyword_metrics(keyword)
            
            # Score the opportunity
            opportunity = self.scorer.score_opportunity(
                keyword, trends_data, ecommerce_data, social_data
            )
            
            return opportunity
            
        except Exception as e:
            logger.error(f"Error scoring keyword '{keyword}': {e}")
            return None
    
    def _save_opportunities(self, opportunities: List[Opportunity]) -> None:
        """
        Save opportunities to the database.
        
        Args:
            opportunities: List of opportunities to save
        """
        try:
            for opportunity in opportunities:
                self.database.save_opportunity(opportunity)
            
            logger.info(f"Saved {len(opportunities)} opportunities to database")
            
        except Exception as e:
            logger.error(f"Error saving opportunities to database: {e}")
    
    def refresh_opportunity_scores(
        self, 
        opportunity_ids: Optional[List[str]] = None
    ) -> List[Opportunity]:
        """
        Refresh scores for existing opportunities.
        
        Args:
            opportunity_ids: List of specific opportunity IDs to refresh, 
                           or None to refresh all
        
        Returns:
            List of updated opportunities
        """
        try:
            # Get opportunities to refresh
            if opportunity_ids:
                # In a real implementation, we'd filter by IDs
                opportunities = self.database.get_opportunities()
                opportunities = [opp for opp in opportunities if opp.id in opportunity_ids]
            else:
                opportunities = self.database.get_opportunities()
            
            updated_opportunities = []
            
            # Refresh scores for each opportunity
            for opportunity in opportunities:
                try:
                    # Get fresh data for the keyword
                    trends_data = self.trends_source.get_keyword_metrics(opportunity.keyword)
                    ecommerce_data = self.ecommerce_source.get_keyword_metrics(opportunity.keyword)
                    social_data = self.social_source.get_keyword_metrics(opportunity.keyword)
                    
                    # Re-score the opportunity
                    updated_opportunity = self.scorer.score_opportunity(
                        opportunity.keyword, trends_data, ecommerce_data, social_data
                    )
                    
                    # Preserve original ID and discovery time
                    updated_opportunity.id = opportunity.id
                    updated_opportunity.discovered_at = opportunity.discovered_at
                    
                    # Save updated opportunity
                    self.database.save_opportunity(updated_opportunity)
                    updated_opportunities.append(updated_opportunity)
                    
                except Exception as e:
                    logger.error(f"Error refreshing opportunity '{opportunity.keyword}': {e}")
            
            logger.info(f"Refreshed scores for {len(updated_opportunities)} opportunities")
            return updated_opportunities
            
        except Exception as e:
            logger.error(f"Error refreshing opportunity scores: {e}")
            return []
    
    def get_top_opportunities(self, limit: int = 10) -> List[Opportunity]:
        """
        Get the top-ranked opportunities from the database.
        
        Args:
            limit: Maximum number of opportunities to return
        
        Returns:
            List of top opportunities
        """
        try:
            opportunities = self.database.get_opportunities()
            ranked_opportunities = self.scorer.rank_opportunities(opportunities)
            return ranked_opportunities[:limit]
            
        except Exception as e:
            logger.error(f"Error getting top opportunities: {e}")
            return []