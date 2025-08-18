#!/usr/bin/env python3
"""
Enhanced Autonomous Orchestrator with integrated logging, monitoring, and compliance.

This module extends the base orchestrator with:
1. Comprehensive logging and audit trails
2. Advanced system monitoring and health checks
3. Integrated compliance checking
4. Performance optimization recommendations
5. Enhanced error handling and recovery
"""

import asyncio
import time
import traceback
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import asdict
import logging

from .orchestrator import AutonomousOrchestrator
from .system_monitor import SystemMonitor
from ..shared.config import Config
from ..shared.logging_config import LoggingManager, AuditLogger, PerformanceLogger
from ..shared.compliance_manager import ComplianceManager
from ..shared.database import Database


class EnhancedAutonomousOrchestrator(AutonomousOrchestrator):
    """Enhanced orchestrator with monitoring, logging, and compliance integration."""
    
    def __init__(self, config: Config):
        # Initialize logging first
        self.logging_manager = LoggingManager({
            'log_level': config.system.log_level,
            'log_dir': 'logs'
        })
        
        # Get specialized loggers
        self.audit_logger = self.logging_manager.get_audit_logger()
        self.performance_logger = self.logging_manager.get_performance_logger()
        self.logger = self.logging_manager.get_logger('autonomous_business.enhanced_orchestrator')
        
        # Initialize compliance manager
        self.compliance_manager = ComplianceManager(
            config=asdict(config.compliance),
            audit_logger=self.audit_logger
        )
        
        # Initialize advanced system monitor
        self.system_monitor = SystemMonitor(
            monitoring_interval=getattr(config.system, 'monitoring_interval', 60)
        )
        
        # Initialize parent orchestrator
        super().__init__(config)
        
        # Enhanced state tracking
        self.enhanced_state = {
            'total_compliance_checks': 0,
            'compliance_failures': 0,
            'performance_optimizations': 0,
            'system_alerts_generated': 0,
            'auto_recovery_attempts': 0
        }
        
        self.logger.info("Enhanced Autonomous Orchestrator initialized")
        
        # Register orchestrator components with monitor
        self._register_monitoring_components()
    
    def _register_monitoring_components(self) -> None:
        """Register all components with the system monitor."""
        components = [
            'opportunity_finder',
            'content_generator', 
            'marketing_optimizer',
            'analytics_engine',
            'plugin_manager'
        ]
        
        for component in components:
            self.system_monitor.register_component(
                component,
                self._create_component_health_check(component)
            )
    
    def _create_component_health_check(self, component_name: str):
        """Create a health check function for a component."""
        async def health_check():
            try:
                # Basic health check - could be enhanced per component
                start_time = time.time()
                
                # Simulate component status check
                if hasattr(self, component_name):
                    component = getattr(self, component_name)
                    if component:
                        response_time = (time.time() - start_time) * 1000
                        return {
                            "status": "healthy",
                            "performance_score": max(50, 100 - (response_time / 10))
                        }
                
                return {"status": "unknown", "performance_score": 50.0}
                
            except Exception as e:
                self.logger.error(f"Health check failed for {component_name}: {e}")
                return {"status": "critical", "performance_score": 0.0}
        
        return health_check
    
    async def initialize_system(self) -> Dict[str, Any]:
        """Enhanced system initialization with monitoring and compliance."""
        self.logger.info("Starting enhanced system initialization")
        
        # Log initialization start
        self.audit_logger.log_system_event(
            event="system_initialization_start",
            component="orchestrator",
            details={"timestamp": datetime.now().isoformat()}
        )
        
        start_time = time.time()
        
        try:
            # Start system monitoring
            await self.system_monitor.start_monitoring()
            
            # Run parent initialization
            init_result = await super().initialize_system()
            
            # Log performance metrics
            initialization_time = time.time() - start_time
            self.performance_logger.log_execution_time(
                component="orchestrator",
                operation="system_initialization",
                execution_time=initialization_time
            )
            
            # Log successful initialization
            self.audit_logger.log_system_event(
                event="system_initialization_complete",
                component="orchestrator",
                details={
                    "initialization_time_seconds": initialization_time,
                    "components_initialized": init_result.get('initialized_components', []),
                    "success": init_result.get('success', False)
                }
            )
            
            if init_result.get('success', False):
                self.logger.info(f"Enhanced system initialization completed in {initialization_time:.2f}s")
            else:
                self.logger.error("Enhanced system initialization failed")
            
            return init_result
            
        except Exception as e:
            # Log initialization failure
            self.audit_logger.log_security_event(
                event_type="system_initialization_failure",
                severity="high",
                details={
                    "error": str(e),
                    "initialization_time_seconds": time.time() - start_time
                }
            )
            
            self.logger.error(f"Enhanced system initialization failed: {e}")
            traceback.print_exc()
            
            return {
                'success': False,
                'error': str(e),
                'initialization_time': time.time() - start_time
            }
    
    async def run_autonomous_cycle(self, cycle_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Enhanced autonomous cycle with compliance checking and monitoring."""
        cycle_start_time = time.time()
        cycle_number = getattr(self, 'cycle_count', 0) + 1
        
        self.logger.info(f"Starting enhanced autonomous cycle #{cycle_number}")
        
        # Log cycle start
        self.audit_logger.log_action(
            action="autonomous_cycle_start",
            component="orchestrator",
            details={
                "cycle_number": cycle_number,
                "cycle_config": cycle_config or {}
            }
        )
        
        try:
            # Get system status before cycle
            pre_cycle_status = self.system_monitor.get_current_status()
            
            # Run the autonomous cycle with enhanced monitoring
            cycle_result = await self._run_enhanced_cycle(cycle_config or {})
            
            # Get system status after cycle
            post_cycle_status = self.system_monitor.get_current_status()
            
            # Calculate cycle duration
            cycle_duration = time.time() - cycle_start_time
            
            # Log performance metrics
            self.performance_logger.log_execution_time(
                component="orchestrator",
                operation="autonomous_cycle",
                execution_time=cycle_duration,
                metadata={
                    "cycle_number": cycle_number,
                    "opportunities_processed": cycle_result.get('opportunities_processed', 0),
                    "content_created": cycle_result.get('content_created', 0)
                }
            )
            
            # Log business metrics
            revenue_generated = cycle_result.get('estimated_revenue', 0)
            if revenue_generated > 0:
                self.performance_logger.log_business_metric(
                    metric_name="cycle_revenue",
                    value=revenue_generated,
                    component="orchestrator",
                    metadata={"cycle_number": cycle_number}
                )
            
            # Compile enhanced result
            enhanced_result = {
                **cycle_result,
                'cycle_number': cycle_number,
                'cycle_duration': cycle_duration,
                'pre_cycle_health': pre_cycle_status['overall_health'],
                'post_cycle_health': post_cycle_status['overall_health'],
                'compliance_checks': self.enhanced_state['total_compliance_checks'],
                'performance_optimizations': self.enhanced_state['performance_optimizations']
            }
            
            # Log successful cycle completion
            self.audit_logger.log_action(
                action="autonomous_cycle_complete",
                component="orchestrator",
                details={
                    "cycle_number": cycle_number,
                    "cycle_duration": cycle_duration,
                    "success": cycle_result.get('success', True),
                    "revenue_generated": revenue_generated
                }
            )
            
            self.logger.info(f"Enhanced autonomous cycle #{cycle_number} completed in {cycle_duration:.2f}s")
            
            return enhanced_result
            
        except Exception as e:
            cycle_duration = time.time() - cycle_start_time
            
            # Log cycle failure
            self.audit_logger.log_security_event(
                event_type="autonomous_cycle_failure",
                severity="high",
                details={
                    "cycle_number": cycle_number,
                    "cycle_duration": cycle_duration,
                    "error": str(e)
                }
            )
            
            self.logger.error(f"Enhanced autonomous cycle #{cycle_number} failed: {e}")
            
            # Attempt auto-recovery
            recovery_result = await self._attempt_auto_recovery(e)
            
            return {
                'success': False,
                'error': str(e),
                'cycle_number': cycle_number,
                'cycle_duration': cycle_duration,
                'recovery_attempted': recovery_result['attempted'],
                'recovery_successful': recovery_result['successful']
            }
    
    async def _run_enhanced_cycle(self, cycle_config: Dict[str, Any]) -> Dict[str, Any]:
        """Run an enhanced autonomous cycle with compliance and monitoring."""
        results = {
            'opportunities_processed': 0,
            'content_created': 0,
            'campaigns_launched': 0,
            'compliance_checks_passed': 0,
            'estimated_revenue': 0.0,
            'success': True
        }
        
        try:
            # 1. Opportunity Discovery with monitoring
            self.logger.info("Enhanced cycle: Discovering opportunities")
            opportunities = await self._monitored_operation(
                self.opportunity_finder.find_opportunities,
                "opportunity_discovery",
                cycle_config
            )
            results['opportunities_processed'] = len(opportunities)
            
            # 2. Content Generation with compliance checking
            self.logger.info("Enhanced cycle: Generating content")
            for opportunity in opportunities[:cycle_config.get('opportunity_limit', 10)]:
                content_result = await self._generate_compliant_content(opportunity)
                if content_result['success']:
                    results['content_created'] += 1
                    results['estimated_revenue'] += content_result.get('estimated_revenue', 0)
            
            # 3. Marketing Optimization with monitoring
            if results['content_created'] > 0:
                self.logger.info("Enhanced cycle: Optimizing marketing")
                marketing_result = await self._monitored_operation(
                    self._launch_marketing_campaigns,
                    "marketing_optimization",
                    {'budget': cycle_config.get('marketing_budget', 50.0)}
                )
                results['campaigns_launched'] = marketing_result.get('campaigns_launched', 0)
            
            # 4. Analytics and Learning
            self.logger.info("Enhanced cycle: Updating analytics")
            await self._monitored_operation(
                self.analytics_engine.update_performance_metrics,
                "analytics_update",
                {}
            )
            
            return results
            
        except Exception as e:
            self.logger.error(f"Enhanced cycle execution failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            return results
    
    async def _monitored_operation(self, operation, operation_name: str, 
                                 params: Dict[str, Any]) -> Any:
        """Execute an operation with performance monitoring."""
        start_time = time.time()
        
        try:
            # Execute operation
            if asyncio.iscoroutinefunction(operation):
                result = await operation(**params)
            else:
                result = operation(**params)
            
            # Log execution time
            execution_time = time.time() - start_time
            self.performance_logger.log_execution_time(
                component="orchestrator",
                operation=operation_name,
                execution_time=execution_time
            )
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # Log operation failure
            self.audit_logger.log_security_event(
                event_type="operation_failure",
                severity="medium",
                details={
                    "operation": operation_name,
                    "execution_time": execution_time,
                    "error": str(e)
                }
            )
            
            raise e
    
    async def _generate_compliant_content(self, opportunity) -> Dict[str, Any]:
        """Generate content with integrated compliance checking."""
        try:
            # Generate content
            content_result = await self.content_generator.generate_content(
                opportunity=opportunity,
                content_type="blog_post"
            )
            
            if not content_result.get('success', False):
                return content_result
            
            content = content_result['content']
            
            # Run compliance check
            compliance_result = self.compliance_manager.run_full_compliance_check(
                content=content.content,
                metadata={
                    'content_type': content.content_type,
                    'opportunity_id': opportunity.id
                }
            )
            
            self.enhanced_state['total_compliance_checks'] += 1
            
            # Handle compliance results
            if compliance_result['overall_status'] == 'fail':
                self.enhanced_state['compliance_failures'] += 1
                
                # Log compliance failure
                self.audit_logger.log_compliance_check(
                    check_type="content_compliance",
                    result=False,
                    details={
                        'content_id': content.id,
                        'failures': compliance_result['failures']
                    }
                )
                
                # Attempt auto-fix if enabled
                if self.config.compliance.auto_compliance_fixes:
                    fixed_content = self.compliance_manager.auto_fix_compliance_issues(
                        content.content,
                        compliance_result
                    )
                    
                    if fixed_content != content.content:
                        content.content = fixed_content
                        self.audit_logger.log_action(
                            action="auto_fix_compliance",
                            component="compliance",
                            details={'content_id': content.id}
                        )
                
            else:
                # Log compliance success
                self.audit_logger.log_compliance_check(
                    check_type="content_compliance",
                    result=True,
                    details={'content_id': content.id}
                )
            
            # Save content to database
            self.database.save_content(content)
            
            return {
                'success': True,
                'content': content,
                'compliance_status': compliance_result['overall_status'],
                'estimated_revenue': opportunity.estimated_revenue
            }
            
        except Exception as e:
            self.logger.error(f"Compliant content generation failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _launch_marketing_campaigns(self, budget: float) -> Dict[str, Any]:
        """Launch marketing campaigns with monitoring."""
        try:
            # Get recent content for marketing
            recent_content = self.database.get_recent_content(limit=5)
            
            campaigns_launched = 0
            for content in recent_content:
                campaign_result = await self.marketing_optimizer.create_campaign(
                    content=content,
                    budget=budget / len(recent_content)
                )
                
                if campaign_result.get('success', False):
                    campaigns_launched += 1
            
            return {'campaigns_launched': campaigns_launched}
            
        except Exception as e:
            self.logger.error(f"Marketing campaign launch failed: {e}")
            return {'campaigns_launched': 0, 'error': str(e)}
    
    async def _attempt_auto_recovery(self, error: Exception) -> Dict[str, Any]:
        """Attempt automatic recovery from system errors."""
        self.enhanced_state['auto_recovery_attempts'] += 1
        
        self.logger.info(f"Attempting auto-recovery from error: {error}")
        
        recovery_actions = []
        
        try:
            # Check system health
            system_status = self.system_monitor.get_current_status()
            
            # Basic recovery actions
            if system_status['system_metrics']['memory_percent'] > 90:
                # Memory cleanup attempt
                import gc
                gc.collect()
                recovery_actions.append("memory_cleanup")
            
            # Component restart attempt
            if "connection" in str(error).lower():
                recovery_actions.append("connection_reset")
                # Could implement component reconnection logic here
            
            # Log recovery attempt
            self.audit_logger.log_action(
                action="auto_recovery_attempt",
                component="orchestrator",
                details={
                    "error": str(error),
                    "recovery_actions": recovery_actions
                }
            )
            
            return {
                'attempted': True,
                'successful': len(recovery_actions) > 0,
                'actions_taken': recovery_actions
            }
            
        except Exception as recovery_error:
            self.logger.error(f"Auto-recovery failed: {recovery_error}")
            return {
                'attempted': True,
                'successful': False,
                'error': str(recovery_error)
            }
    
    async def get_enhanced_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status with monitoring and compliance data."""
        base_status = self.get_system_status()
        monitor_status = self.system_monitor.get_current_status()
        compliance_report = self.compliance_manager.generate_compliance_report(days_back=7)
        
        return {
            **base_status,
            'monitoring': {
                'is_monitoring': monitor_status['is_monitoring'],
                'overall_health': monitor_status['overall_health'],
                'active_alerts': monitor_status['active_alerts'],
                'system_metrics': monitor_status['system_metrics']
            },
            'compliance': {
                'total_checks': self.enhanced_state['total_compliance_checks'],
                'failure_rate': (self.enhanced_state['compliance_failures'] / 
                               max(1, self.enhanced_state['total_compliance_checks']) * 100),
                'weekly_compliance_rate': compliance_report.get('overall_compliance_rate', 100),
                'common_issues': compliance_report.get('most_common_issues', [])
            },
            'enhanced_metrics': self.enhanced_state,
            'performance_report': self.system_monitor.get_performance_report(hours=24)
        }
    
    async def stop_system(self) -> Dict[str, Any]:
        """Enhanced system shutdown with proper cleanup."""
        self.logger.info("Starting enhanced system shutdown")
        
        try:
            # Stop monitoring
            await self.system_monitor.stop_monitoring()
            
            # Run parent shutdown
            stop_result = await super().stop_system()
            
            # Shutdown logging
            self.logging_manager.shutdown()
            
            # Log shutdown
            self.audit_logger.log_system_event(
                event="system_shutdown_complete",
                component="orchestrator",
                details={"final_uptime": stop_result.get('final_uptime_seconds', 0)}
            )
            
            self.logger.info("Enhanced system shutdown completed")
            
            return stop_result
            
        except Exception as e:
            self.logger.error(f"Enhanced system shutdown failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }


# Example usage
if __name__ == "__main__":
    async def test_enhanced_orchestrator():
        from ..shared.config import Config
        
        # Load configuration
        config = Config()
        
        # Initialize enhanced orchestrator
        orchestrator = EnhancedAutonomousOrchestrator(config)
        
        # Initialize system
        init_result = await orchestrator.initialize_system()
        print(f"Initialization: {init_result['success']}")
        
        # Get enhanced status
        status = await orchestrator.get_enhanced_system_status()
        print(f"System Health: {status['monitoring']['overall_health']:.1f}%")
        print(f"Compliance Rate: {status['compliance']['weekly_compliance_rate']:.1f}%")
        
        # Run a cycle
        cycle_result = await orchestrator.run_autonomous_cycle({'opportunity_limit': 3})
        print(f"Cycle completed: {cycle_result['success']}")
        
        # Stop system
        await orchestrator.stop_system()
        print("Enhanced orchestrator test completed")
    
    # Run test
    asyncio.run(test_enhanced_orchestrator())