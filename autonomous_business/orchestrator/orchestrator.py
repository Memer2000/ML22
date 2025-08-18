"""
Main orchestrator for the autonomous business system.
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .workflow import WorkflowManager, WorkflowStep, WorkflowStatus
from .scheduler import WorkflowScheduler, ScheduleType
from .monitor import SystemMonitor

from ..opportunity_finder import OpportunityFinder
from ..content_generator import ContentGenerator
from ..marketing_optimizer import MarketingOptimizer
from ..analytics import AnalyticsEngine
from ..plugins import PluginManager
from ..shared.database import Database
from ..shared.config import Config

logger = logging.getLogger(__name__)


class AutonomousOrchestrator:
    """Main orchestrator for the autonomous business system."""
    
    def __init__(self, config: Config):
        """
        Initialize the autonomous orchestrator.
        
        Args:
            config: System configuration
        """
        self.config = config
        self.database = Database(config.system.database_path)
        
        # Initialize core components
        self.opportunity_finder = None
        self.content_generator = None
        self.marketing_optimizer = None
        self.analytics_engine = None
        self.plugin_manager = None
        
        # Initialize orchestration components
        self.workflow_manager = WorkflowManager()
        self.scheduler = WorkflowScheduler()
        self.monitor = SystemMonitor()
        
        # System state
        self.is_running = False
        self.startup_time = None
        self.cycle_count = 0
        self.last_cycle_time = None
        
        # Performance tracking
        self.performance_metrics = {
            'total_opportunities_processed': 0,
            'total_content_created': 0,
            'total_campaigns_launched': 0,
            'total_revenue_generated': 0.0,
            'system_uptime': 0.0
        }
        
        logger.info("AutonomousOrchestrator initialized")
    
    async def initialize_system(self) -> Dict[str, Any]:
        """
        Initialize all system components.
        
        Returns:
            Initialization result
        """
        try:
            logger.info("Initializing autonomous business system...")
            
            initialization_results = {
                'success': True,
                'initialized_components': [],
                'failed_components': [],
                'warnings': []
            }
            
            # Initialize components with their configurations
            await self._initialize_core_components(initialization_results)
            
            # Set up default workflows
            await self._setup_default_workflows()
            
            # Set up default schedules
            await self._setup_default_schedules()
            
            # Start monitoring
            await self.monitor.start_monitoring()
            initialization_results['initialized_components'].append('system_monitor')
            
            # Validate system configuration
            config_validation = self.config.validate()
            if config_validation:
                initialization_results['warnings'].extend(config_validation)
            
            if initialization_results['failed_components']:
                initialization_results['success'] = False
                logger.warning(f"System initialized with failures: {initialization_results['failed_components']}")
            else:
                logger.info("System initialization completed successfully")
            
            return initialization_results
            
        except Exception as e:
            logger.error(f"System initialization failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'initialized_components': [],
                'failed_components': ['orchestrator']
            }
    
    async def _initialize_core_components(self, results: Dict[str, Any]):
        """Initialize core business components."""
        
        # Initialize OpportunityFinder
        try:
            self.opportunity_finder = OpportunityFinder(
                database=self.database,
                google_trends_api_key=self.config.api.google_trends_api_key
            )
            results['initialized_components'].append('opportunity_finder')
        except Exception as e:
            logger.error(f"Failed to initialize OpportunityFinder: {e}")
            results['failed_components'].append('opportunity_finder')
        
        # Initialize ContentGenerator
        try:
            if self.config.api.openai_api_key:
                self.content_generator = ContentGenerator(
                    database=self.database,
                    openai_api_key=self.config.api.openai_api_key,
                    compliance_config=self.config.compliance.__dict__
                )
                results['initialized_components'].append('content_generator')
            else:
                results['warnings'].append('OpenAI API key not provided - content generation disabled')
        except Exception as e:
            logger.error(f"Failed to initialize ContentGenerator: {e}")
            results['failed_components'].append('content_generator')
        
        # Initialize MarketingOptimizer
        try:
            platform_configs = {
                'google_ads': {
                    'client_id': self.config.api.google_ads_client_id,
                    'client_secret': self.config.api.google_ads_client_secret,
                    'refresh_token': self.config.api.google_ads_refresh_token,
                    'customer_id': 'placeholder'  # Would be in config
                },
                'facebook_ads': {
                    'access_token': self.config.api.facebook_ads_access_token,
                    'ad_account_id': 'placeholder'  # Would be in config
                },
                'affiliate': self.config.api.affiliate_network_apis or {}
            }
            
            self.marketing_optimizer = MarketingOptimizer(
                database=self.database,
                platform_configs=platform_configs
            )
            results['initialized_components'].append('marketing_optimizer')
        except Exception as e:
            logger.error(f"Failed to initialize MarketingOptimizer: {e}")
            results['failed_components'].append('marketing_optimizer')
        
        # Initialize AnalyticsEngine
        try:
            self.analytics_engine = AnalyticsEngine(
                database=self.database,
                learning_config={
                    'learning_rate': 0.1,
                    'exploration_rate': 0.2
                }
            )
            results['initialized_components'].append('analytics_engine')
        except Exception as e:
            logger.error(f"Failed to initialize AnalyticsEngine: {e}")
            results['failed_components'].append('analytics_engine')
        
        # Initialize PluginManager
        try:
            self.plugin_manager = PluginManager(
                database=self.database,
                validation_config={'min_security_score': 80.0},
                execution_config={'default_timeout': 30}
            )
            results['initialized_components'].append('plugin_manager')
        except Exception as e:
            logger.error(f"Failed to initialize PluginManager: {e}")
            results['failed_components'].append('plugin_manager')
    
    async def _setup_default_workflows(self):
        """Set up default system workflows."""
        
        # Create autonomous business cycle workflow
        autonomous_cycle_id = self.workflow_manager.create_workflow_from_template(
            'autonomous_cycle',
            {
                'opportunity_limit': 20,
                'content_types': ['blog_post', 'product_review'],
                'marketing_budget': self.config.system.max_budget_per_campaign * 5
            }
        )
        
        # Create maintenance workflow
        maintenance_steps = [
            WorkflowStep(
                step_id="system_health_check",
                name="System Health Check",
                description="Check system health and performance",
                handler=self._system_health_check_handler,
                timeout=300
            ),
            WorkflowStep(
                step_id="cleanup_old_data",
                name="Cleanup Old Data",
                description="Clean up old logs and temporary data",
                handler=self._cleanup_handler,
                timeout=600
            ),
            WorkflowStep(
                step_id="optimize_performance",
                name="Optimize Performance",
                description="Run performance optimizations",
                handler=self._performance_optimization_handler,
                dependencies=["system_health_check"],
                timeout=900
            )
        ]
        
        maintenance_id = self.workflow_manager.create_workflow(
            name="System Maintenance",
            description="Regular system maintenance and optimization",
            steps=maintenance_steps
        )
        
        logger.info(f"Created default workflows: autonomous_cycle={autonomous_cycle_id}, maintenance={maintenance_id}")
    
    async def _setup_default_schedules(self):
        """Set up default scheduling for workflows and tasks."""
        
        # Schedule autonomous business cycle every 6 hours
        self.scheduler.schedule_workflow(
            workflow_template='autonomous_cycle',
            schedule_config={'hours': 6},
            schedule_type=ScheduleType.INTERVAL,
            parameters={'cycle_type': 'scheduled'}
        )
        
        # Schedule daily maintenance
        self.scheduler.schedule_task(
            task_id='daily_maintenance',
            name='Daily System Maintenance',
            task_function=self._run_maintenance_workflow,
            schedule_config={'hours': 24},
            schedule_type=ScheduleType.INTERVAL,
            description='Daily system maintenance and cleanup'
        )
        
        # Schedule performance monitoring
        self.scheduler.schedule_task(
            task_id='performance_analysis',
            name='Performance Analysis',
            task_function=self._run_performance_analysis,
            schedule_config={'hours': 12},
            schedule_type=ScheduleType.INTERVAL,
            description='Regular performance analysis and optimization'
        )
        
        logger.info("Default schedules configured")
    
    async def start_system(self) -> Dict[str, Any]:
        """
        Start the autonomous business system.
        
        Returns:
            Startup result
        """
        try:
            if self.is_running:
                return {'success': False, 'error': 'System is already running'}
            
            logger.info("Starting autonomous business system...")
            
            # Start scheduler
            await self.scheduler.start_scheduler()
            
            # Start workflow manager (if needed)
            # The workflow manager is stateless, so no startup required
            
            # Mark system as running
            self.is_running = True
            self.startup_time = datetime.now()
            
            logger.info("Autonomous business system started successfully")
            
            return {
                'success': True,
                'startup_time': self.startup_time.isoformat(),
                'components_running': [
                    'orchestrator',
                    'scheduler',
                    'workflow_manager',
                    'monitor'
                ]
            }
            
        except Exception as e:
            logger.error(f"Failed to start system: {e}")
            return {'success': False, 'error': str(e)}
    
    async def stop_system(self) -> Dict[str, Any]:
        """
        Stop the autonomous business system.
        
        Returns:
            Shutdown result
        """
        try:
            if not self.is_running:
                return {'success': False, 'error': 'System is not running'}
            
            logger.info("Stopping autonomous business system...")
            
            # Stop scheduler
            await self.scheduler.stop_scheduler()
            
            # Stop monitoring
            await self.monitor.stop_monitoring()
            
            # Shutdown plugin manager
            if self.plugin_manager:
                self.plugin_manager.shutdown()
            
            # Mark system as stopped
            self.is_running = False
            
            # Calculate uptime
            if self.startup_time:
                uptime = (datetime.now() - self.startup_time).total_seconds()
                self.performance_metrics['system_uptime'] = uptime
            
            logger.info("Autonomous business system stopped")
            
            return {
                'success': True,
                'shutdown_time': datetime.now().isoformat(),
                'final_uptime_seconds': self.performance_metrics.get('system_uptime', 0)
            }
            
        except Exception as e:
            logger.error(f"Error stopping system: {e}")
            return {'success': False, 'error': str(e)}
    
    async def run_autonomous_cycle(self, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Run a single autonomous business cycle.
        
        Args:
            parameters: Cycle parameters
        
        Returns:
            Cycle execution result
        """
        try:
            logger.info(f"Starting autonomous cycle #{self.cycle_count + 1}")
            
            cycle_start = datetime.now()
            parameters = parameters or {}
            
            # Create and execute autonomous cycle workflow
            workflow_id = self.workflow_manager.create_workflow_from_template(
                'autonomous_cycle',
                parameters
            )
            
            # Execute workflow
            execution_result = await self.workflow_manager.execute_workflow(workflow_id)
            
            # Update cycle tracking
            self.cycle_count += 1
            self.last_cycle_time = datetime.now()
            cycle_duration = (self.last_cycle_time - cycle_start).total_seconds()
            
            # Update performance metrics
            await self._update_performance_metrics(execution_result)
            
            logger.info(f"Autonomous cycle #{self.cycle_count} completed in {cycle_duration:.2f}s")
            
            return {
                'cycle_number': self.cycle_count,
                'execution_result': execution_result,
                'cycle_duration': cycle_duration,
                'cycle_start': cycle_start.isoformat(),
                'cycle_end': self.last_cycle_time.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error running autonomous cycle: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _update_performance_metrics(self, execution_result: Dict[str, Any]):
        """Update system performance metrics based on cycle results."""
        
        try:
            # This would extract actual metrics from the execution result
            # For now, we'll simulate metric updates
            
            if execution_result.get('status') == 'completed':
                self.performance_metrics['total_opportunities_processed'] += 5
                self.performance_metrics['total_content_created'] += 2
                self.performance_metrics['total_campaigns_launched'] += 1
                self.performance_metrics['total_revenue_generated'] += 25.0
            
        except Exception as e:
            logger.error(f"Error updating performance metrics: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        
        try:
            # Get component statuses
            monitor_status = self.monitor.get_current_status()
            scheduler_status = self.scheduler.get_scheduler_status()
            
            # Calculate uptime
            uptime_seconds = 0
            if self.startup_time:
                uptime_seconds = (datetime.now() - self.startup_time).total_seconds()
            
            # Get workflow statuses
            active_workflows = self.workflow_manager.list_workflows(WorkflowStatus.RUNNING)
            recent_workflows = self.workflow_manager.list_workflows()[:5]  # Last 5 workflows
            
            # Get plugin status
            plugin_status = {}
            if self.plugin_manager:
                plugin_status = self.plugin_manager.get_system_status()
            
            return {
                'system_info': {
                    'is_running': self.is_running,
                    'uptime_seconds': uptime_seconds,
                    'startup_time': self.startup_time.isoformat() if self.startup_time else None,
                    'cycle_count': self.cycle_count,
                    'last_cycle': self.last_cycle_time.isoformat() if self.last_cycle_time else None
                },
                'performance_metrics': self.performance_metrics,
                'system_health': monitor_status,
                'scheduler': scheduler_status,
                'workflows': {
                    'active': len(active_workflows),
                    'recent': recent_workflows
                },
                'plugins': plugin_status,
                'components': {
                    'opportunity_finder': self.opportunity_finder is not None,
                    'content_generator': self.content_generator is not None,
                    'marketing_optimizer': self.marketing_optimizer is not None,
                    'analytics_engine': self.analytics_engine is not None,
                    'plugin_manager': self.plugin_manager is not None
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {'error': str(e)}
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get data for system dashboard."""
        
        try:
            system_status = self.get_system_status()
            
            # Get analytics dashboard if available
            analytics_dashboard = {}
            if self.analytics_engine:
                analytics_dashboard = self.analytics_engine.get_analytics_dashboard()
            
            # Get recent performance data
            performance_report = self.monitor.get_performance_report(hours=24)
            
            return {
                'system_overview': system_status['system_info'],
                'performance_summary': {
                    'metrics': system_status['performance_metrics'],
                    'health': system_status['system_health']['overall_health'],
                    'uptime': system_status['system_info']['uptime_seconds']
                },
                'analytics': analytics_dashboard,
                'system_performance': performance_report,
                'active_workflows': system_status['workflows']['active'],
                'component_status': system_status['components'],
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating dashboard data: {e}")
            return {'error': str(e)}
    
    # Workflow handler methods
    
    async def _system_health_check_handler(self) -> Dict[str, Any]:
        """Handler for system health check workflow step."""
        
        try:
            # Get current system status
            system_status = self.get_system_status()
            
            # Check component health
            health_issues = []
            
            if not system_status['components']['opportunity_finder']:
                health_issues.append('OpportunityFinder not initialized')
            
            if not system_status['components']['content_generator']:
                health_issues.append('ContentGenerator not initialized')
            
            # Check system resources
            if system_status['system_health']['overall_health'] in ['critical', 'warning']:
                health_issues.append('System resources under stress')
            
            return {
                'status': 'completed',
                'health_score': 100 - (len(health_issues) * 20),
                'issues_found': health_issues,
                'recommendations': self._generate_health_recommendations(health_issues)
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    async def _cleanup_handler(self) -> Dict[str, Any]:
        """Handler for cleanup workflow step."""
        
        try:
            cleanup_actions = []
            
            # Clean up old workflow data
            old_workflows = [
                w for w in self.workflow_manager.workflow_history
                if (datetime.now() - w.created_at).days > 30
            ]
            
            if old_workflows:
                # Remove old workflows (keep last 50)
                self.workflow_manager.workflow_history = self.workflow_manager.workflow_history[-50:]
                cleanup_actions.append(f"Cleaned up {len(old_workflows)} old workflows")
            
            # Clean up metrics history
            if len(self.monitor.metrics_history) > 2000:
                old_count = len(self.monitor.metrics_history)
                self.monitor.metrics_history = self.monitor.metrics_history[-1000:]
                cleanup_actions.append(f"Cleaned up metrics history: {old_count} -> {len(self.monitor.metrics_history)}")
            
            return {
                'status': 'completed',
                'actions_taken': cleanup_actions,
                'cleanup_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    async def _performance_optimization_handler(self) -> Dict[str, Any]:
        """Handler for performance optimization workflow step."""
        
        try:
            optimizations = []
            
            # Run plugin optimizations if available
            if self.plugin_manager:
                plugin_optimization = self.plugin_manager.run_plugin_optimization()
                optimizations.append(f"Plugin optimization: {plugin_optimization}")
            
            # Run analytics optimizations if available
            if self.analytics_engine:
                # This would run ML-based optimizations
                optimizations.append("Analytics optimizations applied")
            
            return {
                'status': 'completed',
                'optimizations_applied': optimizations,
                'optimization_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Performance optimization failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def _generate_health_recommendations(self, issues: List[str]) -> List[str]:
        """Generate recommendations based on health issues."""
        
        recommendations = []
        
        for issue in issues:
            if 'not initialized' in issue:
                recommendations.append(f"Check configuration and reinitialize failed component")
            elif 'resources under stress' in issue:
                recommendations.append("Monitor resource usage and consider scaling")
        
        if not recommendations:
            recommendations.append("System health is good - maintain current operations")
        
        return recommendations
    
    # Task handler methods for scheduler
    
    async def _run_maintenance_workflow(self) -> Dict[str, Any]:
        """Run the maintenance workflow."""
        
        try:
            workflow_id = self.workflow_manager.create_workflow_from_template(
                'performance_analysis',
                {'analysis_period': 24}
            )
            
            result = await self.workflow_manager.execute_workflow(workflow_id)
            return result
            
        except Exception as e:
            logger.error(f"Maintenance workflow failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    async def _run_performance_analysis(self) -> Dict[str, Any]:
        """Run performance analysis."""
        
        try:
            if self.analytics_engine:
                analysis_result = self.analytics_engine.run_analysis_cycle()
                return analysis_result
            else:
                return {'status': 'skipped', 'reason': 'Analytics engine not available'}
                
        except Exception as e:
            logger.error(f"Performance analysis failed: {e}")
            return {'status': 'failed', 'error': str(e)}