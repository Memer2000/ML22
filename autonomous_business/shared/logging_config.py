#!/usr/bin/env python3
"""
Comprehensive logging configuration for the Autonomous Business System.

This module provides:
1. Structured logging with JSON formatting
2. Component-specific loggers
3. Performance tracking
4. Audit trail functionality
5. Log rotation and archival
"""

import logging
import logging.handlers
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class LogEntry:
    """Structured log entry for audit trails."""
    timestamp: str
    level: str
    logger: str
    message: str
    component: str
    action: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add extra fields if present
        if hasattr(record, 'component'):
            log_entry['component'] = record.component
        if hasattr(record, 'action'):
            log_entry['action'] = record.action
        if hasattr(record, 'user_id'):
            log_entry['user_id'] = record.user_id
        if hasattr(record, 'session_id'):
            log_entry['session_id'] = record.session_id
        if hasattr(record, 'metadata'):
            log_entry['metadata'] = record.metadata
        if hasattr(record, 'performance_data'):
            log_entry['performance'] = record.performance_data
            
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
            
        return json.dumps(log_entry, default=str)


class AuditLogger:
    """Specialized logger for audit trails and compliance."""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Create audit-specific logger
        self.audit_logger = logging.getLogger('autonomous_business.audit')
        self.audit_logger.setLevel(logging.INFO)
        
        # Remove existing handlers to avoid duplication
        self.audit_logger.handlers.clear()
        
        # Create audit log file handler with rotation
        audit_file = self.log_dir / "audit.log"
        audit_handler = logging.handlers.RotatingFileHandler(
            audit_file,
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=10
        )
        audit_handler.setFormatter(JSONFormatter())
        self.audit_logger.addHandler(audit_handler)
        
        # Prevent propagation to parent loggers
        self.audit_logger.propagate = False
    
    def log_action(self, action: str, component: str, details: Dict[str, Any] = None,
                   user_id: str = None, session_id: str = None) -> None:
        """Log an auditable action."""
        self.audit_logger.info(
            f"Action: {action}",
            extra={
                'component': component,
                'action': action,
                'user_id': user_id,
                'session_id': session_id,
                'metadata': details or {}
            }
        )
    
    def log_system_event(self, event: str, component: str, 
                        details: Dict[str, Any] = None) -> None:
        """Log a system event."""
        self.audit_logger.info(
            f"System Event: {event}",
            extra={
                'component': component,
                'action': 'system_event',
                'metadata': {
                    'event_type': event,
                    **(details or {})
                }
            }
        )
    
    def log_compliance_check(self, check_type: str, result: bool, 
                           details: Dict[str, Any] = None) -> None:
        """Log compliance checking results."""
        level = logging.INFO if result else logging.WARNING
        self.audit_logger.log(
            level,
            f"Compliance Check: {check_type} - {'PASSED' if result else 'FAILED'}",
            extra={
                'component': 'compliance',
                'action': 'compliance_check',
                'metadata': {
                    'check_type': check_type,
                    'result': result,
                    **(details or {})
                }
            }
        )
    
    def log_security_event(self, event_type: str, severity: str,
                          details: Dict[str, Any] = None) -> None:
        """Log security-related events."""
        level_map = {
            'low': logging.INFO,
            'medium': logging.WARNING,
            'high': logging.ERROR,
            'critical': logging.CRITICAL
        }
        level = level_map.get(severity.lower(), logging.WARNING)
        
        self.audit_logger.log(
            level,
            f"Security Event: {event_type}",
            extra={
                'component': 'security',
                'action': 'security_event',
                'metadata': {
                    'event_type': event_type,
                    'severity': severity,
                    **(details or {})
                }
            }
        )


class PerformanceLogger:
    """Logger for performance metrics and monitoring."""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Create performance-specific logger
        self.perf_logger = logging.getLogger('autonomous_business.performance')
        self.perf_logger.setLevel(logging.INFO)
        
        # Remove existing handlers
        self.perf_logger.handlers.clear()
        
        # Create performance log file handler
        perf_file = self.log_dir / "performance.log"
        perf_handler = logging.handlers.RotatingFileHandler(
            perf_file,
            maxBytes=100 * 1024 * 1024,  # 100MB
            backupCount=5
        )
        perf_handler.setFormatter(JSONFormatter())
        self.perf_logger.addHandler(perf_handler)
        
        self.perf_logger.propagate = False
    
    def log_execution_time(self, component: str, operation: str, 
                          execution_time: float, metadata: Dict[str, Any] = None) -> None:
        """Log execution time for operations."""
        self.perf_logger.info(
            f"Execution Time: {component}.{operation} - {execution_time:.3f}s",
            extra={
                'component': component,
                'action': 'execution_time',
                'performance_data': {
                    'operation': operation,
                    'execution_time_seconds': execution_time,
                    'timestamp': datetime.now().isoformat()
                },
                'metadata': metadata or {}
            }
        )
    
    def log_resource_usage(self, component: str, cpu_percent: float,
                          memory_mb: float, metadata: Dict[str, Any] = None) -> None:
        """Log resource usage metrics."""
        self.perf_logger.info(
            f"Resource Usage: {component} - CPU: {cpu_percent:.1f}%, Memory: {memory_mb:.1f}MB",
            extra={
                'component': component,
                'action': 'resource_usage',
                'performance_data': {
                    'cpu_percent': cpu_percent,
                    'memory_mb': memory_mb,
                    'timestamp': datetime.now().isoformat()
                },
                'metadata': metadata or {}
            }
        )
    
    def log_business_metric(self, metric_name: str, value: float,
                           component: str, metadata: Dict[str, Any] = None) -> None:
        """Log business performance metrics."""
        self.perf_logger.info(
            f"Business Metric: {metric_name} = {value}",
            extra={
                'component': component,
                'action': 'business_metric',
                'performance_data': {
                    'metric_name': metric_name,
                    'value': value,
                    'timestamp': datetime.now().isoformat()
                },
                'metadata': metadata or {}
            }
        )


