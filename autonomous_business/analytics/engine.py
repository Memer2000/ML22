"""
Main analytics engine that orchestrates all analytics and learning components.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .metrics import MetricsCollector, KPICalculator, KPISnapshot
from .learning import ReinforcementLearner, PerformanceAnalyzer, LearningExperience, Action
from .feedback import FeedbackProcessor, FeedbackEvent
from ..shared.database import Database

logger = logging.getLogger(__name__)


class AnalyticsEngine:
    """Main analytics engine for the autonomous business system."""
    
    def __init__(
        self, 
        database: Database,
        learning_config: Dict[str, Any] = None
    ):
        """
        Initialize analytics engine.
        
        Args:
            database: Database instance for data access
            learning_config: Configuration for learning components
        """
        self.database = database
        self.learning_config = learning_config or {}
        
        # Initialize components
        self.metrics_collector = MetricsCollector(database)
        self.kpi_calculator = KPICalculator(database)
        self.reinforcement_learner = ReinforcementLearner(
            learning_rate=self.learning_config.get('learning_rate', 0.1),
            exploration_rate=self.learning_config.get('exploration_rate', 0.2),
            discount_factor=self.learning_config.get('discount_factor', 0.95)
        )
        self.performance_analyzer = PerformanceAnalyzer()
        self.feedback_processor = FeedbackProcessor(
            learning_rate=self.learning_config.get('feedback_learning_rate', 0.1)
        )
        
        # Engine state
        self.current_state = None
        self.last_action = None
        self.last_analysis = None
        self.optimization_cycle_count = 0
        
        logger.info("AnalyticsEngine initialized with all components")
    
    def run_analysis_cycle(self) -> Dict[str, Any]:
        """
        Run a complete analysis cycle including metrics collection, learning, and optimization.
        
        Returns:
            Analysis cycle results
        """
        try:
            cycle_start = datetime.now()
            self.optimization_cycle_count += 1
            
            logger.info(f"Starting analysis cycle #{self.optimization_cycle_count}")
            
            # Step 1: Collect current metrics
            system_metrics = self.metrics_collector.collect_system_metrics(time_period=7)
            current_kpis = self.kpi_calculator.calculate_current_kpis()
            
            # Step 2: Update learning state
            current_state = self.reinforcement_learner.get_current_state(system_metrics)
            
            # Step 3: Process any pending feedback
            feedback_summary = self.feedback_processor.get_feedback_summary(days=1)
            
            # Step 4: Update learning if we have previous experience
            if self.current_state and self.last_action:
                # Calculate reward based on performance improvement
                reward = self._calculate_cycle_reward(current_kpis, system_metrics)
                
                # Create learning experience
                experience = LearningExperience(
                    state=self.current_state,
                    action=self.last_action,
                    reward=reward,
                    next_state=current_state
                )
                
                # Update learning
                self.reinforcement_learner.update_learning(experience, reward)
            
            # Step 5: Select next action
            next_action = self.reinforcement_learner.select_action(current_state)
            
            # Step 6: Perform trend analysis
            metrics_history = self._get_metrics_history(days=30)
            trend_analysis = self.performance_analyzer.analyze_performance_trends(metrics_history)
            
            # Step 7: Generate insights and recommendations
            insights = self._generate_cycle_insights(
                current_kpis, system_metrics, trend_analysis, feedback_summary
            )
            
            # Step 8: Calculate optimization impact
            optimization_impact = self._calculate_optimization_impact(next_action, current_state)
            
            # Update state for next cycle
            self.current_state = current_state
            self.last_action = next_action
            
            cycle_duration = (datetime.now() - cycle_start).total_seconds()
            
            # Compile results
            cycle_results = {
                'cycle_number': self.optimization_cycle_count,
                'timestamp': cycle_start,
                'duration_seconds': cycle_duration,
                'current_kpis': self._kpi_snapshot_to_dict(current_kpis),
                'system_metrics': system_metrics,
                'selected_action': self._action_to_dict(next_action),
                'trend_analysis': trend_analysis,
                'feedback_summary': feedback_summary,
                'insights': insights,
                'optimization_impact': optimization_impact,
                'learning_progress': self.reinforcement_learner.get_learning_insights(),
                'recommendations': self._generate_actionable_recommendations(insights, next_action)
            }
            
            self.last_analysis = cycle_results
            
            logger.info(
                f"Completed analysis cycle #{self.optimization_cycle_count} "
                f"in {cycle_duration:.2f}s. ROI: {current_kpis.roi:.2f}, "
                f"Revenue: ${current_kpis.total_revenue:.2f}"
            )
            
            return cycle_results
            
        except Exception as e:
            logger.error(f"Error in analysis cycle: {e}")
            return {'error': str(e), 'cycle_number': self.optimization_cycle_count}
    
    def _calculate_cycle_reward(
        self, 
        current_kpis: KPISnapshot, 
        system_metrics: Dict[str, Any]
    ) -> float:
        """Calculate reward for the current cycle based on performance metrics."""
        
        try:
            reward = 0.0
            
            # ROI component (primary reward signal)
            roi = current_kpis.roi
            if roi >= 3.0:
                reward += 1.0
            elif roi >= 2.0:
                reward += 0.5
            elif roi >= 1.2:
                reward += 0.2
            elif roi >= 1.0:
                reward += 0.0
            else:
                reward -= 0.5
            
            # Revenue growth component
            revenue = current_kpis.total_revenue
            if revenue > 1000:
                reward += 0.3
            elif revenue > 500:
                reward += 0.1
            
            # Cost efficiency component
            if current_kpis.total_cost > 0:
                efficiency = current_kpis.total_revenue / current_kpis.total_cost
                if efficiency > 2.5:
                    reward += 0.2
                elif efficiency < 1.2:
                    reward -= 0.2
            
            # Conversion rate component
            conversion_rate = current_kpis.conversion_rate
            if conversion_rate > 5.0:
                reward += 0.2
            elif conversion_rate > 3.0:
                reward += 0.1
            elif conversion_rate < 1.0:
                reward -= 0.1
            
            return round(reward, 3)
            
        except Exception as e:
            logger.error(f"Error calculating cycle reward: {e}")
            return 0.0
    
    def _get_metrics_history(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get historical metrics data for trend analysis."""
        
        try:
            # In a real implementation, this would fetch from database
            # For now, we'll simulate historical data
            
            history = []
            current_date = datetime.now()
            
            for i in range(days):
                date = current_date - timedelta(days=i)
                
                # Simulate metrics with some trend and randomness
                base_roi = 1.8 + (i / days) * 0.4  # Improving trend
                noise = (hash(str(date)) % 100 - 50) / 500  # Random noise
                
                metrics = {
                    'timestamp': date,
                    'roi': max(0.5, base_roi + noise),
                    'total_revenue': max(0, 500 + i * 10 + (hash(str(date)) % 200 - 100)),
                    'total_cost': max(0, 300 + i * 5 + (hash(str(date)) % 100 - 50)),
                    'conversion_rate': max(0.5, 2.5 + (i / days) * 1.0 + noise * 10),
                    'opportunities': max(1, 10 + i // 3)
                }
                
                history.append(metrics)
            
            return list(reversed(history))  # Chronological order
            
        except Exception as e:
            logger.error(f"Error getting metrics history: {e}")
            return []
    
    def _generate_cycle_insights(
        self,
        current_kpis: KPISnapshot,
        system_metrics: Dict[str, Any],
        trend_analysis: Dict[str, Any],
        feedback_summary: Dict[str, Any]
    ) -> List[str]:
        """Generate insights from the current analysis cycle."""
        
        insights = []
        
        try:
            # Performance insights
            if current_kpis.roi > 2.5:
                insights.append(f"Strong ROI of {current_kpis.roi:.1f}x indicates effective strategy execution")
            elif current_kpis.roi < 1.2:
                insights.append(f"Low ROI of {current_kpis.roi:.1f}x requires immediate optimization")
            
            # Trend insights
            trends = trend_analysis.get('trends', {})
            roi_trend = trends.get('roi_trend', {})
            
            if roi_trend.get('direction') == 'increasing':
                insights.append(f"ROI trending upward by {roi_trend.get('percent_change', 0):.1f}% - momentum is building")
            elif roi_trend.get('direction') == 'decreasing':
                insights.append(f"ROI declining by {roi_trend.get('percent_change', 0):.1f}% - intervention needed")
            
            # Feedback insights
            if feedback_summary.get('positive_ratio', 0) > 0.7:
                insights.append("Majority of recent actions yielding positive results")
            elif feedback_summary.get('positive_ratio', 0) < 0.3:
                insights.append("Recent actions showing poor results - strategy adjustment needed")
            
            # Cost efficiency insights
            if current_kpis.total_cost > 0:
                cost_ratio = current_kpis.total_cost / current_kpis.total_revenue
                if cost_ratio > 0.7:
                    insights.append("High cost-to-revenue ratio suggests need for better efficiency")
                elif cost_ratio < 0.4:
                    insights.append("Excellent cost efficiency - consider scaling successful campaigns")
            
            # Learning insights
            learning_stats = self.reinforcement_learner.learning_metrics
            if learning_stats['total_experiences'] > 50:
                success_rate = learning_stats['successful_actions'] / learning_stats['total_experiences']
                if success_rate > 0.6:
                    insights.append("Learning system showing good adaptation - majority of actions successful")
                elif success_rate < 0.4:
                    insights.append("Learning system struggling - may need parameter adjustment")
            
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            insights.append("Error generating insights - system analysis may be incomplete")
        
        return insights
    
    def _calculate_optimization_impact(
        self, 
        action: Action, 
        current_state
    ) -> Dict[str, Any]:
        """Calculate expected impact of the selected optimization action."""
        
        try:
            impact = {
                'action_type': action.type,
                'expected_impact': action.expected_impact,
                'estimated_cost': action.cost,
                'confidence': 0.7,  # Default confidence
                'expected_outcomes': []
            }
            
            # Generate expected outcomes based on action type
            if action.type == 'adjust_budget_allocation':
                multiplier = action.parameters.get('multiplier', 1.0)
                if multiplier > 1.1:
                    impact['expected_outcomes'].append(f"Increase campaign reach by ~{(multiplier-1)*100:.0f}%")
                elif multiplier < 0.9:
                    impact['expected_outcomes'].append(f"Reduce costs by ~{(1-multiplier)*100:.0f}%")
                    
            elif action.type == 'create_new_content':
                content_type = action.parameters.get('content_type', 'blog_post')
                impact['expected_outcomes'].append(f"New {content_type} may generate additional revenue stream")
                
            elif action.type == 'optimize_affiliate_placement':
                impact['expected_outcomes'].append("Improved affiliate link placement may increase conversion rate")
                
            elif action.type == 'pause_underperforming_content':
                threshold = action.parameters.get('threshold', 1.0)
                impact['expected_outcomes'].append(f"Pausing content with ROI < {threshold} will improve overall efficiency")
            
            # Estimate timeframe
            if action.cost > 30:
                impact['timeframe'] = 'medium_term'  # 1-4 weeks
            elif action.cost > 10:
                impact['timeframe'] = 'short_term'   # 1-7 days
            else:
                impact['timeframe'] = 'immediate'    # 1-24 hours
            
            return impact
            
        except Exception as e:
            logger.error(f"Error calculating optimization impact: {e}")
            return {'error': str(e)}
    
    def _generate_actionable_recommendations(
        self, 
        insights: List[str], 
        next_action: Action
    ) -> List[Dict[str, Any]]:
        """Generate actionable recommendations based on insights."""
        
        recommendations = []
        
        try:
            # High-priority recommendation based on selected action
            recommendations.append({
                'priority': 'high',
                'action': f"Execute {next_action.type}",
                'description': f"System recommends {next_action.type} with parameters: {next_action.parameters}",
                'expected_impact': next_action.expected_impact,
                'cost': next_action.cost,
                'category': 'optimization'
            })
            
            # Generate additional recommendations based on insights
            for insight in insights:
                if 'low roi' in insight.lower() or 'declining' in insight.lower():
                    recommendations.append({
                        'priority': 'high',
                        'action': 'Review underperforming campaigns',
                        'description': 'Analyze and optimize or pause campaigns with ROI < 1.2',
                        'expected_impact': 0.3,
                        'cost': 5.0,
                        'category': 'performance'
                    })
                    
                elif 'strong roi' in insight.lower() or 'excellent' in insight.lower():
                    recommendations.append({
                        'priority': 'medium',
                        'action': 'Scale successful strategies',
                        'description': 'Increase budget allocation to high-performing campaigns',
                        'expected_impact': 0.4,
                        'cost': 20.0,
                        'category': 'scaling'
                    })
                    
                elif 'cost efficiency' in insight.lower():
                    recommendations.append({
                        'priority': 'medium',
                        'action': 'Optimize cost structure',
                        'description': 'Review and optimize campaign bidding and budget allocation',
                        'expected_impact': 0.2,
                        'cost': 10.0,
                        'category': 'efficiency'
                    })
            
            # Always include monitoring recommendation
            recommendations.append({
                'priority': 'low',
                'action': 'Continue monitoring',
                'description': 'Monitor performance metrics and be ready to adjust strategies',
                'expected_impact': 0.1,
                'cost': 0.0,
                'category': 'monitoring'
            })
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
        
        return recommendations
    
    def _kpi_snapshot_to_dict(self, kpi_snapshot: KPISnapshot) -> Dict[str, Any]:
        """Convert KPISnapshot to dictionary."""
        
        return {
            'timestamp': kpi_snapshot.timestamp.isoformat(),
            'total_revenue': kpi_snapshot.total_revenue,
            'total_cost': kpi_snapshot.total_cost,
            'roi': kpi_snapshot.roi,
            'conversion_rate': kpi_snapshot.conversion_rate,
            'customer_acquisition_cost': kpi_snapshot.customer_acquisition_cost,
            'lifetime_value': kpi_snapshot.lifetime_value,
            'content_performance_score': kpi_snapshot.content_performance_score,
            'campaign_efficiency': kpi_snapshot.campaign_efficiency
        }
    
    def _action_to_dict(self, action: Action) -> Dict[str, Any]:
        """Convert Action to dictionary."""
        
        return {
            'type': action.type,
            'parameters': action.parameters,
            'timestamp': action.timestamp.isoformat(),
            'expected_impact': action.expected_impact,
            'cost': action.cost
        }
    
    def get_analytics_dashboard(self) -> Dict[str, Any]:
        """
        Generate comprehensive analytics dashboard data.
        
        Returns:
            Dashboard data dictionary
        """
        try:
            # Current performance
            current_kpis = self.kpi_calculator.calculate_current_kpis()
            system_metrics = self.metrics_collector.collect_system_metrics(time_period=30)
            
            # Learning insights
            learning_insights = self.reinforcement_learner.get_learning_insights()
            
            # Recent feedback summary
            feedback_summary = self.feedback_processor.get_feedback_summary(days=7)
            
            # Performance trends
            metrics_history = self._get_metrics_history(days=30)
            trend_analysis = self.performance_analyzer.analyze_performance_trends(metrics_history)
            
            # Benchmarking
            benchmark_results = self.performance_analyzer.benchmark_performance(
                {
                    'roi': current_kpis.roi,
                    'conversion_rate': current_kpis.conversion_rate,
                    'cpc': system_metrics.get('avg_cpc', 1.0),
                    'ctr': system_metrics.get('avg_ctr', 2.0)
                }
            )
            
            dashboard = {
                'generated_at': datetime.now().isoformat(),
                'current_performance': {
                    'kpis': self._kpi_snapshot_to_dict(current_kpis),
                    'system_metrics': system_metrics,
                    'performance_score': benchmark_results.get('overall_score', 0)
                },
                'learning_system': {
                    'insights': learning_insights,
                    'optimization_cycles': self.optimization_cycle_count,
                    'learning_progress': learning_insights.get('learning_progress', {}),
                    'top_strategies': learning_insights.get('top_strategies', [])
                },
                'trend_analysis': trend_analysis,
                'feedback_analysis': feedback_summary,
                'benchmarking': benchmark_results,
                'recent_actions': self._get_recent_actions(5),
                'optimization_opportunities': self._identify_optimization_opportunities(),
                'performance_forecast': self._generate_performance_forecast()
            }
            
            return dashboard
            
        except Exception as e:
            logger.error(f"Error generating analytics dashboard: {e}")
            return {'error': str(e)}
    
    def _get_recent_actions(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent actions taken by the system."""
        
        # In a real implementation, this would fetch from action history
        if self.last_action:
            return [self._action_to_dict(self.last_action)]
        return []
    
    def _identify_optimization_opportunities(self) -> List[Dict[str, str]]:
        """Identify current optimization opportunities."""
        
        opportunities = []
        
        try:
            current_kpis = self.kpi_calculator.calculate_current_kpis()
            
            if current_kpis.roi < 2.0:
                opportunities.append({
                    'type': 'roi_improvement',
                    'description': 'ROI below target - optimize campaigns and reduce costs',
                    'priority': 'high'
                })
            
            if current_kpis.conversion_rate < 3.0:
                opportunities.append({
                    'type': 'conversion_optimization',
                    'description': 'Low conversion rate - improve landing pages and targeting',
                    'priority': 'medium'
                })
            
            if current_kpis.customer_acquisition_cost > current_kpis.lifetime_value * 0.3:
                opportunities.append({
                    'type': 'cac_optimization',
                    'description': 'High customer acquisition cost - improve targeting efficiency',
                    'priority': 'medium'
                })
            
        except Exception as e:
            logger.error(f"Error identifying optimization opportunities: {e}")
        
        return opportunities
    
    def _generate_performance_forecast(self) -> Dict[str, Any]:
        """Generate performance forecast based on current trends."""
        
        try:
            current_kpis = self.kpi_calculator.calculate_current_kpis()
            
            # Simple linear forecast
            forecast_days = 30
            growth_rate = 0.1  # 10% monthly growth assumption
            
            forecast = {
                'forecast_period_days': forecast_days,
                'projected_revenue': current_kpis.total_revenue * (1 + growth_rate),
                'projected_cost': current_kpis.total_cost * (1 + growth_rate * 0.8),  # Cost grows slower
                'projected_roi': 0,
                'confidence_level': 0.7,
                'assumptions': [
                    'Current optimization trends continue',
                    'No major market disruptions',
                    'Continued learning system improvements'
                ]
            }
            
            # Calculate projected ROI
            if forecast['projected_cost'] > 0:
                forecast['projected_roi'] = forecast['projected_revenue'] / forecast['projected_cost']
            
            return forecast
            
        except Exception as e:
            logger.error(f"Error generating performance forecast: {e}")
            return {}
    
    def process_external_feedback(
        self, 
        feedback_type: str, 
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process external feedback from user interactions or external systems.
        
        Args:
            feedback_type: Type of feedback (conversion, engagement, etc.)
            data: Feedback data
        
        Returns:
            Processing results
        """
        try:
            return self.feedback_processor.process_batch_feedback([{
                'type': feedback_type,
                'data': data,
                'timestamp': datetime.now()
            }])
            
        except Exception as e:
            logger.error(f"Error processing external feedback: {e}")
            return {'error': str(e)}