#!/usr/bin/env python3
"""
Advanced system monitoring for the Autonomous Business System.

This module provides:
1. Real-time system health monitoring
2. Performance metrics collection
3. Resource usage tracking
4. Alert generation and notification
5. System optimization recommendations
"""

import asyncio
import psutil
import time
import json
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

from ..shared.logging_config import PerformanceLogger, AuditLogger


@dataclass
class SystemMetrics:
    """System performance metrics snapshot."""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    memory_available_mb: float
    disk_usage_percent: float
    disk_free_gb: float
    active_processes: int
    network_bytes_sent: int
    network_bytes_recv: int
    uptime_hours: float


@dataclass
class ComponentHealth:
    """Individual component health status."""
    component_name: str
    status: str  # 'healthy', 'warning', 'critical', 'unknown'
    last_heartbeat: str
    response_time_ms: float
    error_count: int
    performance_score: float  # 0-100


@dataclass
class SystemAlert:
    """System alert information."""
    alert_id: str
    alert_type: str
    severity: str  # 'low', 'medium', 'high', 'critical'
    message: str
    component: str
    timestamp: str
    acknowledged: bool = False
    resolved: bool = False


class MetricsCollector:
    """Collects and stores system metrics."""
    
    def __init__(self, retention_hours: int = 24):
        self.retention_hours = retention_hours
        self.metrics_history: List[SystemMetrics] = []
        self.start_time = time.time()
        
        # Get baseline network stats
        net_io = psutil.net_io_counters()
        self.baseline_bytes_sent = net_io.bytes_sent
        self.baseline_bytes_recv = net_io.bytes_recv
    
    def collect_current_metrics(self) -> SystemMetrics:
        """Collect current system metrics."""
        # CPU and memory
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        # Disk usage for current directory
        disk = psutil.disk_usage('.')
        
        # Network I/O
        net_io = psutil.net_io_counters()
        
        # Process count
        active_processes = len(psutil.pids())
        
        # System uptime
        uptime_seconds = time.time() - self.start_time
        uptime_hours = uptime_seconds / 3600
        
        metrics = SystemMetrics(
            timestamp=datetime.now().isoformat(),
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            memory_available_mb=memory.available / (1024 * 1024),
            disk_usage_percent=disk.percent,
            disk_free_gb=disk.free / (1024 * 1024 * 1024),
            active_processes=active_processes,
            network_bytes_sent=net_io.bytes_sent - self.baseline_bytes_sent,
            network_bytes_recv=net_io.bytes_recv - self.baseline_bytes_recv,
            uptime_hours=uptime_hours
        )
        
        # Store in history
        self.metrics_history.append(metrics)
        
        # Clean up old metrics
        self._cleanup_old_metrics()
        
        return metrics
    
    def _cleanup_old_metrics(self) -> None:
        """Remove metrics older than retention period."""
        cutoff_time = datetime.now() - timedelta(hours=self.retention_hours)
        
        self.metrics_history = [
            m for m in self.metrics_history
            if datetime.fromisoformat(m.timestamp) >= cutoff_time
        ]
    
    def get_metrics_summary(self, hours_back: int = 1) -> Dict[str, Any]:
        """Get statistical summary of metrics for the specified period."""
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        recent_metrics = [
            m for m in self.metrics_history
            if datetime.fromisoformat(m.timestamp) >= cutoff_time
        ]
        
        if not recent_metrics:
            return {"error": "No metrics available for the specified period"}
        
        # Calculate statistics
        cpu_values = [m.cpu_percent for m in recent_metrics]
        memory_values = [m.memory_percent for m in recent_metrics]
        
        return {
            "period_hours": hours_back,
            "data_points": len(recent_metrics),
            "cpu_stats": {
                "average": statistics.mean(cpu_values),
                "max": max(cpu_values),
                "min": min(cpu_values),
                "std_dev": statistics.stdev(cpu_values) if len(cpu_values) > 1 else 0
            },
            "memory_stats": {
                "average": statistics.mean(memory_values),
                "max": max(memory_values),
                "min": min(memory_values),
                "std_dev": statistics.stdev(memory_values) if len(memory_values) > 1 else 0
            },
            "latest_metrics": asdict(recent_metrics[-1]) if recent_metrics else None
        }


