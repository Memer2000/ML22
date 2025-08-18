"""
Plugin registry for managing installed and available plugins.
"""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path

from ..shared.models import Plugin
from ..shared.database import Database

logger = logging.getLogger(__name__)


@dataclass
class PluginInfo:
    """Extended plugin information for registry."""
    plugin: Plugin
    validation_result: Dict[str, Any]
    usage_stats: Dict[str, Any]
    last_executed: Optional[datetime] = None
    execution_count: int = 0
    average_execution_time: float = 0.0
    success_rate: float = 100.0


class PluginRegistry:
    """Registry for managing plugins and their metadata."""
    
    def __init__(self, database: Database, registry_file: str = "plugin_registry.json"):
        """
        Initialize plugin registry.
        
        Args:
            database: Database instance for storing plugin data
            registry_file: Path to registry file for persistence
        """
        self.database = database
        self.registry_file = registry_file
        self.plugins: Dict[str, PluginInfo] = {}
        
        # Plugin categories
        self.categories = {
            'opportunity_optimization': 'Opportunity finding and scoring improvements',
            'content_enhancement': 'Content generation and optimization',
            'marketing_optimization': 'Campaign and marketing improvements',
            'analytics_enhancement': 'Analytics and reporting improvements',
            'workflow_automation': 'Process automation and efficiency',
            'compliance_monitoring': 'Compliance and safety checks',
            'performance_tuning': 'System performance optimizations'
        }
        
        # Load existing registry
        self._load_registry()
        
        logger.info(f"PluginRegistry initialized with {len(self.plugins)} plugins")
    
    def register_plugin(
        self, 
        plugin: Plugin, 
        validation_result: Dict[str, Any],
        force: bool = False
    ) -> bool:
        """
        Register a new plugin in the registry.
        
        Args:
            plugin: Plugin object to register
            validation_result: Validation results from plugin validator
            force: Force registration even if validation failed
        
        Returns:
            True if registration successful, False otherwise
        """
        try:
            # Check if plugin already exists
            if plugin.name in self.plugins:
                logger.warning(f"Plugin '{plugin.name}' already registered")
                if not force:
                    return False
            
            # Check validation result
            if not validation_result.get('is_valid', False) and not force:
                logger.error(f"Cannot register invalid plugin '{plugin.name}'")
                return False
            
            # Create plugin info
            plugin_info = PluginInfo(
                plugin=plugin,
                validation_result=validation_result,
                usage_stats={
                    'total_executions': 0,
                    'successful_executions': 0,
                    'failed_executions': 0,
                    'total_execution_time': 0.0,
                    'performance_impact': 0.0,
                    'resource_usage': {},
                    'error_log': []
                }
            )
            
            # Add to registry
            self.plugins[plugin.name] = plugin_info
            
            # Save to database
            # Note: In a real implementation, you'd save to database
            # self.database.save_plugin(plugin)
            
            # Persist registry
            self._save_registry()
            
            logger.info(f"Successfully registered plugin '{plugin.name}' version {plugin.version}")
            return True
            
        except Exception as e:
            logger.error(f"Error registering plugin '{plugin.name}': {e}")
            return False
    
    def unregister_plugin(self, plugin_name: str) -> bool:
        """
        Unregister a plugin from the registry.
        
        Args:
            plugin_name: Name of plugin to unregister
        
        Returns:
            True if unregistration successful, False otherwise
        """
        try:
            if plugin_name not in self.plugins:
                logger.warning(f"Plugin '{plugin_name}' not found in registry")
                return False
            
            # Disable plugin if it's enabled
            plugin_info = self.plugins[plugin_name]
            if plugin_info.plugin.enabled:
                self.disable_plugin(plugin_name)
            
            # Remove from registry
            del self.plugins[plugin_name]
            
            # Persist changes
            self._save_registry()
            
            logger.info(f"Successfully unregistered plugin '{plugin_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Error unregistering plugin '{plugin_name}': {e}")
            return False
    
    def enable_plugin(self, plugin_name: str) -> bool:
        """
        Enable a plugin for execution.
        
        Args:
            plugin_name: Name of plugin to enable
        
        Returns:
            True if enabling successful, False otherwise
        """
        try:
            if plugin_name not in self.plugins:
                logger.error(f"Plugin '{plugin_name}' not found in registry")
                return False
            
            plugin_info = self.plugins[plugin_name]
            
            # Check if plugin is valid before enabling
            if not plugin_info.validation_result.get('is_valid', False):
                logger.error(f"Cannot enable invalid plugin '{plugin_name}'")
                return False
            
            # Check security score
            security_score = plugin_info.validation_result.get('security_score', 0)
            if security_score < 80.0:
                logger.warning(f"Enabling plugin with low security score: {security_score}")
            
            # Enable plugin
            plugin_info.plugin.enabled = True
            
            # Update metadata
            plugin_info.plugin.metadata['enabled_at'] = datetime.now().isoformat()
            
            # Persist changes
            self._save_registry()
            
            logger.info(f"Enabled plugin '{plugin_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Error enabling plugin '{plugin_name}': {e}")
            return False
    
    def disable_plugin(self, plugin_name: str) -> bool:
        """
        Disable a plugin from execution.
        
        Args:
            plugin_name: Name of plugin to disable
        
        Returns:
            True if disabling successful, False otherwise
        """
        try:
            if plugin_name not in self.plugins:
                logger.error(f"Plugin '{plugin_name}' not found in registry")
                return False
            
            plugin_info = self.plugins[plugin_name]
            
            # Disable plugin
            plugin_info.plugin.enabled = False
            
            # Update metadata
            plugin_info.plugin.metadata['disabled_at'] = datetime.now().isoformat()
            
            # Persist changes
            self._save_registry()
            
            logger.info(f"Disabled plugin '{plugin_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Error disabling plugin '{plugin_name}': {e}")
            return False
    
    def get_plugin(self, plugin_name: str) -> Optional[PluginInfo]:
        """
        Get plugin information by name.
        
        Args:
            plugin_name: Name of plugin to retrieve
        
        Returns:
            PluginInfo object or None if not found
        """
        return self.plugins.get(plugin_name)
    
    def list_plugins(
        self, 
        enabled_only: bool = False,
        category: Optional[str] = None
    ) -> List[PluginInfo]:
        """
        List plugins in the registry.
        
        Args:
            enabled_only: Only return enabled plugins
            category: Filter by plugin category
        
        Returns:
            List of PluginInfo objects
        """
        plugins = list(self.plugins.values())
        
        if enabled_only:
            plugins = [p for p in plugins if p.plugin.enabled]
        
        if category:
            plugins = [p for p in plugins if p.plugin.metadata.get('category') == category]
        
        # Sort by performance score (descending)
        plugins.sort(key=lambda p: p.plugin.performance_score, reverse=True)
        
        return plugins
    
    def get_enabled_plugins(self) -> List[PluginInfo]:
        """Get all enabled plugins."""
        return self.list_plugins(enabled_only=True)
    
    def update_plugin_stats(
        self, 
        plugin_name: str, 
        execution_time: float,
        success: bool,
        error_message: Optional[str] = None
    ):
        """
        Update plugin execution statistics.
        
        Args:
            plugin_name: Name of plugin
            execution_time: Execution time in seconds
            success: Whether execution was successful
            error_message: Error message if execution failed
        """
        try:
            if plugin_name not in self.plugins:
                logger.error(f"Plugin '{plugin_name}' not found for stats update")
                return
            
            plugin_info = self.plugins[plugin_name]
            
            # Update execution count
            plugin_info.execution_count += 1
            plugin_info.last_executed = datetime.now()
            
            # Update usage stats
            stats = plugin_info.usage_stats
            stats['total_executions'] += 1
            stats['total_execution_time'] += execution_time
            
            if success:
                stats['successful_executions'] += 1
            else:
                stats['failed_executions'] += 1
                if error_message:
                    stats['error_log'].append({
                        'timestamp': datetime.now().isoformat(),
                        'error': error_message,
                        'execution_time': execution_time
                    })
                    
                    # Keep only last 10 errors
                    if len(stats['error_log']) > 10:
                        stats['error_log'] = stats['error_log'][-10:]
            
            # Update derived metrics
            plugin_info.average_execution_time = (
                stats['total_execution_time'] / stats['total_executions']
            )
            plugin_info.success_rate = (
                stats['successful_executions'] / stats['total_executions'] * 100
            )
            
            # Update plugin performance score based on success rate and execution time
            self._update_performance_score(plugin_info)
            
            # Persist changes
            self._save_registry()
            
        except Exception as e:
            logger.error(f"Error updating plugin stats for '{plugin_name}': {e}")
    
    def _update_performance_score(self, plugin_info: PluginInfo):
        """Update plugin performance score based on usage statistics."""
        
        try:
            # Base score from success rate
            score = plugin_info.success_rate
            
            # Adjust for execution time (faster is better)
            avg_time = plugin_info.average_execution_time
            if avg_time < 1.0:
                score += 10  # Bonus for fast execution
            elif avg_time > 10.0:
                score -= 10  # Penalty for slow execution
            
            # Adjust for total executions (more usage indicates value)
            if plugin_info.execution_count > 100:
                score += 5
            elif plugin_info.execution_count > 50:
                score += 2
            
            # Adjust for recent failures
            recent_errors = len([
                error for error in plugin_info.usage_stats.get('error_log', [])
                if datetime.fromisoformat(error['timestamp']) > datetime.now() - timedelta(days=7)
            ])
            
            if recent_errors > 3:
                score -= recent_errors * 2
            
            # Ensure score is within bounds
            plugin_info.plugin.performance_score = max(0.0, min(100.0, score))
            
        except Exception as e:
            logger.error(f"Error updating performance score: {e}")
    
    def get_plugin_recommendations(self) -> List[Dict[str, Any]]:
        """
        Get recommendations for plugin management.
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        try:
            # Analyze plugin performance
            for plugin_name, plugin_info in self.plugins.items():
                
                # Recommend disabling poorly performing plugins
                if (plugin_info.plugin.enabled and 
                    plugin_info.success_rate < 70 and 
                    plugin_info.execution_count > 10):
                    
                    recommendations.append({
                        'type': 'disable_plugin',
                        'plugin': plugin_name,
                        'reason': f'Low success rate: {plugin_info.success_rate:.1f}%',
                        'priority': 'high'
                    })
                
                # Recommend enabling high-performing disabled plugins
                elif (not plugin_info.plugin.enabled and 
                      plugin_info.success_rate > 90 and 
                      plugin_info.execution_count > 5):
                    
                    recommendations.append({
                        'type': 'enable_plugin',
                        'plugin': plugin_name,
                        'reason': f'High success rate: {plugin_info.success_rate:.1f}%',
                        'priority': 'medium'
                    })
                
                # Recommend investigating slow plugins
                if (plugin_info.average_execution_time > 30 and 
                    plugin_info.execution_count > 5):
                    
                    recommendations.append({
                        'type': 'investigate_performance',
                        'plugin': plugin_name,
                        'reason': f'Slow execution: {plugin_info.average_execution_time:.1f}s average',
                        'priority': 'medium'
                    })
            
            # Recommend plugin updates if available
            # (In a real implementation, this would check for newer versions)
            
            # Sort by priority
            priority_order = {'high': 3, 'medium': 2, 'low': 1}
            recommendations.sort(key=lambda r: priority_order.get(r['priority'], 0), reverse=True)
            
        except Exception as e:
            logger.error(f"Error generating plugin recommendations: {e}")
        
        return recommendations
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """Get overall registry statistics."""
        
        try:
            total_plugins = len(self.plugins)
            enabled_plugins = len([p for p in self.plugins.values() if p.plugin.enabled])
            
            # Category distribution
            category_counts = {}
            for plugin_info in self.plugins.values():
                category = plugin_info.plugin.metadata.get('category', 'uncategorized')
                category_counts[category] = category_counts.get(category, 0) + 1
            
            # Performance distribution
            performance_scores = [p.plugin.performance_score for p in self.plugins.values()]
            avg_performance = sum(performance_scores) / len(performance_scores) if performance_scores else 0
            
            # Execution statistics
            total_executions = sum(p.execution_count for p in self.plugins.values())
            avg_success_rate = sum(p.success_rate for p in self.plugins.values()) / total_plugins if total_plugins > 0 else 0
            
            return {
                'total_plugins': total_plugins,
                'enabled_plugins': enabled_plugins,
                'disabled_plugins': total_plugins - enabled_plugins,
                'category_distribution': category_counts,
                'average_performance_score': round(avg_performance, 2),
                'total_executions': total_executions,
                'average_success_rate': round(avg_success_rate, 2),
                'available_categories': list(self.categories.keys())
            }
            
        except Exception as e:
            logger.error(f"Error generating registry stats: {e}")
            return {}
    
    def _load_registry(self):
        """Load plugin registry from file."""
        
        try:
            if Path(self.registry_file).exists():
                with open(self.registry_file, 'r') as f:
                    registry_data = json.load(f)
                
                # Reconstruct plugin objects
                for plugin_name, plugin_data in registry_data.items():
                    try:
                        plugin = Plugin(**plugin_data['plugin'])
                        plugin_info = PluginInfo(
                            plugin=plugin,
                            validation_result=plugin_data['validation_result'],
                            usage_stats=plugin_data['usage_stats'],
                            last_executed=datetime.fromisoformat(plugin_data['last_executed']) if plugin_data.get('last_executed') else None,
                            execution_count=plugin_data['execution_count'],
                            average_execution_time=plugin_data['average_execution_time'],
                            success_rate=plugin_data['success_rate']
                        )
                        self.plugins[plugin_name] = plugin_info
                        
                    except Exception as e:
                        logger.error(f"Error loading plugin '{plugin_name}': {e}")
                
                logger.info(f"Loaded {len(self.plugins)} plugins from registry")
            
        except Exception as e:
            logger.error(f"Error loading plugin registry: {e}")
    
    def _save_registry(self):
        """Save plugin registry to file."""
        
        try:
            registry_data = {}
            
            for plugin_name, plugin_info in self.plugins.items():
                registry_data[plugin_name] = {
                    'plugin': asdict(plugin_info.plugin),
                    'validation_result': plugin_info.validation_result,
                    'usage_stats': plugin_info.usage_stats,
                    'last_executed': plugin_info.last_executed.isoformat() if plugin_info.last_executed else None,
                    'execution_count': plugin_info.execution_count,
                    'average_execution_time': plugin_info.average_execution_time,
                    'success_rate': plugin_info.success_rate
                }
            
            with open(self.registry_file, 'w') as f:
                json.dump(registry_data, f, indent=2, default=str)
            
            logger.debug(f"Saved plugin registry with {len(registry_data)} plugins")
            
        except Exception as e:
            logger.error(f"Error saving plugin registry: {e}")
    
    def export_plugin_data(self, plugin_name: str) -> Optional[Dict[str, Any]]:
        """
        Export plugin data for backup or transfer.
        
        Args:
            plugin_name: Name of plugin to export
        
        Returns:
            Plugin data dictionary or None if not found
        """
        try:
            if plugin_name not in self.plugins:
                return None
            
            plugin_info = self.plugins[plugin_name]
            
            return {
                'plugin': asdict(plugin_info.plugin),
                'validation_result': plugin_info.validation_result,
                'usage_stats': plugin_info.usage_stats,
                'metadata': {
                    'last_executed': plugin_info.last_executed.isoformat() if plugin_info.last_executed else None,
                    'execution_count': plugin_info.execution_count,
                    'average_execution_time': plugin_info.average_execution_time,
                    'success_rate': plugin_info.success_rate,
                    'exported_at': datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error exporting plugin data for '{plugin_name}': {e}")
            return None