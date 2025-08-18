"""
Main plugin manager that orchestrates plugin lifecycle and execution.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from .validator import PluginValidator, ValidationResult
from .registry import PluginRegistry, PluginInfo
from .executor import PluginExecutor
from ..shared.models import Plugin
from ..shared.database import Database

logger = logging.getLogger(__name__)


class PluginManager:
    """Main plugin manager for the autonomous business system."""
    
    def __init__(
        self, 
        database: Database,
        validation_config: Dict[str, Any] = None,
        execution_config: Dict[str, Any] = None
    ):
        """
        Initialize plugin manager.
        
        Args:
            database: Database instance
            validation_config: Configuration for plugin validation
            execution_config: Configuration for plugin execution
        """
        self.database = database
        
        # Initialize components
        validation_config = validation_config or {}
        self.validator = PluginValidator(
            min_security_score=validation_config.get('min_security_score', 80.0)
        )
        
        self.registry = PluginRegistry(
            database=database,
            registry_file=validation_config.get('registry_file', 'plugin_registry.json')
        )
        
        execution_config = execution_config or {}
        self.executor = PluginExecutor(
            default_timeout=execution_config.get('default_timeout', 30),
            max_concurrent_executions=execution_config.get('max_concurrent_executions', 3)
        )
        
        # Plugin manager settings
        self.auto_enable_validated_plugins = True
        self.max_plugin_failures = 5
        self.performance_monitoring_enabled = True
        
        logger.info("PluginManager initialized with all components")
    
    def install_plugin(
        self, 
        plugin_code: str,
        plugin_metadata: Dict[str, Any],
        auto_enable: bool = True
    ) -> Dict[str, Any]:
        """
        Install a new plugin into the system.
        
        Args:
            plugin_code: Plugin source code
            plugin_metadata: Plugin metadata
            auto_enable: Automatically enable plugin if validation passes
        
        Returns:
            Installation result
        """
        try:
            logger.info(f"Installing plugin '{plugin_metadata.get('name', 'unknown')}'")
            
            # Validate plugin
            validation_result = self.validator.validate_plugin(plugin_code, plugin_metadata)
            
            if not validation_result.is_valid:
                return {
                    'success': False,
                    'error': 'Plugin validation failed',
                    'validation_result': validation_result.__dict__,
                    'issues': validation_result.issues
                }
            
            # Create plugin object
            plugin = Plugin(
                name=plugin_metadata['name'],
                description=plugin_metadata.get('description', ''),
                version=plugin_metadata.get('version', '1.0.0'),
                enabled=False,  # Start disabled
                validated=True,
                code_hash=validation_result.code_hash,
                performance_score=0.0,
                metadata={
                    **plugin_metadata,
                    'plugin_code': plugin_code,
                    'installed_at': datetime.now().isoformat(),
                    'validation_date': validation_result.validated_at
                }
            )
            
            # Register plugin
            registration_success = self.registry.register_plugin(
                plugin, validation_result.__dict__
            )
            
            if not registration_success:
                return {
                    'success': False,
                    'error': 'Plugin registration failed'
                }
            
            # Auto-enable if requested and validation passed
            if auto_enable and self.auto_enable_validated_plugins:
                enable_result = self.enable_plugin(plugin.name)
                if not enable_result['success']:
                    logger.warning(f"Failed to auto-enable plugin '{plugin.name}': {enable_result.get('error')}")
            
            logger.info(f"Successfully installed plugin '{plugin.name}' version {plugin.version}")
            
            return {
                'success': True,
                'plugin_name': plugin.name,
                'plugin_version': plugin.version,
                'validation_result': validation_result.__dict__,
                'enabled': auto_enable and self.auto_enable_validated_plugins
            }
            
        except Exception as e:
            logger.error(f"Error installing plugin: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def uninstall_plugin(self, plugin_name: str) -> Dict[str, Any]:
        """
        Uninstall a plugin from the system.
        
        Args:
            plugin_name: Name of plugin to uninstall
        
        Returns:
            Uninstallation result
        """
        try:
            logger.info(f"Uninstalling plugin '{plugin_name}'")
            
            # Check if plugin exists
            plugin_info = self.registry.get_plugin(plugin_name)
            if not plugin_info:
                return {
                    'success': False,
                    'error': f"Plugin '{plugin_name}' not found"
                }
            
            # Disable plugin first if enabled
            if plugin_info.plugin.enabled:
                disable_result = self.disable_plugin(plugin_name)
                if not disable_result['success']:
                    logger.warning(f"Failed to disable plugin during uninstall: {disable_result.get('error')}")
            
            # Unregister plugin
            unregister_success = self.registry.unregister_plugin(plugin_name)
            
            if not unregister_success:
                return {
                    'success': False,
                    'error': 'Failed to unregister plugin'
                }
            
            logger.info(f"Successfully uninstalled plugin '{plugin_name}'")
            
            return {
                'success': True,
                'plugin_name': plugin_name
            }
            
        except Exception as e:
            logger.error(f"Error uninstalling plugin '{plugin_name}': {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def enable_plugin(self, plugin_name: str) -> Dict[str, Any]:
        """
        Enable a plugin for execution.
        
        Args:
            plugin_name: Name of plugin to enable
        
        Returns:
            Enable result
        """
        try:
            logger.info(f"Enabling plugin '{plugin_name}'")
            
            # Check if plugin exists
            plugin_info = self.registry.get_plugin(plugin_name)
            if not plugin_info:
                return {
                    'success': False,
                    'error': f"Plugin '{plugin_name}' not found"
                }
            
            # Check if already enabled
            if plugin_info.plugin.enabled:
                return {
                    'success': True,
                    'message': f"Plugin '{plugin_name}' already enabled"
                }
            
            # Validate plugin before enabling
            if not plugin_info.validation_result.get('is_valid', False):
                return {
                    'success': False,
                    'error': 'Cannot enable invalid plugin'
                }
            
            # Test plugin execution
            test_result = self._test_plugin(plugin_info)
            if not test_result['success']:
                return {
                    'success': False,
                    'error': f"Plugin test failed: {test_result.get('error')}"
                }
            
            # Enable plugin
            enable_success = self.registry.enable_plugin(plugin_name)
            
            if not enable_success:
                return {
                    'success': False,
                    'error': 'Failed to enable plugin in registry'
                }
            
            logger.info(f"Successfully enabled plugin '{plugin_name}'")
            
            return {
                'success': True,
                'plugin_name': plugin_name,
                'test_result': test_result
            }
            
        except Exception as e:
            logger.error(f"Error enabling plugin '{plugin_name}': {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def disable_plugin(self, plugin_name: str) -> Dict[str, Any]:
        """
        Disable a plugin from execution.
        
        Args:
            plugin_name: Name of plugin to disable
        
        Returns:
            Disable result
        """
        try:
            logger.info(f"Disabling plugin '{plugin_name}'")
            
            # Disable plugin in registry
            disable_success = self.registry.disable_plugin(plugin_name)
            
            if not disable_success:
                return {
                    'success': False,
                    'error': 'Failed to disable plugin in registry'
                }
            
            logger.info(f"Successfully disabled plugin '{plugin_name}'")
            
            return {
                'success': True,
                'plugin_name': plugin_name
            }
            
        except Exception as e:
            logger.error(f"Error disabling plugin '{plugin_name}': {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def execute_plugin(
        self, 
        plugin_name: str,
        function_name: str = 'execute',
        parameters: Dict[str, Any] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Execute a plugin function.
        
        Args:
            plugin_name: Name of plugin to execute
            function_name: Name of function to execute
            parameters: Parameters to pass to function
            timeout: Execution timeout
        
        Returns:
            Execution result
        """
        try:
            # Check if plugin exists and is enabled
            plugin_info = self.registry.get_plugin(plugin_name)
            if not plugin_info:
                return {
                    'success': False,
                    'error': f"Plugin '{plugin_name}' not found"
                }
            
            if not plugin_info.plugin.enabled:
                return {
                    'success': False,
                    'error': f"Plugin '{plugin_name}' is not enabled"
                }
            
            # Get plugin code
            plugin_code = plugin_info.plugin.metadata.get('plugin_code', '')
            if not plugin_code:
                return {
                    'success': False,
                    'error': 'Plugin code not found'
                }
            
            # Execute plugin
            execution_result = self.executor.execute_plugin(
                plugin_code=plugin_code,
                plugin_function=function_name,
                parameters=parameters or {},
                timeout=timeout,
                context={
                    'plugin_name': plugin_name,
                    'plugin_version': plugin_info.plugin.version,
                    'execution_time': datetime.now()
                }
            )
            
            # Update plugin statistics
            self.registry.update_plugin_stats(
                plugin_name=plugin_name,
                execution_time=execution_result['execution_time'],
                success=execution_result['success'],
                error_message=execution_result.get('error')
            )
            
            # Monitor plugin performance
            if self.performance_monitoring_enabled:
                self._monitor_plugin_performance(plugin_name, execution_result)
            
            return execution_result
            
        except Exception as e:
            logger.error(f"Error executing plugin '{plugin_name}': {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _test_plugin(self, plugin_info: PluginInfo) -> Dict[str, Any]:
        """Test plugin execution before enabling."""
        
        try:
            plugin_code = plugin_info.plugin.metadata.get('plugin_code', '')
            
            # Test initialize function if it exists
            test_result = self.executor.execute_plugin(
                plugin_code=plugin_code,
                plugin_function='initialize',
                parameters={},
                timeout=10,  # Short timeout for test
                context={'test_mode': True}
            )
            
            if not test_result['success']:
                return {
                    'success': False,
                    'error': f"Plugin initialization test failed: {test_result.get('error')}"
                }
            
            return {
                'success': True,
                'test_execution_time': test_result['execution_time']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Plugin test error: {str(e)}"
            }
    
    def _monitor_plugin_performance(self, plugin_name: str, execution_result: Dict[str, Any]):
        """Monitor plugin performance and take action if needed."""
        
        try:
            plugin_info = self.registry.get_plugin(plugin_name)
            if not plugin_info:
                return
            
            # Check for repeated failures
            if not execution_result['success']:
                recent_failures = len([
                    error for error in plugin_info.usage_stats.get('error_log', [])
                    if (datetime.now() - datetime.fromisoformat(error['timestamp'])).total_seconds() < 3600
                ])
                
                if recent_failures >= self.max_plugin_failures:
                    logger.warning(f"Plugin '{plugin_name}' has {recent_failures} recent failures, disabling")
                    self.disable_plugin(plugin_name)
            
            # Check for performance degradation
            if execution_result.get('execution_time', 0) > 60:  # Very slow execution
                logger.warning(f"Plugin '{plugin_name}' execution took {execution_result['execution_time']:.1f}s")
            
            # Update performance score based on recent performance
            if plugin_info.execution_count > 10:
                if plugin_info.success_rate < 50:
                    logger.warning(f"Plugin '{plugin_name}' has low success rate: {plugin_info.success_rate:.1f}%")
                elif plugin_info.success_rate > 95:
                    logger.info(f"Plugin '{plugin_name}' performing excellently: {plugin_info.success_rate:.1f}%")
            
        except Exception as e:
            logger.error(f"Error monitoring plugin performance: {e}")
    
    def list_plugins(self, enabled_only: bool = False) -> List[Dict[str, Any]]:
        """
        List all plugins with their status.
        
        Args:
            enabled_only: Only return enabled plugins
        
        Returns:
            List of plugin information
        """
        try:
            plugin_infos = self.registry.list_plugins(enabled_only=enabled_only)
            
            plugins_list = []
            for plugin_info in plugin_infos:
                plugins_list.append({
                    'name': plugin_info.plugin.name,
                    'version': plugin_info.plugin.version,
                    'description': plugin_info.plugin.description,
                    'enabled': plugin_info.plugin.enabled,
                    'performance_score': plugin_info.plugin.performance_score,
                    'execution_count': plugin_info.execution_count,
                    'success_rate': plugin_info.success_rate,
                    'average_execution_time': plugin_info.average_execution_time,
                    'last_executed': plugin_info.last_executed.isoformat() if plugin_info.last_executed else None,
                    'category': plugin_info.plugin.metadata.get('category', 'uncategorized'),
                    'security_score': plugin_info.validation_result.get('security_score', 0)
                })
            
            return plugins_list
            
        except Exception as e:
            logger.error(f"Error listing plugins: {e}")
            return []
    
    def get_plugin_details(self, plugin_name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific plugin.
        
        Args:
            plugin_name: Name of plugin
        
        Returns:
            Detailed plugin information or None if not found
        """
        try:
            plugin_info = self.registry.get_plugin(plugin_name)
            if not plugin_info:
                return None
            
            return {
                'plugin': {
                    'name': plugin_info.plugin.name,
                    'version': plugin_info.plugin.version,
                    'description': plugin_info.plugin.description,
                    'enabled': plugin_info.plugin.enabled,
                    'validated': plugin_info.plugin.validated,
                    'performance_score': plugin_info.plugin.performance_score,
                    'created_at': plugin_info.plugin.created_at.isoformat(),
                    'metadata': {k: v for k, v in plugin_info.plugin.metadata.items() if k != 'plugin_code'}
                },
                'validation_result': plugin_info.validation_result,
                'usage_stats': plugin_info.usage_stats,
                'execution_summary': {
                    'total_executions': plugin_info.execution_count,
                    'success_rate': plugin_info.success_rate,
                    'average_execution_time': plugin_info.average_execution_time,
                    'last_executed': plugin_info.last_executed.isoformat() if plugin_info.last_executed else None
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting plugin details for '{plugin_name}': {e}")
            return None
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall plugin system status."""
        
        try:
            registry_stats = self.registry.get_registry_stats()
            execution_stats = self.executor.get_execution_stats()
            executor_validation = self.executor.validate_execution_environment()
            
            return {
                'plugin_registry': registry_stats,
                'execution_engine': execution_stats,
                'executor_health': executor_validation,
                'recommendations': self.registry.get_plugin_recommendations(),
                'system_health': 'healthy' if executor_validation['is_valid'] else 'degraded',
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {'error': str(e)}
    
    def run_plugin_optimization(self) -> Dict[str, Any]:
        """
        Run optimization routines for the plugin system.
        
        Returns:
            Optimization results
        """
        try:
            optimization_results = {
                'timestamp': datetime.now(),
                'actions_taken': [],
                'recommendations_applied': 0,
                'plugins_optimized': 0
            }
            
            # Get recommendations
            recommendations = self.registry.get_plugin_recommendations()
            
            for recommendation in recommendations:
                try:
                    if recommendation['type'] == 'disable_plugin' and recommendation['priority'] == 'high':
                        plugin_name = recommendation['plugin']
                        result = self.disable_plugin(plugin_name)
                        
                        if result['success']:
                            optimization_results['actions_taken'].append(
                                f"Disabled poorly performing plugin: {plugin_name}"
                            )
                            optimization_results['recommendations_applied'] += 1
                    
                    elif recommendation['type'] == 'enable_plugin' and recommendation['priority'] in ['high', 'medium']:
                        plugin_name = recommendation['plugin']
                        result = self.enable_plugin(plugin_name)
                        
                        if result['success']:
                            optimization_results['actions_taken'].append(
                                f"Enabled high-performing plugin: {plugin_name}"
                            )
                            optimization_results['recommendations_applied'] += 1
                    
                except Exception as e:
                    logger.error(f"Error applying recommendation: {e}")
            
            # Clear old execution history
            if len(self.executor.execution_history) > 500:
                old_count = len(self.executor.execution_history)
                self.executor.execution_history = self.executor.execution_history[-250:]
                optimization_results['actions_taken'].append(
                    f"Cleaned execution history: {old_count} -> {len(self.executor.execution_history)} records"
                )
            
            logger.info(f"Plugin optimization completed: {optimization_results}")
            
            return optimization_results
            
        except Exception as e:
            logger.error(f"Error running plugin optimization: {e}")
            return {'error': str(e)}
    
    def shutdown(self):
        """Shutdown the plugin manager."""
        
        logger.info("Shutting down plugin manager...")
        
        try:
            # Shutdown executor
            self.executor.shutdown()
            
            # Save registry state
            self.registry._save_registry()
            
            logger.info("Plugin manager shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during plugin manager shutdown: {e}")
    
    def create_example_plugin(self) -> str:
        """Create an example plugin for demonstration purposes."""
        
        example_plugin_code = '''
def initialize():
    """Initialize the plugin."""
    log("Example plugin initialized", "info")
    return {"status": "initialized", "version": "1.0.0"}

def execute(opportunity_data=None, improvement_factor=1.1):
    """
    Example plugin that improves opportunity scoring.
    
    Args:
        opportunity_data: Opportunity data to analyze
        improvement_factor: Factor to improve scoring by
    
    Returns:
        Improved scoring results
    """
    if not opportunity_data:
        opportunity_data = {
            "keyword": "example keyword",
            "search_volume": 10000,
            "competition": 0.5,
            "confidence_score": 0.7
        }
    
    # Simulate opportunity scoring improvement
    original_score = opportunity_data.get("confidence_score", 0.5)
    improved_score = min(1.0, original_score * improvement_factor)
    
    improvement = improved_score - original_score
    
    log(f"Improved opportunity score from {original_score:.3f} to {improved_score:.3f}", "info")
    
    return {
        "original_score": original_score,
        "improved_score": improved_score,
        "improvement": improvement,
        "keyword": opportunity_data.get("keyword"),
        "recommendation": "Consider increasing budget allocation" if improvement > 0.1 else "Score marginally improved"
    }

def get_info():
    """Get plugin information."""
    return {
        "name": "example_opportunity_optimizer",
        "description": "Example plugin for opportunity scoring optimization",
        "version": "1.0.0",
        "category": "opportunity_optimization",
        "performance_impact": "low"
    }
'''
        
        return example_plugin_code.strip()