class HealthChecker:
    """Monitors health of individual system components."""
    
    def __init__(self):
        self.components: Dict[str, ComponentHealth] = {}
        self.health_checks: Dict[str, Callable] = {}
        
    def register_component(self, component_name: str, 
                         health_check_func: Optional[Callable] = None) -> None:
        """Register a component for health monitoring."""
        self.components[component_name] = ComponentHealth(
            component_name=component_name,
            status="unknown",
            last_heartbeat=datetime.now().isoformat(),
            response_time_ms=0.0,
            error_count=0,
            performance_score=100.0
        )
        
        if health_check_func:
            self.health_checks[component_name] = health_check_func
    
    async def check_component_health(self, component_name: str) -> ComponentHealth:
        """Check health of a specific component."""
        if component_name not in self.components:
            self.register_component(component_name)
        
        component = self.components[component_name]
        
        # If we have a custom health check function, use it
        if component_name in self.health_checks:
            try:
                start_time = time.time()
                health_result = await self._run_health_check(
                    self.health_checks[component_name]
                )
                response_time = (time.time() - start_time) * 1000
                
                component.last_heartbeat = datetime.now().isoformat()
                component.response_time_ms = response_time
                component.status = health_result.get("status", "unknown")
                component.performance_score = health_result.get("performance_score", 50.0)
                
            except Exception as e:
                component.status = "critical"
                component.error_count += 1
                component.performance_score = max(0, component.performance_score - 10)
        else:
            # Default health check - just update heartbeat
            component.last_heartbeat = datetime.now().isoformat()
            component.status = "healthy"
        
        return component
    
    async def _run_health_check(self, health_check_func: Callable) -> Dict[str, Any]:
        """Run a component's health check function."""
        if asyncio.iscoroutinefunction(health_check_func):
            return await health_check_func()
        else:
            return health_check_func()
    
    async def check_all_components(self) -> Dict[str, ComponentHealth]:
        """Check health of all registered components."""
        results = {}
        
        for component_name in self.components:
            results[component_name] = await self.check_component_health(component_name)
        
        return results
    
    def get_overall_health_score(self) -> float:
        """Calculate overall system health score (0-100)."""
        if not self.components:
            return 100.0
        
        total_score = sum(component.performance_score 
                         for component in self.components.values())
        return total_score / len(self.components)


