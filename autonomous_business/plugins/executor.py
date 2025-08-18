"""
Plugin executor for safe execution of validated plugins.
"""

import logging
import time
import traceback
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime
import threading
import queue
import signal
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class ExecutionTimeout(Exception):
    """Exception raised when plugin execution times out."""
    pass


class PluginExecutor:
    """Safe executor for validated plugins."""
    
    def __init__(
        self, 
        default_timeout: int = 30,
        max_concurrent_executions: int = 3
    ):
        """
        Initialize plugin executor.
        
        Args:
            default_timeout: Default execution timeout in seconds
            max_concurrent_executions: Maximum concurrent plugin executions
        """
        self.default_timeout = default_timeout
        self.max_concurrent_executions = max_concurrent_executions
        
        # Execution tracking
        self.active_executions = {}
        self.execution_history = []
        self.max_history_size = 1000
        
        # Thread pool for concurrent execution
        self.execution_queue = queue.Queue()
        self.worker_threads = []
        self.shutdown_event = threading.Event()
        
        # Initialize worker threads
        for i in range(max_concurrent_executions):
            worker = threading.Thread(target=self._execution_worker, daemon=True)
            worker.start()
            self.worker_threads.append(worker)
        
        logger.info(f"PluginExecutor initialized with {max_concurrent_executions} workers")
    
    def execute_plugin(
        self, 
        plugin_code: str,
        plugin_function: str,
        parameters: Dict[str, Any] = None,
        timeout: Optional[int] = None,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Execute a plugin function safely.
        
        Args:
            plugin_code: The plugin source code
            plugin_function: Name of function to execute
            parameters: Parameters to pass to the function
            timeout: Execution timeout in seconds
            context: Additional context for execution
        
        Returns:
            Execution result dictionary
        """
        execution_id = f"exec_{int(time.time() * 1000)}"
        start_time = time.time()
        
        try:
            parameters = parameters or {}
            timeout = timeout or self.default_timeout
            context = context or {}
            
            logger.info(f"Starting plugin execution {execution_id}")
            
            # Create execution environment
            execution_env = self._create_execution_environment(context)
            
            # Execute plugin with timeout
            with self._timeout_context(timeout):
                result = self._execute_plugin_code(
                    plugin_code, 
                    plugin_function, 
                    parameters, 
                    execution_env
                )
            
            execution_time = time.time() - start_time
            
            # Create execution record
            execution_record = {
                'execution_id': execution_id,
                'plugin_function': plugin_function,
                'parameters': parameters,
                'result': result,
                'execution_time': execution_time,
                'status': 'success',
                'timestamp': datetime.now(),
                'error': None
            }
            
            # Add to history
            self._add_execution_record(execution_record)
            
            logger.info(f"Plugin execution {execution_id} completed successfully in {execution_time:.3f}s")
            
            return {
                'success': True,
                'result': result,
                'execution_time': execution_time,
                'execution_id': execution_id
            }
            
        except ExecutionTimeout:
            execution_time = time.time() - start_time
            error_msg = f"Plugin execution timed out after {timeout}s"
            
            execution_record = {
                'execution_id': execution_id,
                'plugin_function': plugin_function,
                'parameters': parameters,
                'result': None,
                'execution_time': execution_time,
                'status': 'timeout',
                'timestamp': datetime.now(),
                'error': error_msg
            }
            
            self._add_execution_record(execution_record)
            
            logger.error(f"Plugin execution {execution_id} timed out")
            
            return {
                'success': False,
                'error': error_msg,
                'execution_time': execution_time,
                'execution_id': execution_id
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Plugin execution failed: {str(e)}"
            error_traceback = traceback.format_exc()
            
            execution_record = {
                'execution_id': execution_id,
                'plugin_function': plugin_function,
                'parameters': parameters,
                'result': None,
                'execution_time': execution_time,
                'status': 'error',
                'timestamp': datetime.now(),
                'error': error_msg,
                'traceback': error_traceback
            }
            
            self._add_execution_record(execution_record)
            
            logger.error(f"Plugin execution {execution_id} failed: {e}")
            
            return {
                'success': False,
                'error': error_msg,
                'execution_time': execution_time,
                'execution_id': execution_id
            }
    
    def _create_execution_environment(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a safe execution environment for plugins."""
        
        # Create restricted environment
        env = {
            '__builtins__': {
                # Safe built-in functions
                'abs': abs, 'all': all, 'any': any, 'bool': bool,
                'dict': dict, 'enumerate': enumerate, 'filter': filter,
                'float': float, 'int': int, 'len': len, 'list': list,
                'map': map, 'max': max, 'min': min, 'range': range,
                'round': round, 'set': set, 'sorted': sorted, 'str': str,
                'sum': sum, 'tuple': tuple, 'type': type, 'zip': zip,
                
                # Safe modules
                'datetime': datetime,
                'json': __import__('json'),
                'math': __import__('math'),
                're': __import__('re'),
            },
            
            # Plugin context
            'plugin_context': context,
            
            # Utility functions
            'log': self._plugin_logger,
            'get_timestamp': lambda: datetime.now(),
            'sleep': self._safe_sleep,
        }
        
        return env
    
    def _plugin_logger(self, message: str, level: str = 'info'):
        """Safe logging function for plugins."""
        log_func = getattr(logger, level.lower(), logger.info)
        log_func(f"[PLUGIN] {message}")
    
    def _safe_sleep(self, seconds: float):
        """Safe sleep function with maximum limit."""
        max_sleep = 5.0  # Maximum 5 seconds
        sleep_time = min(seconds, max_sleep)
        time.sleep(sleep_time)
    
    @contextmanager
    def _timeout_context(self, timeout: int):
        """Context manager for execution timeout."""
        
        def timeout_handler(signum, frame):
            raise ExecutionTimeout(f"Execution timed out after {timeout} seconds")
        
        # Set up timeout
        old_handler = signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(timeout)
        
        try:
            yield
        finally:
            # Clean up timeout
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old_handler)
    
    def _execute_plugin_code(
        self, 
        plugin_code: str,
        plugin_function: str,
        parameters: Dict[str, Any],
        execution_env: Dict[str, Any]
    ) -> Any:
        """Execute plugin code in restricted environment."""
        
        try:
            # Compile the plugin code
            compiled_code = compile(plugin_code, '<plugin>', 'exec')
            
            # Execute in restricted environment
            exec(compiled_code, execution_env)
            
            # Get the target function
            if plugin_function not in execution_env:
                raise ValueError(f"Function '{plugin_function}' not found in plugin")
            
            target_function = execution_env[plugin_function]
            
            if not callable(target_function):
                raise ValueError(f"'{plugin_function}' is not callable")
            
            # Execute the function
            result = target_function(**parameters)
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing plugin code: {e}")
            raise
    
    def _add_execution_record(self, record: Dict[str, Any]):
        """Add execution record to history."""
        
        self.execution_history.append(record)
        
        # Maintain history size limit
        if len(self.execution_history) > self.max_history_size:
            self.execution_history = self.execution_history[-self.max_history_size//2:]
    
    def _execution_worker(self):
        """Worker thread for executing plugins."""
        
        while not self.shutdown_event.is_set():
            try:
                # Get execution task from queue (with timeout)
                task = self.execution_queue.get(timeout=1.0)
                
                if task is None:  # Shutdown signal
                    break
                
                # Execute the task
                plugin_code, plugin_function, parameters, timeout, context, result_callback = task
                
                result = self.execute_plugin(
                    plugin_code, plugin_function, parameters, timeout, context
                )
                
                # Call result callback if provided
                if result_callback:
                    result_callback(result)
                
                self.execution_queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Worker thread error: {e}")
    
    def execute_plugin_async(
        self,
        plugin_code: str,
        plugin_function: str,
        parameters: Dict[str, Any] = None,
        timeout: Optional[int] = None,
        context: Dict[str, Any] = None,
        callback: Optional[Callable] = None
    ) -> str:
        """
        Execute plugin asynchronously.
        
        Args:
            plugin_code: The plugin source code
            plugin_function: Name of function to execute
            parameters: Parameters to pass to the function
            timeout: Execution timeout in seconds
            context: Additional context for execution
            callback: Callback function for results
        
        Returns:
            Execution ID for tracking
        """
        execution_id = f"async_exec_{int(time.time() * 1000)}"
        
        # Add task to queue
        task = (plugin_code, plugin_function, parameters, timeout, context, callback)
        self.execution_queue.put(task)
        
        logger.info(f"Queued async plugin execution {execution_id}")
        
        return execution_id
    
    def get_execution_history(
        self, 
        limit: int = 50,
        status_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get execution history.
        
        Args:
            limit: Maximum number of records to return
            status_filter: Filter by execution status
        
        Returns:
            List of execution records
        """
        history = self.execution_history
        
        if status_filter:
            history = [r for r in history if r['status'] == status_filter]
        
        # Sort by timestamp (most recent first)
        history.sort(key=lambda r: r['timestamp'], reverse=True)
        
        return history[:limit]
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics."""
        
        if not self.execution_history:
            return {
                'total_executions': 0,
                'success_rate': 0.0,
                'average_execution_time': 0.0,
                'timeout_rate': 0.0,
                'error_rate': 0.0
            }
        
        total = len(self.execution_history)
        successful = len([r for r in self.execution_history if r['status'] == 'success'])
        timeouts = len([r for r in self.execution_history if r['status'] == 'timeout'])
        errors = len([r for r in self.execution_history if r['status'] == 'error'])
        
        total_time = sum(r['execution_time'] for r in self.execution_history)
        avg_time = total_time / total if total > 0 else 0
        
        return {
            'total_executions': total,
            'successful_executions': successful,
            'failed_executions': timeouts + errors,
            'success_rate': (successful / total * 100) if total > 0 else 0,
            'timeout_rate': (timeouts / total * 100) if total > 0 else 0,
            'error_rate': (errors / total * 100) if total > 0 else 0,
            'average_execution_time': avg_time,
            'queue_size': self.execution_queue.qsize()
        }
    
    def clear_execution_history(self):
        """Clear execution history."""
        self.execution_history.clear()
        logger.info("Cleared plugin execution history")
    
    def shutdown(self):
        """Shutdown the plugin executor."""
        
        logger.info("Shutting down plugin executor...")
        
        # Signal shutdown
        self.shutdown_event.set()
        
        # Add shutdown signals to queue for each worker
        for _ in self.worker_threads:
            self.execution_queue.put(None)
        
        # Wait for workers to finish
        for worker in self.worker_threads:
            worker.join(timeout=5.0)
        
        logger.info("Plugin executor shutdown complete")
    
    def validate_execution_environment(self) -> Dict[str, Any]:
        """Validate the execution environment."""
        
        validation_result = {
            'is_valid': True,
            'issues': [],
            'worker_threads_active': 0,
            'queue_size': self.execution_queue.qsize(),
            'recent_executions': len([
                r for r in self.execution_history 
                if (datetime.now() - r['timestamp']).total_seconds() < 3600  # Last hour
            ])
        }
        
        # Check worker threads
        active_workers = sum(1 for t in self.worker_threads if t.is_alive())
        validation_result['worker_threads_active'] = active_workers
        
        if active_workers < len(self.worker_threads):
            validation_result['issues'].append(
                f"Only {active_workers}/{len(self.worker_threads)} worker threads active"
            )
            validation_result['is_valid'] = False
        
        # Check queue size
        if self.execution_queue.qsize() > 50:
            validation_result['issues'].append("Execution queue is getting large")
        
        # Check for recent failures
        recent_failures = len([
            r for r in self.execution_history[-20:]  # Last 20 executions
            if r['status'] in ['error', 'timeout']
        ])
        
        if recent_failures > 10:
            validation_result['issues'].append("High failure rate in recent executions")
        
        return validation_result