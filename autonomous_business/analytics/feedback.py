"""
Feedback processing system for continuous learning and improvement.
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class FeedbackType(Enum):
    """Types of feedback the system can receive."""
    PERFORMANCE_METRIC = "performance_metric"
    USER_BEHAVIOR = "user_behavior"
    CONVERSION_EVENT = "conversion_event"
    COST_EFFICIENCY = "cost_efficiency"
    CONTENT_ENGAGEMENT = "content_engagement"
    CAMPAIGN_OUTCOME = "campaign_outcome"
    EXTERNAL_SIGNAL = "external_signal"


@dataclass
class FeedbackEvent:
    """Represents a feedback event for the learning system."""
    event_id: str
    feedback_type: FeedbackType
    source: str
    data: Dict[str, Any]
    timestamp: datetime
    processed: bool = False
    impact_score: float = 0.0
    related_actions: List[str] = None


class FeedbackProcessor:
    """Processes feedback from various sources to improve system performance."""
    
    def __init__(self, learning_rate: float = 0.1):
        """
        Initialize feedback processor.
        
        Args:
            learning_rate: Rate at which to incorporate feedback
        """
        self.learning_rate = learning_rate
        self.feedback_buffer = []
        self.max_buffer_size = 1000
        
        # Feedback processing weights
        self.feedback_weights = {
            FeedbackType.CONVERSION_EVENT: 1.0,
            FeedbackType.PERFORMANCE_METRIC: 0.8,
            FeedbackType.COST_EFFICIENCY: 0.9,
            FeedbackType.CONTENT_ENGAGEMENT: 0.6,
            FeedbackType.CAMPAIGN_OUTCOME: 0.9,
            FeedbackType.USER_BEHAVIOR: 0.5,
            FeedbackType.EXTERNAL_SIGNAL: 0.3
        }
        
        # Processing statistics
        self.processing_stats = {
            'total_events': 0,
            'positive_feedback': 0,
            'negative_feedback': 0,
            'neutral_feedback': 0,
            'avg_impact_score': 0.0,
            'last_processed': None
        }
        
        logger.info("FeedbackProcessor initialized")
    
    def process_conversion_feedback(
        self, 
        opportunity_id: str, 
        content_id: str, 
        campaign_id: str, 
        conversion_data: Dict[str, Any]
    ) -> float:
        """
        Process conversion feedback to calculate reward signal.
        
        Args:
            opportunity_id: ID of the opportunity
            content_id: ID of the content
            campaign_id: ID of the campaign
            conversion_data: Conversion event data
        
        Returns:
            Calculated reward score
        """
        try:
            # Extract conversion metrics
            revenue = conversion_data.get('revenue', 0.0)
            cost = conversion_data.get('cost', 0.0)
            conversion_value = conversion_data.get('conversion_value', 0.0)
            time_to_conversion = conversion_data.get('time_to_conversion', 0)
            
            # Calculate base reward from ROI
            roi = revenue / cost if cost > 0 else 0
            base_reward = self._calculate_roi_reward(roi)
            
            # Apply modifiers based on conversion characteristics
            reward_modifiers = []
            
            # Time to conversion modifier (faster conversions get bonus)
            if time_to_conversion > 0:
                if time_to_conversion <= 3600:  # 1 hour
                    reward_modifiers.append(0.2)
                elif time_to_conversion <= 86400:  # 1 day
                    reward_modifiers.append(0.1)
                elif time_to_conversion > 604800:  # 1 week
                    reward_modifiers.append(-0.1)
            
            # Conversion value modifier
            if conversion_value > 100:
                reward_modifiers.append(0.15)
            elif conversion_value > 50:
                reward_modifiers.append(0.05)
            
            # Apply modifiers
            final_reward = base_reward
            for modifier in reward_modifiers:
                final_reward += modifier
            
            # Create feedback event
            feedback_event = FeedbackEvent(
                event_id=f"conv_{opportunity_id}_{int(datetime.now().timestamp())}",
                feedback_type=FeedbackType.CONVERSION_EVENT,
                source="conversion_tracking",
                data={
                    'opportunity_id': opportunity_id,
                    'content_id': content_id,
                    'campaign_id': campaign_id,
                    'reward_score': final_reward,
                    'conversion_data': conversion_data
                },
                timestamp=datetime.now(),
                impact_score=abs(final_reward),
                related_actions=[f"promote_content_{content_id}", f"optimize_campaign_{campaign_id}"]
            )
            
            self._add_feedback_event(feedback_event)
            
            logger.info(
                f"Processed conversion feedback: opportunity={opportunity_id}, "
                f"reward={final_reward:.3f}, revenue=${revenue:.2f}"
            )
            
            return final_reward
            
        except Exception as e:
            logger.error(f"Error processing conversion feedback: {e}")
            return 0.0
    
    def _calculate_roi_reward(self, roi: float) -> float:
        """Calculate reward based on ROI performance."""
        
        if roi >= 3.0:
            return 1.0  # Excellent performance
        elif roi >= 2.0:
            return 0.5  # Good performance
        elif roi >= 1.2:
            return 0.2  # Acceptable performance
        elif roi >= 1.0:
            return 0.0  # Break-even
        elif roi >= 0.5:
            return -0.3  # Poor performance
        else:
            return -0.8  # Very poor performance
    
    def process_engagement_feedback(
        self, 
        content_id: str, 
        engagement_metrics: Dict[str, Any]
    ) -> float:
        """
        Process content engagement feedback.
        
        Args:
            content_id: ID of the content
            engagement_metrics: Engagement metrics data
        
        Returns:
            Calculated engagement reward score
        """
        try:
            # Extract engagement metrics
            page_views = engagement_metrics.get('page_views', 0)
            time_on_page = engagement_metrics.get('time_on_page', 0)
            bounce_rate = engagement_metrics.get('bounce_rate', 1.0)
            social_shares = engagement_metrics.get('social_shares', 0)
            comments = engagement_metrics.get('comments', 0)
            affiliate_clicks = engagement_metrics.get('affiliate_clicks', 0)
            
            # Calculate engagement score
            engagement_score = 0.0
            
            # Page views component (normalized)
            if page_views > 10000:
                engagement_score += 0.3
            elif page_views > 5000:
                engagement_score += 0.2
            elif page_views > 1000:
                engagement_score += 0.1
            
            # Time on page component
            if time_on_page > 300:  # 5 minutes
                engagement_score += 0.2
            elif time_on_page > 120:  # 2 minutes
                engagement_score += 0.1
            
            # Bounce rate component (lower is better)
            if bounce_rate < 0.3:
                engagement_score += 0.2
            elif bounce_rate < 0.5:
                engagement_score += 0.1
            elif bounce_rate > 0.8:
                engagement_score -= 0.1
            
            # Social engagement component
            social_engagement = social_shares + comments * 2
            if social_engagement > 100:
                engagement_score += 0.2
            elif social_engagement > 50:
                engagement_score += 0.1
            
            # Affiliate click component
            if affiliate_clicks > 0:
                click_rate = affiliate_clicks / page_views if page_views > 0 else 0
                if click_rate > 0.05:  # 5% click rate
                    engagement_score += 0.3
                elif click_rate > 0.02:  # 2% click rate
                    engagement_score += 0.1
            
            # Create feedback event
            feedback_event = FeedbackEvent(
                event_id=f"eng_{content_id}_{int(datetime.now().timestamp())}",
                feedback_type=FeedbackType.CONTENT_ENGAGEMENT,
                source="analytics_tracking",
                data={
                    'content_id': content_id,
                    'engagement_score': engagement_score,
                    'metrics': engagement_metrics
                },
                timestamp=datetime.now(),
                impact_score=abs(engagement_score) * 0.6,  # Lower impact than conversions
                related_actions=[f"optimize_content_{content_id}"]
            )
            
            self._add_feedback_event(feedback_event)
            
            logger.info(
                f"Processed engagement feedback: content={content_id}, "
                f"score={engagement_score:.3f}, views={page_views}"
            )
            
            return engagement_score
            
        except Exception as e:
            logger.error(f"Error processing engagement feedback: {e}")
            return 0.0
    
    def process_campaign_feedback(
        self, 
        campaign_id: str, 
        campaign_metrics: Dict[str, Any]
    ) -> float:
        """
        Process campaign performance feedback.
        
        Args:
            campaign_id: ID of the campaign
            campaign_metrics: Campaign performance metrics
        
        Returns:
            Calculated campaign reward score
        """
        try:
            # Extract campaign metrics
            spend = campaign_metrics.get('cost', 0.0)
            revenue = campaign_metrics.get('revenue', 0.0)
            clicks = campaign_metrics.get('clicks', 0)
            impressions = campaign_metrics.get('impressions', 0)
            conversions = campaign_metrics.get('conversions', 0)
            ctr = campaign_metrics.get('ctr', 0.0)
            quality_score = campaign_metrics.get('quality_score', 5.0)
            
            # Calculate campaign performance score
            campaign_score = 0.0
            
            # ROI component
            roi = revenue / spend if spend > 0 else 0
            campaign_score += self._calculate_roi_reward(roi) * 0.5
            
            # CTR component
            if ctr > 3.0:
                campaign_score += 0.2
            elif ctr > 2.0:
                campaign_score += 0.1
            elif ctr < 1.0:
                campaign_score -= 0.1
            
            # Quality score component
            if quality_score >= 8.0:
                campaign_score += 0.15
            elif quality_score >= 6.0:
                campaign_score += 0.05
            elif quality_score < 4.0:
                campaign_score -= 0.1
            
            # Conversion rate component
            conversion_rate = conversions / clicks if clicks > 0 else 0
            if conversion_rate > 0.05:  # 5%
                campaign_score += 0.2
            elif conversion_rate > 0.02:  # 2%
                campaign_score += 0.1
            elif conversion_rate < 0.01:  # 1%
                campaign_score -= 0.1
            
            # Volume component (reward for scale)
            if clicks > 1000:
                campaign_score += 0.1
            elif clicks > 500:
                campaign_score += 0.05
            
            # Create feedback event
            feedback_event = FeedbackEvent(
                event_id=f"camp_{campaign_id}_{int(datetime.now().timestamp())}",
                feedback_type=FeedbackType.CAMPAIGN_OUTCOME,
                source="campaign_tracking",
                data={
                    'campaign_id': campaign_id,
                    'campaign_score': campaign_score,
                    'metrics': campaign_metrics
                },
                timestamp=datetime.now(),
                impact_score=abs(campaign_score) * 0.8,
                related_actions=[f"optimize_campaign_{campaign_id}"]
            )
            
            self._add_feedback_event(feedback_event)
            
            logger.info(
                f"Processed campaign feedback: campaign={campaign_id}, "
                f"score={campaign_score:.3f}, ROI={roi:.2f}"
            )
            
            return campaign_score
            
        except Exception as e:
            logger.error(f"Error processing campaign feedback: {e}")
            return 0.0
    
    def process_cost_efficiency_feedback(
        self, 
        action_id: str, 
        cost_data: Dict[str, Any]
    ) -> float:
        """
        Process cost efficiency feedback for actions taken.
        
        Args:
            action_id: ID of the action
            cost_data: Cost and efficiency data
        
        Returns:
            Calculated cost efficiency reward score
        """
        try:
            actual_cost = cost_data.get('actual_cost', 0.0)
            expected_cost = cost_data.get('expected_cost', 0.0)
            efficiency_gain = cost_data.get('efficiency_gain', 0.0)
            time_saved = cost_data.get('time_saved', 0.0)
            
            # Calculate efficiency score
            efficiency_score = 0.0
            
            # Cost variance component
            if expected_cost > 0:
                cost_variance = (expected_cost - actual_cost) / expected_cost
                if cost_variance > 0.2:  # 20% under budget
                    efficiency_score += 0.3
                elif cost_variance > 0.1:  # 10% under budget
                    efficiency_score += 0.15
                elif cost_variance < -0.2:  # 20% over budget
                    efficiency_score -= 0.3
                elif cost_variance < -0.1:  # 10% over budget
                    efficiency_score -= 0.15
            
            # Efficiency gain component
            if efficiency_gain > 0.3:  # 30% efficiency improvement
                efficiency_score += 0.4
            elif efficiency_gain > 0.1:  # 10% efficiency improvement
                efficiency_score += 0.2
            elif efficiency_gain < -0.1:  # 10% efficiency loss
                efficiency_score -= 0.2
            
            # Time savings component
            if time_saved > 3600:  # 1 hour saved
                efficiency_score += 0.2
            elif time_saved > 1800:  # 30 minutes saved
                efficiency_score += 0.1
            
            # Create feedback event
            feedback_event = FeedbackEvent(
                event_id=f"cost_{action_id}_{int(datetime.now().timestamp())}",
                feedback_type=FeedbackType.COST_EFFICIENCY,
                source="cost_tracking",
                data={
                    'action_id': action_id,
                    'efficiency_score': efficiency_score,
                    'cost_data': cost_data
                },
                timestamp=datetime.now(),
                impact_score=abs(efficiency_score) * 0.7,
                related_actions=[action_id]
            )
            
            self._add_feedback_event(feedback_event)
            
            logger.info(
                f"Processed cost efficiency feedback: action={action_id}, "
                f"score={efficiency_score:.3f}, savings=${expected_cost - actual_cost:.2f}"
            )
            
            return efficiency_score
            
        except Exception as e:
            logger.error(f"Error processing cost efficiency feedback: {e}")
            return 0.0
    
    def _add_feedback_event(self, event: FeedbackEvent):
        """Add feedback event to the processing buffer."""
        
        self.feedback_buffer.append(event)
        
        # Maintain buffer size
        if len(self.feedback_buffer) > self.max_buffer_size:
            self.feedback_buffer.pop(0)
        
        # Update processing statistics
        self.processing_stats['total_events'] += 1
        
        if event.impact_score > 0.3:
            self.processing_stats['positive_feedback'] += 1
        elif event.impact_score < -0.3:
            self.processing_stats['negative_feedback'] += 1
        else:
            self.processing_stats['neutral_feedback'] += 1
        
        # Update average impact score
        total_events = self.processing_stats['total_events']
        old_avg = self.processing_stats['avg_impact_score']
        self.processing_stats['avg_impact_score'] = (
            (old_avg * (total_events - 1) + event.impact_score) / total_events
        )
        
        self.processing_stats['last_processed'] = datetime.now()
    
    def get_feedback_summary(self, days: int = 7) -> Dict[str, Any]:
        """
        Get summary of recent feedback processing.
        
        Args:
            days: Number of days to summarize
        
        Returns:
            Feedback summary
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            recent_events = [
                event for event in self.feedback_buffer 
                if event.timestamp > cutoff_date
            ]
            
            if not recent_events:
                return {'message': 'No recent feedback events'}
            
            # Categorize by feedback type
            type_counts = {}
            type_scores = {}
            
            for event in recent_events:
                feedback_type = event.feedback_type.value
                
                if feedback_type not in type_counts:
                    type_counts[feedback_type] = 0
                    type_scores[feedback_type] = []
                
                type_counts[feedback_type] += 1
                type_scores[feedback_type].append(event.impact_score)
            
            # Calculate averages
            type_averages = {
                feedback_type: sum(scores) / len(scores) if scores else 0
                for feedback_type, scores in type_scores.items()
            }
            
            # Overall statistics
            total_impact = sum(event.impact_score for event in recent_events)
            avg_impact = total_impact / len(recent_events)
            
            positive_events = sum(1 for event in recent_events if event.impact_score > 0)
            negative_events = sum(1 for event in recent_events if event.impact_score < 0)
            
            summary = {
                'period_days': days,
                'total_events': len(recent_events),
                'average_impact_score': avg_impact,
                'positive_events': positive_events,
                'negative_events': negative_events,
                'positive_ratio': positive_events / len(recent_events),
                'feedback_by_type': {
                    'counts': type_counts,
                    'average_scores': type_averages
                },
                'top_impact_events': self._get_top_impact_events(recent_events, 5),
                'learning_signals': self._extract_learning_signals(recent_events)
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating feedback summary: {e}")
            return {'error': str(e)}
    
    def _get_top_impact_events(
        self, 
        events: List[FeedbackEvent], 
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Get the top impact events from a list."""
        
        sorted_events = sorted(events, key=lambda e: abs(e.impact_score), reverse=True)
        
        return [
            {
                'event_id': event.event_id,
                'feedback_type': event.feedback_type.value,
                'impact_score': event.impact_score,
                'timestamp': event.timestamp.isoformat(),
                'source': event.source
            }
            for event in sorted_events[:top_k]
        ]
    
    def _extract_learning_signals(self, events: List[FeedbackEvent]) -> List[str]:
        """Extract key learning signals from feedback events."""
        
        signals = []
        
        # Analyze conversion events
        conversion_events = [e for e in events if e.feedback_type == FeedbackType.CONVERSION_EVENT]
        if conversion_events:
            avg_conversion_score = sum(e.impact_score for e in conversion_events) / len(conversion_events)
            if avg_conversion_score > 0.5:
                signals.append("Conversion strategies are performing well - scale successful approaches")
            elif avg_conversion_score < 0:
                signals.append("Conversion performance is declining - review and optimize campaigns")
        
        # Analyze engagement events
        engagement_events = [e for e in events if e.feedback_type == FeedbackType.CONTENT_ENGAGEMENT]
        if engagement_events:
            avg_engagement_score = sum(e.impact_score for e in engagement_events) / len(engagement_events)
            if avg_engagement_score > 0.3:
                signals.append("Content engagement is strong - consider creating similar content")
            elif avg_engagement_score < 0:
                signals.append("Content engagement is low - review content quality and targeting")
        
        # Analyze cost efficiency
        cost_events = [e for e in events if e.feedback_type == FeedbackType.COST_EFFICIENCY]
        if cost_events:
            avg_cost_score = sum(e.impact_score for e in cost_events) / len(cost_events)
            if avg_cost_score > 0.2:
                signals.append("Cost optimization is working well - continue efficiency improvements")
            elif avg_cost_score < 0:
                signals.append("Cost efficiency is declining - review budget allocation and bidding")
        
        return signals
    
    def process_batch_feedback(self, feedback_batch: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Process a batch of feedback events efficiently.
        
        Args:
            feedback_batch: List of feedback data dictionaries
        
        Returns:
            Batch processing results
        """
        try:
            results = {
                'processed_count': 0,
                'total_reward': 0.0,
                'error_count': 0,
                'processing_time': datetime.now()
            }
            
            for feedback_data in feedback_batch:
                try:
                    feedback_type = feedback_data.get('type')
                    reward = 0.0
                    
                    if feedback_type == 'conversion':
                        reward = self.process_conversion_feedback(
                            feedback_data.get('opportunity_id'),
                            feedback_data.get('content_id'),
                            feedback_data.get('campaign_id'),
                            feedback_data.get('data', {})
                        )
                    elif feedback_type == 'engagement':
                        reward = self.process_engagement_feedback(
                            feedback_data.get('content_id'),
                            feedback_data.get('data', {})
                        )
                    elif feedback_type == 'campaign':
                        reward = self.process_campaign_feedback(
                            feedback_data.get('campaign_id'),
                            feedback_data.get('data', {})
                        )
                    elif feedback_type == 'cost_efficiency':
                        reward = self.process_cost_efficiency_feedback(
                            feedback_data.get('action_id'),
                            feedback_data.get('data', {})
                        )
                    
                    results['processed_count'] += 1
                    results['total_reward'] += reward
                    
                except Exception as e:
                    logger.error(f"Error processing feedback item: {e}")
                    results['error_count'] += 1
            
            results['average_reward'] = (
                results['total_reward'] / results['processed_count'] 
                if results['processed_count'] > 0 else 0
            )
            
            logger.info(
                f"Processed batch of {results['processed_count']} feedback events, "
                f"average reward: {results['average_reward']:.3f}"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Error processing feedback batch: {e}")
            return {'error': str(e)}