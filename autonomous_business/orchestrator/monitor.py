"""
System monitoring for the autonomous business platform.
"""

import logging
import psutil
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class SystemMetrics:
    """System performance metrics."""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    network_bytes_sent: int
    network_bytes_recv: int
    active_processes: int
    system_uptime: float


@dataclass
class ServiceHealth:
    """Health status of a service component."""
    service_name: str
    status: str  # healthy, degraded, unhealthy
    response_time: float
    last_check: datetime
    error_count: int
    uptime_percent: float


class SystemMonitor:
    """Monitors system health and performance."""
    
    def __init__(self, monitoring_interval: int = 60):
        """
        Initialize system monitor.
        
        Args:
            monitoring_interval: Monitoring interval in seconds
        """
        self.monitoring_interval = monitoring_interval
        self.is_monitoring = False
        self.monitor_task: Optional[asyncio.Task] = None
        
        # Metrics storage
        self.metrics_history: List[SystemMetrics] = []
        self.max_history_size = 1440  # 24 hours of minute-by-minute data
        
        # Service health tracking
        self.service_health: Dict[str, ServiceHealth] = {}
        
        # Alert thresholds
        self.alert_thresholds = {
            'cpu_percent': 80.0,
            'memory_percent': 85.0,
            'disk_usage_percent': 90.0,
            'response_time': 5.0,  # seconds
            'error_rate': 0.05  # 5%
        }
        
        # Performance baselines
        self.baselines = {
            'cpu_percent': 20.0,
            'memory_percent': 30.0,
            'response_time': 1.0
        }
        
        logger.info("SystemMonitor initialized")
    
    async def start_monitoring(self):
        """Start system monitoring."""
        
        if self.is_monitoring:
            logger.warning("System monitoring is already running")
            return
        
        self.is_monitoring = True
        logger.info("Starting system monitoring")
        
        # Start monitoring loop
        self.monitor_task = asyncio.create_task(self._monitoring_loop())
    
    async def stop_monitoring(self):
        """Stop system monitoring."""
        
        logger.info("Stopping system monitoring")
        
        self.is_monitoring = False
        
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        
        logger.info("System monitoring stopped")
    
    async def _monitoring_loop(self):
        """Main monitoring loop."""
        
        try:
            while self.is_monitoring:
                # Collect system metrics
                metrics = self._collect_system_metrics()
                self._store_metrics(metrics)
                
                # Check service health
                await self._check_service_health()
                
                # Check for alerts
                self._check_alerts(metrics)
                
                # Sleep until next monitoring interval
                await asyncio.sleep(self.monitoring_interval)
                
        except asyncio.CancelledError:
            logger.info("Monitoring loop cancelled")
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}")
    
    def _collect_system_metrics(self) -> SystemMetrics:
        """Collect current system performance metrics."""
        
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_usage_percent = (disk.used / disk.total) * 100
            
            # Network stats
            network = psutil.net_io_counters()
            network_bytes_sent = network.bytes_sent
            network_bytes_recv = network.bytes_recv
            
            # Process count
            active_processes = len(psutil.pids())
            
            # System uptime
            system_uptime = time.time() - psutil.boot_time()
            
            return SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=cpu_percent,
                memory_percent=memory_percent,
                disk_usage_percent=disk_usage_percent,
                network_bytes_sent=network_bytes_sent,
                network_bytes_recv=network_bytes_recv,
                active_processes=active_processes,
                system_uptime=system_uptime
            )
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            return SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=0, memory_percent=0, disk_usage_percent=0,
                network_bytes_sent=0, network_bytes_recv=0,
                active_processes=0, system_uptime=0
            )
    
    def _store_metrics(self, metrics: SystemMetrics):
        """Store metrics in history."""
        
        self.metrics_history.append(metrics)
        
        # Maintain history size limit
        if len(self.metrics_history) > self.max_history_size:
            self.metrics_history = self.metrics_history[-self.max_history_size//2:]
    
    async def _check_service_health(self):
        """Check health of system services."""
        
        services_to_check = [
            'database',
            'opportunity_finder',
            'content_generator',
            'marketing_optimizer',
            'analytics_engine',
            'plugin_manager'
        ]
        
        for service_name in services_to_check:
            try:
                health = await self._check_single_service(service_name)
                self.service_health[service_name] = health
                
            except Exception as e:
                logger.error(f"Error checking health of service {service_name}: {e}")
                
                # Create unhealthy status
                self.service_health[service_name] = ServiceHealth(
                    service_name=service_name,
                    status='unhealthy',
                    response_time=0.0,
                    last_check=datetime.now(),
                    error_count=self.service_health.get(service_name, ServiceHealth(
                        service_name, 'unknown', 0, datetime.now(), 0, 0
                    )).error_count + 1,
                    uptime_percent=0.0
                )
    
    async def _check_single_service(self, service_name: str) -> ServiceHealth:
        """Check health of a single service."""
        
        start_time = time.time()
        
        try:
            # Simulate service health check
            # In production, this would make actual health check calls
            
            await asyncio.sleep(0.1)  # Simulate health check call
            
            response_time = time.time() - start_time
            
            # Determine status based on response time
            if response_time < self.alert_thresholds['response_time']:
                status = 'healthy'
            elif response_time < self.alert_thresholds['response_time'] * 2:
                status = 'degraded'
            else:
                status = 'unhealthy'
            
            # Get previous health data
            previous_health = self.service_health.get(service_name)
            error_count = previous_health.error_count if previous_health else 0
            
            if status == 'unhealthy':
                error_count += 1
            elif status == 'healthy':
                error_count = max(0, error_count - 1)  # Gradually reduce error count
            
            # Calculate uptime percentage (simplified)
            uptime_percent = max(0, 100 - (error_count * 10))  # 10% penalty per error
            
            return ServiceHealth(
                service_name=service_name,
                status=status,
                response_time=response_time,
                last_check=datetime.now(),
                error_count=error_count,
                uptime_percent=uptime_percent
            )
            
        except Exception as e:
            logger.error(f"Service health check failed for {service_name}: {e}")
            
            previous_health = self.service_health.get(service_name)
            error_count = (previous_health.error_count if previous_health else 0) + 1
            
            return ServiceHealth(
                service_name=service_name,
                status='unhealthy',
                response_time=time.time() - start_time,
                last_check=datetime.now(),
                error_count=error_count,
                uptime_percent=max(0, 100 - (error_count * 10))
            )
    
    def _check_alerts(self, metrics: SystemMetrics):
        """Check for alert conditions."""
        
        alerts = []
        
        # CPU usage alert
        if metrics.cpu_percent > self.alert_thresholds['cpu_percent']:
            alerts.append({
                'type': 'cpu_high',
                'severity': 'warning',
                'message': f"High CPU usage: {metrics.cpu_percent:.1f}%",
                'threshold': self.alert_thresholds['cpu_percent'],
                'current_value': metrics.cpu_percent
            })
        
        # Memory usage alert
        if metrics.memory_percent > self.alert_thresholds['memory_percent']:
            alerts.append({
                'type': 'memory_high',
                'severity': 'warning',
                'message': f"High memory usage: {metrics.memory_percent:.1f}%",
                'threshold': self.alert_thresholds['memory_percent'],
                'current_value': metrics.memory_percent
            })
        
        # Disk usage alert
        if metrics.disk_usage_percent > self.alert_thresholds['disk_usage_percent']:
            alerts.append({
                'type': 'disk_high',
                'severity': 'critical',
                'message': f"High disk usage: {metrics.disk_usage_percent:.1f}%",
                'threshold': self.alert_thresholds['disk_usage_percent'],
                'current_value': metrics.disk_usage_percent
            })
        
        # Service health alerts
        for service_name, health in self.service_health.items():
            if health.status == 'unhealthy':
                alerts.append({
                    'type': 'service_unhealthy',
                    'severity': 'critical',
                    'message': f"Service {service_name} is unhealthy",
                    'service': service_name,
                    'error_count': health.error_count
                })
            elif health.status == 'degraded':
                alerts.append({
                    'type': 'service_degraded',
                    'severity': 'warning',
                    'message': f"Service {service_name} is degraded",
                    'service': service_name,
                    'response_time': health.response_time
                })
        
        # Log alerts
        for alert in alerts:
            if alert['severity'] == 'critical':
                logger.critical(f"ALERT: {alert['message']}")
            else:
                logger.warning(f"ALERT: {alert['message']}")
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current system status."""
        
        if not self.metrics_history:
            return {'error': 'No metrics available'}
        
        latest_metrics = self.metrics_history[-1]
        
        # Calculate trends
        trends = self._calculate_trends()
        
        # Overall health assessment
        overall_health = self._assess_overall_health()
        
        return {
            'timestamp': latest_metrics.timestamp.isoformat(),
            'system_metrics': {
                'cpu_percent': latest_metrics.cpu_percent,
                'memory_percent': latest_metrics.memory_percent,
                'disk_usage_percent': latest_metrics.disk_usage_percent,
                'active_processes': latest_metrics.active_processes,
                'uptime_hours': latest_metrics.system_uptime / 3600
            },
            'service_health': {
                name: {
                    'status': health.status,
                    'response_time': health.response_time,
                    'uptime_percent': health.uptime_percent,
                    'last_check': health.last_check.isoformat()
                }
                for name, health in self.service_health.items()
            },
            'trends': trends,
            'overall_health': overall_health,
            'monitoring_active': self.is_monitoring
        }
    
    def _calculate_trends(self) -> Dict[str, str]:
        """Calculate performance trends."""
        
        if len(self.metrics_history) < 10:
            return {'status': 'insufficient_data'}
        
        # Get recent metrics
        recent_metrics = self.metrics_history[-10:]
        older_metrics = self.metrics_history[-20:-10] if len(self.metrics_history) >= 20 else recent_metrics
        
        trends = {}
        
        # CPU trend
        recent_cpu = sum(m.cpu_percent for m in recent_metrics) / len(recent_metrics)
        older_cpu = sum(m.cpu_percent for m in older_metrics) / len(older_metrics)
        
        if recent_cpu > older_cpu * 1.1:
            trends['cpu'] = 'increasing'
        elif recent_cpu < older_cpu * 0.9:
            trends['cpu'] = 'decreasing'
        else:
            trends['cpu'] = 'stable'
        
        # Memory trend
        recent_memory = sum(m.memory_percent for m in recent_metrics) / len(recent_metrics)
        older_memory = sum(m.memory_percent for m in older_metrics) / len(older_metrics)
        
        if recent_memory > older_memory * 1.1:
            trends['memory'] = 'increasing'
        elif recent_memory < older_memory * 0.9:
            trends['memory'] = 'decreasing'
        else:
            trends['memory'] = 'stable'
        
        return trends
    
    def _assess_overall_health(self) -> str:
        """Assess overall system health."""
        
        if not self.metrics_history:
            return 'unknown'
        
        latest_metrics = self.metrics_history[-1]
        
        # Check for critical issues
        if (latest_metrics.cpu_percent > 90 or 
            latest_metrics.memory_percent > 95 or 
            latest_metrics.disk_usage_percent > 95):
            return 'critical'
        
        # Check for warnings
        if (latest_metrics.cpu_percent > self.alert_thresholds['cpu_percent'] or
            latest_metrics.memory_percent > self.alert_thresholds['memory_percent'] or
            latest_metrics.disk_usage_percent > self.alert_thresholds['disk_usage_percent']):
            return 'warning'
        
        # Check service health
        unhealthy_services = sum(1 for health in self.service_health.values() if health.status == 'unhealthy')
        degraded_services = sum(1 for health in self.service_health.values() if health.status == 'degraded')
        
        if unhealthy_services > 0:
            return 'degraded'
        elif degraded_services > 2:
            return 'warning'
        
        return 'healthy'
    
    def get_performance_report(self, hours: int = 24) -> Dict[str, Any]:
        """Generate performance report for specified time period."""
        
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            relevant_metrics = [m for m in self.metrics_history if m.timestamp > cutoff_time]
            
            if not relevant_metrics:
                return {'error': 'No metrics available for specified time period'}
            
            # Calculate statistics
            cpu_values = [m.cpu_percent for m in relevant_metrics]
            memory_values = [m.memory_percent for m in relevant_metrics]
            
            report = {
                'time_period_hours': hours,
                'data_points': len(relevant_metrics),
                'cpu_stats': {
                    'average': sum(cpu_values) / len(cpu_values),
                    'max': max(cpu_values),
                    'min': min(cpu_values),
                    'current': cpu_values[-1] if cpu_values else 0
                },
                'memory_stats': {
                    'average': sum(memory_values) / len(memory_values),
                    'max': max(memory_values),
                    'min': min(memory_values),
                    'current': memory_values[-1] if memory_values else 0
                },
                'service_uptime': {
                    name: health.uptime_percent
                    for name, health in self.service_health.items()
                },
                'performance_grade': self._calculate_performance_grade(relevant_metrics),
                'recommendations': self._generate_performance_recommendations(relevant_metrics)
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return {'error': str(e)}
    
    def _calculate_performance_grade(self, metrics: List[SystemMetrics]) -> str:
        """Calculate overall performance grade."""
        
        if not metrics:
            return 'N/A'
        
        # Calculate average resource usage
        avg_cpu = sum(m.cpu_percent for m in metrics) / len(metrics)
        avg_memory = sum(m.memory_percent for m in metrics) / len(metrics)
        
        # Calculate service health score
        healthy_services = sum(1 for h in self.service_health.values() if h.status == 'healthy')
        total_services = len(self.service_health)
        service_score = (healthy_services / total_services * 100) if total_services > 0 else 100
        
        # Calculate overall score
        resource_score = 100 - max(avg_cpu, avg_memory)  # Higher usage = lower score
        overall_score = (resource_score + service_score) / 2
        
        if overall_score >= 90:
            return 'A'
        elif overall_score >= 80:
            return 'B'
        elif overall_score >= 70:
            return 'C'
        elif overall_score >= 60:
            return 'D'
        else:
            return 'F'
    
    def _generate_performance_recommendations(self, metrics: List[SystemMetrics]) -> List[str]:
        """Generate performance improvement recommendations."""
        
        recommendations = []
        
        if not metrics:
            return recommendations
        
        avg_cpu = sum(m.cpu_percent for m in metrics) / len(metrics)
        avg_memory = sum(m.memory_percent for m in metrics) / len(metrics)
        latest_disk = metrics[-1].disk_usage_percent
        
        # CPU recommendations
        if avg_cpu > 70:
            recommendations.append("Consider optimizing CPU-intensive processes or scaling compute resources")
        
        # Memory recommendations
        if avg_memory > 75:
            recommendations.append("Monitor memory usage patterns and consider memory optimization")
        
        # Disk recommendations
        if latest_disk > 85:
            recommendations.append("Disk usage is high - consider cleanup or expanding storage")
        
        # Service recommendations
        unhealthy_services = [name for name, health in self.service_health.items() if health.status != 'healthy']
        if unhealthy_services:
            recommendations.append(f"Address issues with services: {', '.join(unhealthy_services)}")
        
        return recommendations
    
    def export_metrics(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Export metrics data for external analysis."""
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        relevant_metrics = [m for m in self.metrics_history if m.timestamp > cutoff_time]
        
        exported_data = []
        for metric in relevant_metrics:
            exported_data.append({
                'timestamp': metric.timestamp.isoformat(),
                'cpu_percent': metric.cpu_percent,
                'memory_percent': metric.memory_percent,
                'disk_usage_percent': metric.disk_usage_percent,
                'network_bytes_sent': metric.network_bytes_sent,
                'network_bytes_recv': metric.network_bytes_recv,
                'active_processes': metric.active_processes,
                'system_uptime': metric.system_uptime
            })
        
        return exported_data