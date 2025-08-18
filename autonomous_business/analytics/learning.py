"""
Reinforcement learning and performance analysis for continuous system improvement.
"""

import logging
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import json

logger = logging.getLogger(__name__)


@dataclass
class LearningState:
    """Represents the current state of the learning system."""
    timestamp: datetime
    system_performance: Dict[str, float]
    market_conditions: Dict[str, float]
    resource_allocation: Dict[str, float]
    recent_actions: List[str]


@dataclass
class Action:
    """Represents an action taken by the learning system."""
    type: str
    parameters: Dict[str, Any]
    timestamp: datetime
    expected_impact: float
    cost: float = 0.0


@dataclass
class LearningExperience:
    """Represents a learning experience (state, action, reward, next_state)."""
    state: LearningState
    action: Action
    reward: float
    next_state: Optional[LearningState] = None
    outcome_measured: bool = False


class ReinforcementLearner:
    """Reinforcement learning system for optimizing business strategies."""
    
    def __init__(
        self, 
        learning_rate: float = 0.1,
        exploration_rate: float = 0.2,
        discount_factor: float = 0.95
    ):
        """
        Initialize reinforcement learner.
        
        Args:
            learning_rate: Rate of learning from new experiences
            exploration_rate: Rate of exploring new actions vs exploiting known good ones
            discount_factor: Factor for discounting future rewards
        """
        self.learning_rate = learning_rate
        self.exploration_rate = exploration_rate
        self.discount_factor = discount_factor
        
        # Q-learning table (simplified as dictionary)
        self.q_table = {}
        
        # Experience replay buffer
        self.experiences = []
        self.max_experiences = 1000
        
        # Action definitions
        self.action_space = self._define_action_space()
        
        # Performance tracking
        self.performance_history = []
        self.learning_metrics = {
            'total_experiences': 0,
            'successful_actions': 0,
            'failed_actions': 0,
            'average_reward': 0.0,
            'exploration_actions': 0,
            'exploitation_actions': 0
        }
        
        logger.info("ReinforcementLearner initialized with Q-learning")
    
    def _define_action_space(self) -> Dict[str, Dict[str, Any]]:
        """Define the space of possible actions the system can take."""
        
        return {
            'adjust_budget_allocation': {
                'type': 'continuous',
                'parameters': ['platform', 'multiplier'],
                'bounds': {'multiplier': (0.5, 2.0)},
                'cost': 0.0
            },
            'change_bidding_strategy': {
                'type': 'discrete',
                'parameters': ['campaign_id', 'strategy'],
                'options': ['maximize_clicks', 'maximize_conversions', 'target_cpa', 'target_roas'],
                'cost': 5.0
            },
            'pause_underperforming_content': {
                'type': 'discrete',
                'parameters': ['content_id', 'threshold'],
                'bounds': {'threshold': (0.5, 1.5)},
                'cost': 10.0
            },
            'expand_successful_keywords': {
                'type': 'discrete',
                'parameters': ['keyword_group', 'expansion_factor'],
                'bounds': {'expansion_factor': (1.1, 3.0)},
                'cost': 20.0
            },
            'create_new_content': {
                'type': 'discrete',
                'parameters': ['opportunity_id', 'content_type'],
                'options': ['blog_post', 'product_review', 'social_media'],
                'cost': 50.0
            },
            'optimize_affiliate_placement': {
                'type': 'discrete',
                'parameters': ['content_id', 'placement_strategy'],
                'options': ['increase_density', 'improve_context', 'test_alternatives'],
                'cost': 15.0
            },
            'adjust_target_audience': {
                'type': 'continuous',
                'parameters': ['campaign_id', 'audience_expansion'],
                'bounds': {'audience_expansion': (0.8, 1.5)},
                'cost': 8.0
            },
            'reinvest_profits': {
                'type': 'continuous',
                'parameters': ['reinvestment_rate', 'allocation'],
                'bounds': {'reinvestment_rate': (0.1, 0.8)},
                'cost': 0.0
            }
        }
    
    def get_current_state(self, system_metrics: Dict[str, Any]) -> LearningState:
        """
        Convert system metrics into a learning state.
        
        Args:
            system_metrics: Current system performance metrics
        
        Returns:
            LearningState object representing current state
        """
        try:
            # Extract key performance indicators
            performance = {
                'roi': system_metrics.get('avg_roi', 0),
                'conversion_rate': system_metrics.get('avg_conversion_rate', 0),
                'revenue_growth': system_metrics.get('revenue_growth_rate', 0),
                'cost_efficiency': system_metrics.get('cost_efficiency', 0),
                'content_performance': system_metrics.get('content_score', 0)
            }
            
            # Estimate market conditions (in production, this would come from external data)
            market_conditions = {
                'seasonality': self._get_seasonality_factor(),
                'competition_level': system_metrics.get('competition_index', 0.5),
                'market_demand': system_metrics.get('search_volume_trend', 1.0),
                'economic_indicators': 1.0  # Simplified
            }
            
            # Current resource allocation
            resource_allocation = {
                'content_creation': 0.3,
                'advertising': 0.5,
                'optimization': 0.2
            }
            
            # Recent actions (simplified)
            recent_actions = system_metrics.get('recent_actions', [])
            
            state = LearningState(
                timestamp=datetime.now(),
                system_performance=performance,
                market_conditions=market_conditions,
                resource_allocation=resource_allocation,
                recent_actions=recent_actions
            )
            
            return state
            
        except Exception as e:
            logger.error(f"Error creating learning state: {e}")
            return LearningState(
                timestamp=datetime.now(),
                system_performance={},
                market_conditions={},
                resource_allocation={},
                recent_actions=[]
            )
    
    def _get_seasonality_factor(self) -> float:
        """Get current seasonality factor based on time of year."""
        
        month = datetime.now().month
        
        # Holiday season boost
        if month in [11, 12]:
            return 1.3
        # New Year resolution season
        elif month in [1, 2]:
            return 1.1
        # Back-to-school season
        elif month in [8, 9]:
            return 1.2
        # Summer slowdown
        elif month in [6, 7]:
            return 0.9
        else:
            return 1.0
    
    def select_action(self, state: LearningState) -> Action:
        """
        Select the best action given the current state.
        
        Args:
            state: Current learning state
        
        Returns:
            Action to take
        """
        try:
            state_key = self._state_to_key(state)
            
            # Epsilon-greedy action selection
            if np.random.random() < self.exploration_rate:
                # Exploration: random action
                action = self._select_random_action(state)
                self.learning_metrics['exploration_actions'] += 1
                logger.debug("Selected exploration action")
            else:
                # Exploitation: best known action
                action = self._select_best_action(state, state_key)
                self.learning_metrics['exploitation_actions'] += 1
                logger.debug("Selected exploitation action")
            
            return action
            
        except Exception as e:
            logger.error(f"Error selecting action: {e}")
            return self._select_random_action(state)
    
    def _state_to_key(self, state: LearningState) -> str:
        """Convert state to a string key for Q-table lookup."""
        
        # Discretize continuous values for Q-table
        roi_bucket = int(state.system_performance.get('roi', 0) * 2)  # 0.5 buckets
        cr_bucket = int(state.system_performance.get('conversion_rate', 0))  # 1% buckets
        season_bucket = int(state.market_conditions.get('seasonality', 1.0) * 10)
        
        return f"{roi_bucket}_{cr_bucket}_{season_bucket}"
    
    def _select_random_action(self, state: LearningState) -> Action:
        """Select a random action from the action space."""
        
        action_type = np.random.choice(list(self.action_space.keys()))
        action_def = self.action_space[action_type]
        
        # Generate random parameters
        parameters = {}
        
        if action_def['type'] == 'continuous':
            for param in action_def['parameters']:
                if param in action_def.get('bounds', {}):
                    bounds = action_def['bounds'][param]
                    parameters[param] = np.random.uniform(bounds[0], bounds[1])
                else:
                    parameters[param] = np.random.uniform(0.5, 2.0)
        
        elif action_def['type'] == 'discrete':
            for param in action_def['parameters']:
                if param in action_def.get('options', {}):
                    parameters[param] = np.random.choice(action_def['options'])
                elif param in action_def.get('bounds', {}):
                    bounds = action_def['bounds'][param]
                    parameters[param] = np.random.uniform(bounds[0], bounds[1])
                else:
                    parameters[param] = f"auto_{np.random.randint(1000)}"
        
        return Action(
            type=action_type,
            parameters=parameters,
            timestamp=datetime.now(),
            expected_impact=np.random.uniform(-0.1, 0.3),
            cost=action_def.get('cost', 0.0)
        )
    
    def _select_best_action(self, state: LearningState, state_key: str) -> Action:
        """Select the best action based on Q-values."""
        
        if state_key not in self.q_table:
            # No experience with this state, select random action
            return self._select_random_action(state)
        
        state_q_values = self.q_table[state_key]
        
        # Find action with highest Q-value
        best_action_key = max(state_q_values.keys(), key=lambda k: state_q_values[k])
        
        # Reconstruct action from key
        action_type, param_str = best_action_key.split(':', 1)
        parameters = json.loads(param_str)
        
        return Action(
            type=action_type,
            parameters=parameters,
            timestamp=datetime.now(),
            expected_impact=state_q_values[best_action_key],
            cost=self.action_space.get(action_type, {}).get('cost', 0.0)
        )
    
    def update_learning(
        self, 
        experience: LearningExperience,
        actual_reward: float
    ):
        """
        Update the learning system with experience.
        
        Args:
            experience: The learning experience
            actual_reward: The actual reward received
        """
        try:
            # Update experience with actual reward
            experience.reward = actual_reward
            experience.outcome_measured = True
            
            # Add to experience replay buffer
            self.experiences.append(experience)
            if len(self.experiences) > self.max_experiences:
                self.experiences.pop(0)
            
            # Update Q-table
            self._update_q_values(experience)
            
            # Update learning metrics
            self.learning_metrics['total_experiences'] += 1
            if actual_reward > 0:
                self.learning_metrics['successful_actions'] += 1
            else:
                self.learning_metrics['failed_actions'] += 1
            
            # Update average reward
            total_experiences = self.learning_metrics['total_experiences']
            old_avg = self.learning_metrics['average_reward']
            self.learning_metrics['average_reward'] = (
                (old_avg * (total_experiences - 1) + actual_reward) / total_experiences
            )
            
            logger.info(
                f"Updated learning with reward {actual_reward:.3f}, "
                f"total experiences: {total_experiences}"
            )
            
        except Exception as e:
            logger.error(f"Error updating learning: {e}")
    
    def _update_q_values(self, experience: LearningExperience):
        """Update Q-values using the Q-learning update rule."""
        
        try:
            state_key = self._state_to_key(experience.state)
            action_key = self._action_to_key(experience.action)
            
            # Initialize Q-table entries if they don't exist
            if state_key not in self.q_table:
                self.q_table[state_key] = {}
            
            if action_key not in self.q_table[state_key]:
                self.q_table[state_key][action_key] = 0.0
            
            current_q = self.q_table[state_key][action_key]
            
            # Calculate next state value (if next state exists)
            next_state_value = 0.0
            if experience.next_state:
                next_state_key = self._state_to_key(experience.next_state)
                if next_state_key in self.q_table:
                    next_state_value = max(self.q_table[next_state_key].values())
            
            # Q-learning update rule
            td_target = experience.reward + self.discount_factor * next_state_value
            td_error = td_target - current_q
            new_q = current_q + self.learning_rate * td_error
            
            self.q_table[state_key][action_key] = new_q
            
            logger.debug(
                f"Updated Q-value: {current_q:.3f} -> {new_q:.3f}, "
                f"TD error: {td_error:.3f}"
            )
            
        except Exception as e:
            logger.error(f"Error updating Q-values: {e}")
    
    def _action_to_key(self, action: Action) -> str:
        """Convert action to a string key for Q-table storage."""
        
        param_str = json.dumps(action.parameters, sort_keys=True)
        return f"{action.type}:{param_str}"
    
    def get_learning_insights(self) -> Dict[str, Any]:
        """Get insights about the learning system's performance."""
        
        try:
            insights = {
                'learning_metrics': self.learning_metrics.copy(),
                'q_table_size': len(self.q_table),
                'total_state_action_pairs': sum(len(actions) for actions in self.q_table.values()),
                'exploration_rate': self.exploration_rate,
                'learning_rate': self.learning_rate,
                'recent_performance': self._analyze_recent_performance(),
                'top_strategies': self._get_top_strategies(),
                'learning_progress': self._assess_learning_progress()
            }
            
            return insights
            
        except Exception as e:
            logger.error(f"Error getting learning insights: {e}")
            return {}
    
    def _analyze_recent_performance(self) -> Dict[str, Any]:
        """Analyze performance of recent experiences."""
        
        if not self.experiences:
            return {'message': 'No experiences yet'}
        
        recent_experiences = self.experiences[-50:]  # Last 50 experiences
        rewards = [exp.reward for exp in recent_experiences if exp.outcome_measured]
        
        if not rewards:
            return {'message': 'No measured outcomes yet'}
        
        return {
            'average_reward': np.mean(rewards),
            'reward_std': np.std(rewards),
            'positive_outcomes': sum(1 for r in rewards if r > 0),
            'total_outcomes': len(rewards),
            'success_rate': sum(1 for r in rewards if r > 0) / len(rewards)
        }
    
    def _get_top_strategies(self, top_k: int = 5) -> List[Dict[str, Any]]:
        """Get the top-performing strategies discovered."""
        
        strategy_performance = {}
        
        for state_key, actions in self.q_table.items():
            for action_key, q_value in actions.items():
                action_type = action_key.split(':', 1)[0]
                
                if action_type not in strategy_performance:
                    strategy_performance[action_type] = []
                
                strategy_performance[action_type].append(q_value)
        
        # Calculate average Q-value for each action type
        avg_performance = {}
        for action_type, q_values in strategy_performance.items():
            avg_performance[action_type] = np.mean(q_values)
        
        # Sort by performance
        sorted_strategies = sorted(
            avg_performance.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        return [
            {
                'strategy': strategy,
                'average_q_value': performance,
                'frequency': len(strategy_performance[strategy])
            }
            for strategy, performance in sorted_strategies[:top_k]
        ]
    
    def _assess_learning_progress(self) -> Dict[str, Any]:
        """Assess the overall learning progress of the system."""
        
        if len(self.experiences) < 10:
            return {'status': 'insufficient_data'}
        
        # Calculate reward trend over time
        recent_rewards = [exp.reward for exp in self.experiences[-20:] if exp.outcome_measured]
        early_rewards = [exp.reward for exp in self.experiences[:20] if exp.outcome_measured]
        
        if len(recent_rewards) == 0 or len(early_rewards) == 0:
            return {'status': 'insufficient_measured_outcomes'}
        
        improvement = np.mean(recent_rewards) - np.mean(early_rewards)
        
        # Assess exploration vs exploitation balance
        total_actions = self.learning_metrics['exploration_actions'] + self.learning_metrics['exploitation_actions']
        exploration_ratio = self.learning_metrics['exploration_actions'] / max(1, total_actions)
        
        return {
            'status': 'learning',
            'improvement': improvement,
            'learning_trend': 'positive' if improvement > 0 else 'negative',
            'exploration_ratio': exploration_ratio,
            'convergence_indicator': len(self.q_table) / max(1, self.learning_metrics['total_experiences']),
            'recommendation': self._get_learning_recommendation(improvement, exploration_ratio)
        }
    
    def _get_learning_recommendation(self, improvement: float, exploration_ratio: float) -> str:
        """Get recommendation for learning system tuning."""
        
        if improvement < -0.1:
            return "Consider increasing exploration rate or adjusting learning parameters"
        elif improvement > 0.2:
            return "Good learning progress, consider reducing exploration rate"
        elif exploration_ratio > 0.4:
            return "High exploration rate, consider reducing for more exploitation"
        elif exploration_ratio < 0.1:
            return "Low exploration rate, consider increasing to discover new strategies"
        else:
            return "Learning system appears well-balanced"


class PerformanceAnalyzer:
    """Analyzes system performance and identifies optimization opportunities."""
    
    def __init__(self):
        """Initialize performance analyzer."""
        self.analysis_history = []
        self.benchmark_metrics = {}
        
        logger.info("PerformanceAnalyzer initialized")
    
    def analyze_performance_trends(
        self, 
        metrics_history: List[Dict[str, Any]], 
        window_size: int = 7
    ) -> Dict[str, Any]:
        """
        Analyze performance trends over time.
        
        Args:
            metrics_history: Historical metrics data
            window_size: Window size for trend analysis
        
        Returns:
            Trend analysis results
        """
        try:
            if len(metrics_history) < window_size:
                return {'error': 'Insufficient data for trend analysis'}
            
            # Extract key metrics time series
            roi_series = [m.get('roi', 0) for m in metrics_history]
            revenue_series = [m.get('total_revenue', 0) for m in metrics_history]
            cost_series = [m.get('total_cost', 0) for m in metrics_history]
            conversion_series = [m.get('conversion_rate', 0) for m in metrics_history]
            
            # Calculate trends
            trends = {
                'roi_trend': self._calculate_trend(roi_series, window_size),
                'revenue_trend': self._calculate_trend(revenue_series, window_size),
                'cost_trend': self._calculate_trend(cost_series, window_size),
                'conversion_trend': self._calculate_trend(conversion_series, window_size)
            }
            
            # Identify patterns
            patterns = self._identify_patterns(metrics_history)
            
            # Generate insights
            insights = self._generate_trend_insights(trends, patterns)
            
            analysis_result = {
                'trends': trends,
                'patterns': patterns,
                'insights': insights,
                'analyzed_at': datetime.now(),
                'data_points': len(metrics_history)
            }
            
            self.analysis_history.append(analysis_result)
            
            logger.info(f"Analyzed performance trends over {len(metrics_history)} data points")
            return analysis_result
            
        except Exception as e:
            logger.error(f"Error analyzing performance trends: {e}")
            return {'error': str(e)}
    
    def _calculate_trend(self, series: List[float], window_size: int) -> Dict[str, Any]:
        """Calculate trend metrics for a time series."""
        
        if len(series) < 2:
            return {'direction': 'insufficient_data'}
        
        # Calculate moving averages
        recent_avg = np.mean(series[-window_size:])
        previous_avg = np.mean(series[-2*window_size:-window_size]) if len(series) >= 2*window_size else np.mean(series[:-window_size])
        
        # Calculate change
        change = recent_avg - previous_avg
        percent_change = (change / previous_avg * 100) if previous_avg != 0 else 0
        
        # Determine direction
        if abs(percent_change) < 5:
            direction = 'stable'
        elif percent_change > 0:
            direction = 'increasing'
        else:
            direction = 'decreasing'
        
        return {
            'direction': direction,
            'change': change,
            'percent_change': percent_change,
            'recent_average': recent_avg,
            'previous_average': previous_avg,
            'volatility': np.std(series[-window_size:]) if len(series) >= window_size else 0
        }
    
    def _identify_patterns(self, metrics_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Identify patterns in historical metrics."""
        
        patterns = {
            'cyclical_patterns': self._detect_cyclical_patterns(metrics_history),
            'anomalies': self._detect_anomalies(metrics_history),
            'correlations': self._detect_correlations(metrics_history),
            'seasonal_effects': self._detect_seasonal_effects(metrics_history)
        }
        
        return patterns
    
    def _detect_cyclical_patterns(self, metrics_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detect cyclical patterns in the data."""
        
        # Simplified pattern detection
        roi_values = [m.get('roi', 0) for m in metrics_history]
        
        if len(roi_values) < 14:  # Need at least 2 weeks of data
            return {'detected': False, 'reason': 'insufficient_data'}
        
        # Look for weekly patterns (simplified)
        weekly_averages = []
        for i in range(0, len(roi_values) - 7, 7):
            weekly_avg = np.mean(roi_values[i:i+7])
            weekly_averages.append(weekly_avg)
        
        if len(weekly_averages) >= 2:
            weekly_std = np.std(weekly_averages)
            weekly_mean = np.mean(weekly_averages)
            
            # If variation between weeks is low, there might be a pattern
            coefficient_of_variation = weekly_std / weekly_mean if weekly_mean > 0 else 1
            
            return {
                'detected': coefficient_of_variation < 0.2,
                'pattern_type': 'weekly',
                'stability': 1 - coefficient_of_variation,
                'weekly_averages': weekly_averages
            }
        
        return {'detected': False, 'reason': 'insufficient_weekly_data'}
    
    def _detect_anomalies(self, metrics_history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect anomalies in performance data."""
        
        anomalies = []
        
        roi_values = [m.get('roi', 0) for m in metrics_history]
        
        if len(roi_values) < 5:
            return anomalies
        
        # Simple outlier detection using IQR method
        q1 = np.percentile(roi_values, 25)
        q3 = np.percentile(roi_values, 75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        for i, (value, metric) in enumerate(zip(roi_values, metrics_history)):
            if value < lower_bound or value > upper_bound:
                anomalies.append({
                    'index': i,
                    'value': value,
                    'type': 'outlier',
                    'severity': 'high' if abs(value - np.mean(roi_values)) > 2 * np.std(roi_values) else 'medium',
                    'timestamp': metric.get('timestamp', f'index_{i}')
                })
        
        return anomalies
    
    def _detect_correlations(self, metrics_history: List[Dict[str, Any]]) -> Dict[str, float]:
        """Detect correlations between different metrics."""
        
        if len(metrics_history) < 5:
            return {}
        
        # Extract metric series
        roi_values = [m.get('roi', 0) for m in metrics_history]
        revenue_values = [m.get('total_revenue', 0) for m in metrics_history]
        cost_values = [m.get('total_cost', 0) for m in metrics_history]
        conversion_values = [m.get('conversion_rate', 0) for m in metrics_history]
        
        correlations = {}
        
        try:
            correlations['roi_revenue'] = np.corrcoef(roi_values, revenue_values)[0, 1]
            correlations['roi_cost'] = np.corrcoef(roi_values, cost_values)[0, 1]
            correlations['roi_conversion'] = np.corrcoef(roi_values, conversion_values)[0, 1]
            correlations['revenue_cost'] = np.corrcoef(revenue_values, cost_values)[0, 1]
        except:
            pass  # Handle cases where correlation cannot be calculated
        
        return correlations
    
    def _detect_seasonal_effects(self, metrics_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detect seasonal effects in performance data."""
        
        # Simplified seasonal detection based on timestamps
        if len(metrics_history) < 30:  # Need at least a month of data
            return {'detected': False, 'reason': 'insufficient_data'}
        
        # Group by day of week if timestamps are available
        day_performance = {}
        for metric in metrics_history:
            timestamp = metric.get('timestamp')
            if timestamp:
                if isinstance(timestamp, str):
                    try:
                        timestamp = datetime.fromisoformat(timestamp)
                    except:
                        continue
                
                day_of_week = timestamp.weekday()
                roi = metric.get('roi', 0)
                
                if day_of_week not in day_performance:
                    day_performance[day_of_week] = []
                day_performance[day_of_week].append(roi)
        
        if len(day_performance) >= 5:  # Have data for at least 5 days of week
            daily_averages = {day: np.mean(values) for day, values in day_performance.items()}
            
            # Check if there's significant variation between days
            avg_values = list(daily_averages.values())
            variation = np.std(avg_values) / np.mean(avg_values) if np.mean(avg_values) > 0 else 0
            
            return {
                'detected': variation > 0.1,  # 10% variation threshold
                'daily_averages': daily_averages,
                'variation_coefficient': variation,
                'best_day': max(daily_averages.keys(), key=lambda k: daily_averages[k]),
                'worst_day': min(daily_averages.keys(), key=lambda k: daily_averages[k])
            }
        
        return {'detected': False, 'reason': 'insufficient_daily_data'}
    
    def _generate_trend_insights(
        self, 
        trends: Dict[str, Any], 
        patterns: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable insights from trend analysis."""
        
        insights = []
        
        # ROI insights
        roi_trend = trends.get('roi_trend', {})
        if roi_trend.get('direction') == 'decreasing':
            insights.append(f"ROI is declining by {roi_trend.get('percent_change', 0):.1f}%. Consider optimizing underperforming campaigns.")
        elif roi_trend.get('direction') == 'increasing':
            insights.append(f"ROI is improving by {roi_trend.get('percent_change', 0):.1f}%. Scale successful strategies.")
        
        # Cost insights
        cost_trend = trends.get('cost_trend', {})
        revenue_trend = trends.get('revenue_trend', {})
        
        if (cost_trend.get('direction') == 'increasing' and 
            revenue_trend.get('direction') != 'increasing'):
            insights.append("Costs are rising faster than revenue. Review campaign efficiency.")
        
        # Pattern insights
        cyclical = patterns.get('cyclical_patterns', {})
        if cyclical.get('detected'):
            insights.append(f"Detected {cyclical.get('pattern_type')} performance patterns. Consider optimizing for these cycles.")
        
        anomalies = patterns.get('anomalies', [])
        if len(anomalies) > 0:
            insights.append(f"Detected {len(anomalies)} performance anomalies. Investigate causes and adjust strategies.")
        
        seasonal = patterns.get('seasonal_effects', {})
        if seasonal.get('detected'):
            best_day = seasonal.get('best_day')
            worst_day = seasonal.get('worst_day')
            days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            if best_day is not None and worst_day is not None:
                insights.append(f"Performance varies by day of week. {days[best_day]} performs best, {days[worst_day]} performs worst.")
        
        return insights
    
    def benchmark_performance(
        self, 
        current_metrics: Dict[str, Any], 
        benchmark_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Benchmark current performance against industry standards or historical performance.
        
        Args:
            current_metrics: Current system metrics
            benchmark_data: External benchmark data (optional)
        
        Returns:
            Benchmarking results
        """
        try:
            # Default industry benchmarks (these would come from external sources in production)
            industry_benchmarks = benchmark_data or {
                'roi': {'good': 3.0, 'average': 2.0, 'poor': 1.0},
                'conversion_rate': {'good': 5.0, 'average': 2.5, 'poor': 1.0},
                'cpc': {'good': 0.50, 'average': 1.00, 'poor': 2.00},
                'ctr': {'good': 3.0, 'average': 2.0, 'poor': 1.0}
            }
            
            benchmarking_results = {}
            
            for metric, thresholds in industry_benchmarks.items():
                current_value = current_metrics.get(metric, 0)
                
                if current_value >= thresholds['good']:
                    performance_level = 'excellent'
                    percentile = 90
                elif current_value >= thresholds['average']:
                    performance_level = 'good'
                    percentile = 70
                elif current_value >= thresholds['poor']:
                    performance_level = 'average'
                    percentile = 50
                else:
                    performance_level = 'poor'
                    percentile = 20
                
                benchmarking_results[metric] = {
                    'current_value': current_value,
                    'performance_level': performance_level,
                    'estimated_percentile': percentile,
                    'gap_to_good': max(0, thresholds['good'] - current_value),
                    'gap_to_excellent': max(0, thresholds['good'] * 1.5 - current_value)
                }
            
            # Overall performance score
            overall_score = np.mean([r['estimated_percentile'] for r in benchmarking_results.values()])
            
            return {
                'overall_score': overall_score,
                'performance_level': self._categorize_overall_performance(overall_score),
                'metric_benchmarks': benchmarking_results,
                'recommendations': self._generate_benchmark_recommendations(benchmarking_results),
                'benchmarked_at': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Error benchmarking performance: {e}")
            return {'error': str(e)}
    
    def _categorize_overall_performance(self, score: float) -> str:
        """Categorize overall performance based on score."""
        
        if score >= 80:
            return 'excellent'
        elif score >= 65:
            return 'good'
        elif score >= 50:
            return 'average'
        else:
            return 'needs_improvement'
    
    def _generate_benchmark_recommendations(
        self, 
        benchmarks: Dict[str, Dict[str, Any]]
    ) -> List[str]:
        """Generate recommendations based on benchmark analysis."""
        
        recommendations = []
        
        for metric, data in benchmarks.items():
            performance_level = data['performance_level']
            gap_to_good = data['gap_to_good']
            
            if performance_level == 'poor' and gap_to_good > 0:
                if metric == 'roi':
                    recommendations.append(f"ROI is below industry average. Focus on improving conversion rates and reducing costs. Target improvement: +{gap_to_good:.2f}")
                elif metric == 'conversion_rate':
                    recommendations.append(f"Conversion rate needs improvement. Optimize landing pages and calls-to-action. Target improvement: +{gap_to_good:.2f}%")
                elif metric == 'cpc':
                    recommendations.append(f"Cost per click is high. Improve ad quality scores and bidding strategies. Target reduction: -${gap_to_good:.2f}")
        
        if not recommendations:
            recommendations.append("Performance is meeting or exceeding industry benchmarks. Focus on scaling successful strategies.")
        
        return recommendations