class AlertManager:
    """Manages system alerts and notifications."""
    
    def __init__(self, audit_logger: AuditLogger):
        self.audit_logger = audit_logger
        self.alerts: List[SystemAlert] = []
        self.alert_handlers: List[Callable] = []
        
        # Default thresholds
        self.thresholds = {
            "cpu_percent": 80.0,
            "memory_percent": 85.0,
            "disk_usage_percent": 90.0,
            "response_time_ms": 5000.0,
            "error_rate_percent": 5.0
        }
    
    def set_thresholds(self, thresholds: Dict[str, float]) -> None:
        """Update alert thresholds."""
        self.thresholds.update(thresholds)
    
    def add_alert_handler(self, handler: Callable) -> None:
        """Add a custom alert handler function."""
        self.alert_handlers.append(handler)
    
    def check_metrics_alerts(self, metrics: SystemMetrics) -> List[SystemAlert]:
        """Check metrics against thresholds and generate alerts."""
        alerts = []
        
        # CPU usage alert
        if metrics.cpu_percent > self.thresholds["cpu_percent"]:
            alert = SystemAlert(
                alert_id=f"cpu_high_{int(time.time())}",
                alert_type="high_cpu_usage",
                severity="high" if metrics.cpu_percent > 90 else "medium",
                message=f"High CPU usage: {metrics.cpu_percent:.1f}%",
                component="system",
                timestamp=datetime.now().isoformat()
            )
            alerts.append(alert)
        
        # Memory usage alert
        if metrics.memory_percent > self.thresholds["memory_percent"]:
            alert = SystemAlert(
                alert_id=f"memory_high_{int(time.time())}",
                alert_type="high_memory_usage",
                severity="high" if metrics.memory_percent > 95 else "medium",
                message=f"High memory usage: {metrics.memory_percent:.1f}%",
                component="system",
                timestamp=datetime.now().isoformat()
            )
            alerts.append(alert)
        
        # Disk usage alert
        if metrics.disk_usage_percent > self.thresholds["disk_usage_percent"]:
            alert = SystemAlert(
                alert_id=f"disk_high_{int(time.time())}",
                alert_type="high_disk_usage",
                severity="critical" if metrics.disk_usage_percent > 95 else "high",
                message=f"High disk usage: {metrics.disk_usage_percent:.1f}%",
                component="system",
                timestamp=datetime.now().isoformat()
            )
            alerts.append(alert)
        
        # Low memory available alert
        if metrics.memory_available_mb < 1024:  # Less than 1GB available
            alert = SystemAlert(
                alert_id=f"memory_low_{int(time.time())}",
                alert_type="low_memory_available",
                severity="high",
                message=f"Low available memory: {metrics.memory_available_mb:.0f}MB",
                component="system",
                timestamp=datetime.now().isoformat()
            )
            alerts.append(alert)
        
        return alerts
    
    def check_component_alerts(self, component: ComponentHealth) -> List[SystemAlert]:
        """Check component health and generate alerts."""
        alerts = []
        
        # Component status alerts
        if component.status == "critical":
            alert = SystemAlert(
                alert_id=f"component_critical_{component.component_name}_{int(time.time())}",
                alert_type="component_critical",
                severity="critical",
                message=f"Component {component.component_name} is in critical state",
                component=component.component_name,
                timestamp=datetime.now().isoformat()
            )
            alerts.append(alert)
        
        elif component.status == "warning":
            alert = SystemAlert(
                alert_id=f"component_warning_{component.component_name}_{int(time.time())}",
                alert_type="component_warning",
                severity="medium",
                message=f"Component {component.component_name} is in warning state",
                component=component.component_name,
                timestamp=datetime.now().isoformat()
            )
            alerts.append(alert)
        
        # Response time alerts
        if component.response_time_ms > self.thresholds["response_time_ms"]:
            alert = SystemAlert(
                alert_id=f"response_time_{component.component_name}_{int(time.time())}",
                alert_type="slow_response",
                severity="medium",
                message=f"Slow response from {component.component_name}: {component.response_time_ms:.0f}ms",
                component=component.component_name,
                timestamp=datetime.now().isoformat()
            )
            alerts.append(alert)
        
        return alerts
    
    async def process_alerts(self, alerts: List[SystemAlert]) -> None:
        """Process and handle alerts."""
        for alert in alerts:
            # Add to alerts list
            self.alerts.append(alert)
            
            # Log to audit logger
            self.audit_logger.log_security_event(
                event_type=alert.alert_type,
                severity=alert.severity,
                details={
                    "alert_id": alert.alert_id,
                    "component": alert.component,
                    "message": alert.message
                }
            )
            
            # Call custom alert handlers
            for handler in self.alert_handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(alert)
                    else:
                        handler(alert)
                except Exception as e:
                    logging.error(f"Alert handler failed: {e}")
    
    def get_active_alerts(self) -> List[SystemAlert]:
        """Get all active (unresolved) alerts."""
        return [alert for alert in self.alerts if not alert.resolved]
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Mark an alert as resolved."""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.resolved = True
                return True
        return False


class SystemMonitor:
    """Main system monitoring coordinator."""
    
    def __init__(self, monitoring_interval: int = 60):
        self.monitoring_interval = monitoring_interval
        self.is_monitoring = False
        
        # Initialize components
        self.metrics_collector = MetricsCollector()
        self.health_checker = HealthChecker()
        self.alert_manager = AlertManager(AuditLogger())
        
        # Performance and audit loggers
        self.performance_logger = PerformanceLogger()
        self.logger = logging.getLogger('autonomous_business.monitor')
        
        # Monitoring task
        self.monitoring_task: Optional[asyncio.Task] = None
    
    async def start_monitoring(self) -> None:
        """Start continuous system monitoring."""
        if self.is_monitoring:
            self.logger.warning("Monitoring is already running")
            return
        
        self.is_monitoring = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("System monitoring started")
    
    async def stop_monitoring(self) -> None:
        """Stop system monitoring."""
        self.is_monitoring = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("System monitoring stopped")
    
    async def _monitoring_loop(self) -> None:
        """Main monitoring loop."""
        while self.is_monitoring:
            try:
                # Collect system metrics
                metrics = self.metrics_collector.collect_current_metrics()
                
                # Log performance metrics
                self.performance_logger.log_resource_usage(
                    component="system",
                    cpu_percent=metrics.cpu_percent,
                    memory_mb=metrics.memory_available_mb
                )
                
                # Check component health
                component_health = await self.health_checker.check_all_components()
                
                # Check for alerts
                metric_alerts = self.alert_manager.check_metrics_alerts(metrics)
                component_alerts = []
                
                for component in component_health.values():
                    component_alerts.extend(
                        self.alert_manager.check_component_alerts(component)
                    )
                
                # Process all alerts
                all_alerts = metric_alerts + component_alerts
                if all_alerts:
                    await self.alert_manager.process_alerts(all_alerts)
                
                # Wait for next monitoring cycle
                await asyncio.sleep(self.monitoring_interval)
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    def register_component(self, component_name: str, 
                         health_check_func: Optional[Callable] = None) -> None:
        """Register a component for monitoring."""
        self.health_checker.register_component(component_name, health_check_func)
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current system status."""
        # Get latest metrics
        if self.metrics_collector.metrics_history:
            latest_metrics = self.metrics_collector.metrics_history[-1]
        else:
            latest_metrics = self.metrics_collector.collect_current_metrics()
        
        # Get overall health
        overall_health = self.health_checker.get_overall_health_score()
        
        # Get active alerts
        active_alerts = self.alert_manager.get_active_alerts()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "is_monitoring": self.is_monitoring,
            "system_metrics": asdict(latest_metrics),
            "overall_health": overall_health,
            "component_count": len(self.health_checker.components),
            "active_alerts": len(active_alerts),
            "alert_summary": {
                "critical": len([a for a in active_alerts if a.severity == "critical"]),
                "high": len([a for a in active_alerts if a.severity == "high"]),
                "medium": len([a for a in active_alerts if a.severity == "medium"]),
                "low": len([a for a in active_alerts if a.severity == "low"])
            }
        }
    
    def get_performance_report(self, hours: int = 24) -> Dict[str, Any]:
        """Generate performance report for the specified period."""
        # Get metrics summary
        metrics_summary = self.metrics_collector.get_metrics_summary(hours)
        
        if "error" in metrics_summary:
            return metrics_summary
        
        # Calculate performance grade
        cpu_avg = metrics_summary["cpu_stats"]["average"]
        memory_avg = metrics_summary["memory_stats"]["average"]
        
        if cpu_avg < 50 and memory_avg < 70:
            performance_grade = "Excellent"
        elif cpu_avg < 70 and memory_avg < 80:
            performance_grade = "Good"
        elif cpu_avg < 85 and memory_avg < 90:
            performance_grade = "Fair"
        else:
            performance_grade = "Poor"
        
        # Generate recommendations
        recommendations = []
        if cpu_avg > 80:
            recommendations.append("Consider optimizing CPU-intensive operations")
        if memory_avg > 85:
            recommendations.append("Monitor memory usage and consider increasing available memory")
        if metrics_summary["cpu_stats"]["std_dev"] > 20:
            recommendations.append("CPU usage is highly variable; investigate workload patterns")
        
        return {
            **metrics_summary,
            "performance_grade": performance_grade,
            "recommendations": recommendations,
            "overall_health_score": self.health_checker.get_overall_health_score()
        }


# Example usage and testing
if __name__ == "__main__":
    async def test_monitoring():
        # Initialize monitor
        monitor = SystemMonitor(monitoring_interval=5)  # 5 seconds for testing
        
        # Example component health check
        async def example_component_health():
            return {
                "status": "healthy",
                "performance_score": 95.0
            }
        
        # Register a test component
        monitor.register_component("test_component", example_component_health)
        
        # Start monitoring
        print("Starting system monitoring...")
        await monitor.start_monitoring()
        
        # Let it run for a bit
        await asyncio.sleep(15)
        
        # Get status
        status = monitor.get_current_status()
        print(f"System Status: {status['overall_health']:.1f}% health")
        print(f"Active Alerts: {status['active_alerts']}")
        
        # Get performance report
        report = monitor.get_performance_report(hours=1)
        print(f"Performance Grade: {report.get('performance_grade', 'N/A')}")
        
        # Stop monitoring
        await monitor.stop_monitoring()
        print("Monitoring stopped")
    
    # Run the test
    asyncio.run(test_monitoring())