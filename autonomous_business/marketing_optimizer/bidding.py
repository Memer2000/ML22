"""
Smart bidding strategies and optimization algorithms for ad campaigns.
"""

import logging
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import json

logger = logging.getLogger(__name__)


class BiddingObjective(Enum):
    """Bidding optimization objectives."""
    MAXIMIZE_CLICKS = "maximize_clicks"
    MAXIMIZE_CONVERSIONS = "maximize_conversions"
    TARGET_CPA = "target_cpa"
    TARGET_ROAS = "target_roas"
    MAXIMIZE_CONVERSION_VALUE = "maximize_conversion_value"


class BiddingStrategy:
    """Base class for bidding strategies."""
    
    def __init__(self, objective: BiddingObjective, constraints: Dict[str, Any] = None):
        """
        Initialize bidding strategy.
        
        Args:
            objective: Primary bidding objective
            constraints: Budget and performance constraints
        """
        self.objective = objective
        self.constraints = constraints or {}
        self.historical_data = []
        self.learning_rate = 0.1
        
        logger.info(f"Initialized {objective.value} bidding strategy")
    
    def calculate_bid(self, keyword_data: Dict[str, Any], context: Dict[str, Any]) -> float:
        """
        Calculate optimal bid for a keyword.
        
        Args:
            keyword_data: Historical performance data for keyword
            context: Current market context and campaign state
        
        Returns:
            Recommended bid amount
        """
        base_bid = self._calculate_base_bid(keyword_data)
        adjustments = self._calculate_adjustments(keyword_data, context)
        
        final_bid = base_bid * adjustments
        
        # Apply constraints
        final_bid = self._apply_constraints(final_bid, keyword_data)
        
        return round(final_bid, 2)
    
    def _calculate_base_bid(self, keyword_data: Dict[str, Any]) -> float:
        """Calculate base bid based on historical performance."""
        avg_cpc = keyword_data.get('avg_cpc', 1.0)
        conversion_rate = keyword_data.get('conversion_rate', 0.02)
        avg_order_value = keyword_data.get('avg_order_value', 50.0)
        
        if self.objective == BiddingObjective.MAXIMIZE_CLICKS:
            # Bid slightly below average CPC to maximize volume
            return avg_cpc * 0.9
            
        elif self.objective == BiddingObjective.MAXIMIZE_CONVERSIONS:
            # Bid based on expected conversion value
            expected_value = conversion_rate * avg_order_value
            return min(expected_value * 0.3, avg_cpc * 1.2)
            
        elif self.objective == BiddingObjective.TARGET_CPA:
            target_cpa = self.constraints.get('target_cpa', 25.0)
            return target_cpa * conversion_rate
            
        elif self.objective == BiddingObjective.TARGET_ROAS:
            target_roas = self.constraints.get('target_roas', 4.0)
            return (avg_order_value / target_roas) * conversion_rate
            
        else:
            return avg_cpc
    
    def _calculate_adjustments(self, keyword_data: Dict[str, Any], context: Dict[str, Any]) -> float:
        """Calculate bid adjustments based on various factors."""
        adjustments = 1.0
        
        # Time-based adjustments
        hour = datetime.now().hour
        if 9 <= hour <= 17:  # Business hours
            adjustments *= 1.1
        elif 22 <= hour or hour <= 6:  # Night hours
            adjustments *= 0.8
        
        # Day of week adjustments
        weekday = datetime.now().weekday()
        if weekday < 5:  # Monday-Friday
            adjustments *= 1.05
        else:  # Weekend
            adjustments *= 0.95
        
        # Competition level adjustments
        competition = keyword_data.get('competition', 0.5)
        if competition > 0.8:
            adjustments *= 0.9  # Reduce bid in high competition
        elif competition < 0.3:
            adjustments *= 1.1  # Increase bid in low competition
        
        # Quality score adjustments
        quality_score = keyword_data.get('quality_score', 5.0)
        if quality_score >= 8:
            adjustments *= 1.15  # Reward high quality
        elif quality_score <= 3:
            adjustments *= 0.85  # Penalize low quality
        
        # Campaign performance adjustments
        campaign_performance = context.get('campaign_performance', {})
        roi = campaign_performance.get('roi', 1.0)
        if roi > 2.0:
            adjustments *= 1.2  # Increase bids for profitable campaigns
        elif roi < 1.0:
            adjustments *= 0.8  # Reduce bids for unprofitable campaigns
        
        return adjustments
    
    def _apply_constraints(self, bid: float, keyword_data: Dict[str, Any]) -> float:
        """Apply budget and performance constraints to bid."""
        # Max bid constraint
        max_bid = self.constraints.get('max_bid', 10.0)
        bid = min(bid, max_bid)
        
        # Min bid constraint
        min_bid = self.constraints.get('min_bid', 0.10)
        bid = max(bid, min_bid)
        
        # Budget velocity constraint
        daily_budget = self.constraints.get('daily_budget', 100.0)
        current_spend = self.constraints.get('current_spend', 0.0)
        remaining_budget = daily_budget - current_spend
        
        if remaining_budget < daily_budget * 0.1:  # Less than 10% budget remaining
            bid *= 0.5  # Reduce bids to conserve budget
        
        return bid
    
    def update_performance(self, keyword: str, performance_data: Dict[str, Any]):
        """Update strategy based on performance feedback."""
        self.historical_data.append({
            'keyword': keyword,
            'timestamp': datetime.now(),
            'performance': performance_data
        })
        
        # Keep only recent data (last 30 days)
        cutoff_date = datetime.now() - timedelta(days=30)
        self.historical_data = [
            data for data in self.historical_data 
            if data['timestamp'] > cutoff_date
        ]