class LoggingManager:
    """Central logging manager for the entire system."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.log_dir = Path(config.get('log_dir', 'logs'))
        self.log_dir.mkdir(exist_ok=True)
        
        # Initialize specialized loggers
        self.audit_logger = AuditLogger(str(self.log_dir))
        self.performance_logger = PerformanceLogger(str(self.log_dir))
        
        # Configure root logger
        self._configure_root_logger()
        
        # Configure component loggers
        self._configure_component_loggers()
    
    def _configure_root_logger(self) -> None:
        """Configure the root logger."""
        root_logger = logging.getLogger()
        root_logger.setLevel(self.config.get('log_level', 'INFO'))
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(self.config.get('console_log_level', 'INFO'))
        root_logger.addHandler(console_handler)
        
        # Main log file handler
        main_log_file = self.log_dir / "autonomous_business.log"
        file_handler = logging.handlers.RotatingFileHandler(
            main_log_file,
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=10
        )
        file_handler.setFormatter(JSONFormatter())
        file_handler.setLevel(self.config.get('file_log_level', 'DEBUG'))
        root_logger.addHandler(file_handler)
        
        # Error log file handler
        error_log_file = self.log_dir / "errors.log"
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5
        )
        error_handler.setFormatter(JSONFormatter())
        error_handler.setLevel(logging.ERROR)
        root_logger.addHandler(error_handler)
    
    def _configure_component_loggers(self) -> None:
        """Configure component-specific loggers."""
        components = [
            'autonomous_business.orchestrator',
            'autonomous_business.opportunity_finder',
            'autonomous_business.content_generator',
            'autonomous_business.marketing_optimizer',
            'autonomous_business.analytics',
            'autonomous_business.plugins'
        ]
        
        for component in components:
            logger = logging.getLogger(component)
            logger.setLevel(self.config.get('log_level', 'INFO'))
            
            # Component-specific log file
            component_name = component.split('.')[-1]
            component_log_file = self.log_dir / f"{component_name}.log"
            
            component_handler = logging.handlers.RotatingFileHandler(
                component_log_file,
                maxBytes=25 * 1024 * 1024,  # 25MB
                backupCount=3
            )
            component_handler.setFormatter(JSONFormatter())
            logger.addHandler(component_handler)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get a logger with the specified name."""
        return logging.getLogger(name)
    
    def get_audit_logger(self) -> AuditLogger:
        """Get the audit logger."""
        return self.audit_logger
    
    def get_performance_logger(self) -> PerformanceLogger:
        """Get the performance logger."""
        return self.performance_logger
    
    def shutdown(self) -> None:
        """Shutdown all logging handlers."""
        logging.shutdown()


def setup_logging(config: Dict[str, Any]) -> LoggingManager:
    """Setup comprehensive logging for the autonomous business system."""
    return LoggingManager(config)


# Example usage and testing
if __name__ == "__main__":
    # Test configuration
    test_config = {
        'log_level': 'DEBUG',
        'console_log_level': 'INFO',
        'file_log_level': 'DEBUG',
        'log_dir': 'test_logs'
    }
    
    # Setup logging
    logging_manager = setup_logging(test_config)
    
    # Test main logger
    logger = logging_manager.get_logger('test_component')
    logger.info("Test log message")
    logger.warning("Test warning message")
    logger.error("Test error message")
    
    # Test audit logger
    audit_logger = logging_manager.get_audit_logger()
    audit_logger.log_action(
        action="test_action",
        component="test_component",
        details={"test_key": "test_value"}
    )
    audit_logger.log_compliance_check(
        check_type="affiliate_disclosure",
        result=True,
        details={"content_id": "test_123"}
    )
    audit_logger.log_security_event(
        event_type="plugin_execution",
        severity="low",
        details={"plugin_name": "test_plugin"}
    )
    
    # Test performance logger
    perf_logger = logging_manager.get_performance_logger()
    perf_logger.log_execution_time(
        component="test_component",
        operation="test_operation",
        execution_time=1.234
    )
    perf_logger.log_resource_usage(
        component="test_component",
        cpu_percent=45.6,
        memory_mb=256.7
    )
    perf_logger.log_business_metric(
        metric_name="revenue_generated",
        value=123.45,
        component="marketing_optimizer"
    )
    
    print("Logging test completed. Check the test_logs directory for output files.")