class SmartBiddingOptimizer:
    """Advanced bidding optimizer using machine learning techniques."""
    
    def __init__(self, learning_rate: float = 0.1, min_data_points: int = 10):
        """
        Initialize smart bidding optimizer.
        
        Args:
            learning_rate: Rate of adaptation to new data
            min_data_points: Minimum data points required for optimization
        """
        self.learning_rate = learning_rate
        self.min_data_points = min_data_points
        self.keyword_models = {}
        self.global_factors = {}
        
        logger.info("SmartBiddingOptimizer initialized")
    
    def optimize_campaign_bids(
        self, 
        campaign_data: Dict[str, Any], 
        objective: BiddingObjective,
        constraints: Dict[str, Any] = None
    ) -> Dict[str, float]:
        """
        Optimize bids for all keywords in a campaign.
        
        Args:
            campaign_data: Campaign performance data
            objective: Bidding objective
            constraints: Budget and performance constraints
        
        Returns:
            Dictionary mapping keywords to optimized bids
        """
        optimized_bids = {}
        
        try:
            keywords = campaign_data.get('keywords', {})
            campaign_performance = campaign_data.get('performance', {})
            
            # Calculate global performance factors
            self._update_global_factors(campaign_performance)
            
            # Optimize each keyword
            for keyword, keyword_data in keywords.items():
                try:
                    optimized_bid = self._optimize_keyword_bid(
                        keyword, keyword_data, objective, constraints
                    )
                    optimized_bids[keyword] = optimized_bid
                    
                except Exception as e:
                    logger.error(f"Error optimizing bid for keyword '{keyword}': {e}")
                    # Fallback to current bid
                    optimized_bids[keyword] = keyword_data.get('current_bid', 1.0)
            
            logger.info(f"Optimized bids for {len(optimized_bids)} keywords")
            
        except Exception as e:
            logger.error(f"Error optimizing campaign bids: {e}")
        
        return optimized_bids
    
    def _optimize_keyword_bid(
        self, 
        keyword: str, 
        keyword_data: Dict[str, Any],
        objective: BiddingObjective,
        constraints: Dict[str, Any] = None
    ) -> float:
        """Optimize bid for a specific keyword using ML techniques."""
        
        # Get or create model for this keyword
        if keyword not in self.keyword_models:
            self.keyword_models[keyword] = self._initialize_keyword_model(keyword_data)
        
        model = self.keyword_models[keyword]
        
        # Extract features
        features = self._extract_features(keyword_data)
        
        # Predict optimal bid using simple linear model
        predicted_performance = self._predict_performance(features, model)
        
        # Calculate optimal bid based on objective
        optimal_bid = self._calculate_optimal_bid(
            predicted_performance, objective, constraints
        )
        
        # Update model with recent performance
        self._update_keyword_model(keyword, keyword_data, model)
        
        return optimal_bid
    
    def _initialize_keyword_model(self, keyword_data: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize a simple model for keyword performance prediction."""
        return {
            'weights': {
                'bid': 1.0,
                'quality_score': 0.5,
                'competition': -0.3,
                'historical_ctr': 2.0,
                'historical_cr': 5.0
            },
            'bias': 0.0,
            'update_count': 0,
            'performance_history': []
        }
    
    def _extract_features(self, keyword_data: Dict[str, Any]) -> Dict[str, float]:
        """Extract numerical features from keyword data."""
        return {
            'bid': keyword_data.get('current_bid', 1.0),
            'quality_score': keyword_data.get('quality_score', 5.0),
            'competition': keyword_data.get('competition', 0.5),
            'historical_ctr': keyword_data.get('avg_ctr', 0.02),
            'historical_cr': keyword_data.get('conversion_rate', 0.05),
            'search_volume': np.log10(keyword_data.get('search_volume', 1000)),
            'hour_of_day': datetime.now().hour / 24.0,
            'day_of_week': datetime.now().weekday() / 7.0
        }
    
    def _predict_performance(self, features: Dict[str, float], model: Dict[str, Any]) -> Dict[str, float]:
        """Predict performance metrics using the keyword model."""
        weights = model['weights']
        bias = model['bias']
        
        # Simple linear prediction
        prediction_score = bias
        for feature, value in features.items():
            if feature in weights:
                prediction_score += weights[feature] * value
        
        # Convert prediction to performance metrics
        predicted_ctr = max(0.001, min(0.1, prediction_score * 0.02))
        predicted_cr = max(0.001, min(0.2, prediction_score * 0.05))
        predicted_cpc = features['bid'] * (1 + 0.1 * features['competition'])
        
        return {
            'ctr': predicted_ctr,
            'conversion_rate': predicted_cr,
            'cpc': predicted_cpc,
            'quality_score': features['quality_score']
        }
    
    def _calculate_optimal_bid(
        self, 
        predicted_performance: Dict[str, float],
        objective: BiddingObjective,
        constraints: Dict[str, Any] = None
    ) -> float:
        """Calculate optimal bid based on predicted performance and objective."""
        
        constraints = constraints or {}
        
        ctr = predicted_performance['ctr']
        cr = predicted_performance['conversion_rate']
        quality_score = predicted_performance['quality_score']
        
        if objective == BiddingObjective.MAXIMIZE_CLICKS:
            # Bid to maximize clicks within budget
            base_bid = 1.0 / (1 + np.exp(-quality_score + 5))  # Sigmoid function
            
        elif objective == BiddingObjective.MAXIMIZE_CONVERSIONS:
            # Bid based on expected conversion value
            avg_order_value = constraints.get('avg_order_value', 50.0)
            expected_value = ctr * cr * avg_order_value
            base_bid = expected_value * 0.4  # Bid 40% of expected value
            
        elif objective == BiddingObjective.TARGET_CPA:
            target_cpa = constraints.get('target_cpa', 25.0)
            expected_conversions_per_click = ctr * cr
            base_bid = target_cpa * expected_conversions_per_click
            
        elif objective == BiddingObjective.TARGET_ROAS:
            target_roas = constraints.get('target_roas', 4.0)
            avg_order_value = constraints.get('avg_order_value', 50.0)
            expected_value_per_click = ctr * cr * avg_order_value
            base_bid = expected_value_per_click / target_roas
            
        else:
            base_bid = 1.0
        
        # Apply constraints
        max_bid = constraints.get('max_bid', 10.0)
        min_bid = constraints.get('min_bid', 0.10)
        
        optimal_bid = max(min_bid, min(max_bid, base_bid))
        
        return round(optimal_bid, 2)
    
    def _update_keyword_model(self, keyword: str, keyword_data: Dict[str, Any], model: Dict[str, Any]):
        """Update keyword model with new performance data."""
        
        # Extract actual performance
        actual_ctr = keyword_data.get('actual_ctr', 0)
        actual_cr = keyword_data.get('actual_conversion_rate', 0)
        
        if actual_ctr > 0 and actual_cr > 0:
            # Calculate prediction error
            features = self._extract_features(keyword_data)
            predicted = self._predict_performance(features, model)
            
            ctr_error = actual_ctr - predicted['ctr']
            cr_error = actual_cr - predicted['conversion_rate']
            
            # Update weights using gradient descent
            for feature, value in features.items():
                if feature in model['weights']:
                    gradient = (ctr_error + cr_error) * value
                    model['weights'][feature] += self.learning_rate * gradient
            
            # Update bias
            model['bias'] += self.learning_rate * (ctr_error + cr_error)
            
            # Store performance history
            model['performance_history'].append({
                'timestamp': datetime.now(),
                'actual_ctr': actual_ctr,
                'actual_cr': actual_cr,
                'predicted_ctr': predicted['ctr'],
                'predicted_cr': predicted['conversion_rate']
            })
            
            # Keep only recent history
            if len(model['performance_history']) > 100:
                model['performance_history'] = model['performance_history'][-50:]
            
            model['update_count'] += 1
    
    def _update_global_factors(self, campaign_performance: Dict[str, Any]):
        """Update global factors that affect all keywords."""
        self.global_factors.update({
            'campaign_roi': campaign_performance.get('roi', 1.0),
            'campaign_ctr': campaign_performance.get('avg_ctr', 0.02),
            'campaign_cr': campaign_performance.get('avg_conversion_rate', 0.05),
            'budget_utilization': campaign_performance.get('budget_utilization', 0.8),
            'timestamp': datetime.now()
        })
    
    def get_optimization_insights(self, keyword: str) -> Dict[str, Any]:
        """Get insights about keyword optimization performance."""
        
        if keyword not in self.keyword_models:
            return {'error': 'No model data available for keyword'}
        
        model = self.keyword_models[keyword]
        history = model['performance_history']
        
        if len(history) < 5:
            return {'insight': 'Insufficient data for insights'}
        
        # Calculate recent performance trends
        recent_history = history[-10:]
        avg_actual_ctr = np.mean([h['actual_ctr'] for h in recent_history])
        avg_predicted_ctr = np.mean([h['predicted_ctr'] for h in recent_history])
        
        prediction_accuracy = 1 - abs(avg_actual_ctr - avg_predicted_ctr) / avg_actual_ctr
        
        return {
            'keyword': keyword,
            'model_updates': model['update_count'],
            'prediction_accuracy': round(prediction_accuracy, 3),
            'recent_performance': {
                'avg_actual_ctr': round(avg_actual_ctr, 4),
                'avg_predicted_ctr': round(avg_predicted_ctr, 4)
            },
            'optimization_confidence': 'high' if prediction_accuracy > 0.8 else 'medium' if prediction_accuracy > 0.6 else 'low'
        }