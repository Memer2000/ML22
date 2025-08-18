"""
Scheduler for automated workflow execution and system maintenance.
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum

# Note: crontab would be imported in production: from crontab import CronTab

logger = logging.getLogger(__name__)


class ScheduleType(Enum):
    """Types of schedule configurations."""
    INTERVAL = "interval"
    CRON = "cron"
    ONE_TIME = "one_time"
    CONDITIONAL = "conditional"


@dataclass
class ScheduledTask:
    """Represents a scheduled task."""
    task_id: str
    name: str
    description: str
    schedule_type: ScheduleType
    schedule_config: Dict[str, Any]
    task_function: Callable
    parameters: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    run_count: int = 0
    failure_count: int = 0
    max_failures: int = 5
    timeout: int = 3600  # 1 hour default
    metadata: Dict[str, Any] = field(default_factory=dict)


class WorkflowScheduler:
    """Scheduler for autonomous workflow execution."""
    
    def __init__(self, timezone: str = "UTC"):
        """
        Initialize workflow scheduler.
        
        Args:
            timezone: Timezone for scheduling
        """
        self.timezone = timezone
        self.scheduled_tasks: Dict[str, ScheduledTask] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.scheduler_task: Optional[asyncio.Task] = None
        self.is_running = False
        
        # Performance metrics
        self.scheduler_stats = {
            'tasks_executed': 0,
            'tasks_failed': 0,
            'total_execution_time': 0.0,
            'last_maintenance': None,
            'uptime_start': datetime.now()
        }
        
        logger.info("WorkflowScheduler initialized")
    
    def schedule_task(
        self,
        task_id: str,
        name: str,
        task_function: Callable,
        schedule_config: Dict[str, Any],
        schedule_type: ScheduleType = ScheduleType.INTERVAL,
        parameters: Dict[str, Any] = None,
        description: str = "",
        timeout: int = 3600
    ) -> bool:
        """
        Schedule a new task.
        
        Args:
            task_id: Unique task identifier
            name: Human-readable task name
            task_function: Function to execute
            schedule_config: Schedule configuration
            schedule_type: Type of schedule
            parameters: Parameters to pass to task function
            description: Task description
            timeout: Task timeout in seconds
        
        Returns:
            True if task scheduled successfully
        """
        try:
            # Validate schedule configuration
            if not self._validate_schedule_config(schedule_type, schedule_config):
                logger.error(f"Invalid schedule configuration for task {task_id}")
                return False
            
            # Create scheduled task
            task = ScheduledTask(
                task_id=task_id,
                name=name,
                description=description,
                schedule_type=schedule_type,
                schedule_config=schedule_config,
                task_function=task_function,
                parameters=parameters or {},
                timeout=timeout
            )
            
            # Calculate next run time
            task.next_run = self._calculate_next_run(task)
            
            # Add to scheduled tasks
            self.scheduled_tasks[task_id] = task
            
            logger.info(f"Scheduled task '{name}' ({task_id}) to run at {task.next_run}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error scheduling task {task_id}: {e}")
            return False
    
    def schedule_workflow(
        self,
        workflow_template: str,
        schedule_config: Dict[str, Any],
        schedule_type: ScheduleType = ScheduleType.INTERVAL,
        parameters: Dict[str, Any] = None,
        task_id: Optional[str] = None
    ) -> bool:
        """
        Schedule a workflow template for execution.
        
        Args:
            workflow_template: Name of workflow template
            schedule_config: Schedule configuration
            schedule_type: Type of schedule
            parameters: Workflow parameters
            task_id: Optional custom task ID
        
        Returns:
            True if workflow scheduled successfully
        """
        try:
            if not task_id:
                task_id = f"workflow_{workflow_template}_{int(datetime.now().timestamp())}"
            
            # Create task function that creates and executes workflow
            async def workflow_task(**kwargs):
                # This would integrate with WorkflowManager
                logger.info(f"Executing scheduled workflow: {workflow_template}")
                
                # Placeholder for actual workflow execution
                await asyncio.sleep(1)
                
                return {
                    'status': 'completed',
                    'workflow_template': workflow_template,
                    'parameters': kwargs
                }
            
            return self.schedule_task(
                task_id=task_id,
                name=f"Workflow: {workflow_template}",
                task_function=workflow_task,
                schedule_config=schedule_config,
                schedule_type=schedule_type,
                parameters=parameters or {},
                description=f"Scheduled execution of {workflow_template} workflow",
                timeout=7200  # 2 hours for workflows
            )
            
        except Exception as e:
            logger.error(f"Error scheduling workflow {workflow_template}: {e}")
            return False
    
    def _validate_schedule_config(self, schedule_type: ScheduleType, config: Dict[str, Any]) -> bool:
        """Validate schedule configuration."""
        
        try:
            if schedule_type == ScheduleType.INTERVAL:
                # Interval scheduling requires 'seconds' or time units
                required_fields = ['seconds']
                if 'seconds' not in config:
                    # Check for alternative time specifications
                    time_fields = ['minutes', 'hours', 'days']
                    if not any(field in config for field in time_fields):
                        return False
                
                # Validate minimum interval (prevent too frequent execution)
                total_seconds = config.get('seconds', 0)
                total_seconds += config.get('minutes', 0) * 60
                total_seconds += config.get('hours', 0) * 3600
                total_seconds += config.get('days', 0) * 86400
                
                if total_seconds < 60:  # Minimum 1 minute
                    logger.warning("Schedule interval too short, minimum 1 minute required")
                    return False
                
            elif schedule_type == ScheduleType.CRON:
                # Cron scheduling requires 'expression'
                if 'expression' not in config:
                    return False
                
                # Validate cron expression (simplified validation)
                try:
                    # Basic cron expression validation (5 parts)
                    parts = config['expression'].split()
                    if len(parts) != 5:
                        return False
                    # In production, use proper cron library validation
                except Exception:
                    return False
                
            elif schedule_type == ScheduleType.ONE_TIME:
                # One-time scheduling requires 'datetime'
                if 'datetime' not in config:
                    return False
                
                # Validate datetime is in the future
                exec_time = config['datetime']
                if isinstance(exec_time, str):
                    exec_time = datetime.fromisoformat(exec_time)
                
                if exec_time <= datetime.now():
                    return False
                
            elif schedule_type == ScheduleType.CONDITIONAL:
                # Conditional scheduling requires 'condition' function
                if 'condition' not in config:
                    return False
                
                if not callable(config['condition']):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating schedule config: {e}")
            return False
    
    def _calculate_next_run(self, task: ScheduledTask) -> datetime:
        """Calculate next run time for a task."""
        
        try:
            now = datetime.now()
            
            if task.schedule_type == ScheduleType.INTERVAL:
                config = task.schedule_config
                
                # Calculate interval in seconds
                interval_seconds = config.get('seconds', 0)
                interval_seconds += config.get('minutes', 0) * 60
                interval_seconds += config.get('hours', 0) * 3600
                interval_seconds += config.get('days', 0) * 86400
                
                if task.last_run:
                    return task.last_run + timedelta(seconds=interval_seconds)
                else:
                    return now + timedelta(seconds=interval_seconds)
                
            elif task.schedule_type == ScheduleType.CRON:
                # Simplified cron scheduling - in production use proper cron library
                # For now, default to daily execution
                return now + timedelta(days=1)
                
            elif task.schedule_type == ScheduleType.ONE_TIME:
                exec_time = task.schedule_config['datetime']
                if isinstance(exec_time, str):
                    return datetime.fromisoformat(exec_time)
                return exec_time
                
            elif task.schedule_type == ScheduleType.CONDITIONAL:
                # For conditional tasks, check every 5 minutes
                return now + timedelta(minutes=5)
            
            return now + timedelta(hours=24)  # Default to daily
            
        except Exception as e:
            logger.error(f"Error calculating next run for task {task.task_id}: {e}")
            return datetime.now() + timedelta(hours=24)
    
    async def start_scheduler(self):
        """Start the scheduler loop."""
        
        if self.is_running:
            logger.warning("Scheduler is already running")
            return
        
        self.is_running = True
        self.scheduler_stats['uptime_start'] = datetime.now()
        
        logger.info("Starting workflow scheduler")
        
        # Start main scheduler loop
        self.scheduler_task = asyncio.create_task(self._scheduler_loop())
        
        # Schedule maintenance tasks
        await self._schedule_maintenance_tasks()
    
    async def stop_scheduler(self):
        """Stop the scheduler."""
        
        logger.info("Stopping workflow scheduler")
        
        self.is_running = False
        
        # Cancel scheduler task
        if self.scheduler_task:
            self.scheduler_task.cancel()
            try:
                await self.scheduler_task
            except asyncio.CancelledError:
                pass
        
        # Cancel running tasks
        for task_id, task in list(self.running_tasks.items()):
            logger.info(f"Cancelling running task: {task_id}")
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        self.running_tasks.clear()
        
        logger.info("Scheduler stopped")
    
    async def _scheduler_loop(self):
        """Main scheduler loop."""
        
        try:
            while self.is_running:
                await self._process_scheduled_tasks()
                await self._cleanup_completed_tasks()
                
                # Sleep for 30 seconds before next check
                await asyncio.sleep(30)
                
        except asyncio.CancelledError:
            logger.info("Scheduler loop cancelled")
        except Exception as e:
            logger.error(f"Error in scheduler loop: {e}")
    
    async def _process_scheduled_tasks(self):
        """Process tasks that are due for execution."""
        
        now = datetime.now()
        
        for task_id, task in list(self.scheduled_tasks.items()):
            try:
                if not task.enabled:
                    continue
                
                if task.next_run and now >= task.next_run:
                    # Check if task should run based on conditions
                    if await self._should_task_run(task):
                        await self._execute_task(task)
                    
                    # Calculate next run time
                    if task.schedule_type != ScheduleType.ONE_TIME:
                        task.next_run = self._calculate_next_run(task)
                    else:
                        # Remove one-time tasks after execution
                        task.enabled = False
                
            except Exception as e:
                logger.error(f"Error processing scheduled task {task_id}: {e}")
    
    async def _should_task_run(self, task: ScheduledTask) -> bool:
        """Check if a task should run based on its conditions."""
        
        try:
            # Check failure threshold
            if task.failure_count >= task.max_failures:
                logger.warning(f"Task {task.task_id} disabled due to too many failures")
                task.enabled = False
                return False
            
            # Check if already running
            if task.task_id in self.running_tasks:
                logger.debug(f"Task {task.task_id} already running, skipping")
                return False
            
            # Check conditional execution
            if task.schedule_type == ScheduleType.CONDITIONAL:
                condition_func = task.schedule_config.get('condition')
                if condition_func:
                    try:
                        if asyncio.iscoroutinefunction(condition_func):
                            should_run = await condition_func()
                        else:
                            should_run = condition_func()
                        
                        if not should_run:
                            logger.debug(f"Conditional task {task.task_id} condition not met")
                            return False
                    except Exception as e:
                        logger.error(f"Error evaluating condition for task {task.task_id}: {e}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking if task {task.task_id} should run: {e}")
            return False
    
    async def _execute_task(self, task: ScheduledTask):
        """Execute a scheduled task."""
        
        try:
            logger.info(f"Executing scheduled task: {task.name}")
            
            # Create task execution coroutine
            task_coro = self._run_task_with_timeout(task)
            
            # Start task execution
            execution_task = asyncio.create_task(task_coro)
            self.running_tasks[task.task_id] = execution_task
            
            # Don't await here - let it run asynchronously
            
        except Exception as e:
            logger.error(f"Error starting task execution for {task.task_id}: {e}")
    
    async def _run_task_with_timeout(self, task: ScheduledTask):
        """Run task with timeout handling."""
        
        start_time = datetime.now()
        
        try:
            # Execute task with timeout
            if asyncio.iscoroutinefunction(task.task_function):
                result = await asyncio.wait_for(
                    task.task_function(**task.parameters),
                    timeout=task.timeout
                )
            else:
                # Run synchronous function in thread pool
                result = await asyncio.get_event_loop().run_in_executor(
                    None, 
                    lambda: task.task_function(**task.parameters)
                )
            
            # Update task statistics
            execution_time = (datetime.now() - start_time).total_seconds()
            task.last_run = start_time
            task.run_count += 1
            
            # Update scheduler statistics
            self.scheduler_stats['tasks_executed'] += 1
            self.scheduler_stats['total_execution_time'] += execution_time
            
            logger.info(f"Task {task.name} completed successfully in {execution_time:.2f}s")
            
            return result
            
        except asyncio.TimeoutError:
            logger.error(f"Task {task.task_id} timed out after {task.timeout}s")
            task.failure_count += 1
            self.scheduler_stats['tasks_failed'] += 1
            
        except Exception as e:
            logger.error(f"Task {task.task_id} failed: {e}")
            task.failure_count += 1
            self.scheduler_stats['tasks_failed'] += 1
            
        finally:
            # Remove from running tasks
            if task.task_id in self.running_tasks:
                del self.running_tasks[task.task_id]
    
    async def _cleanup_completed_tasks(self):
        """Clean up completed task references."""
        
        completed_tasks = []
        
        for task_id, task in self.running_tasks.items():
            if task.done():
                completed_tasks.append(task_id)
        
        for task_id in completed_tasks:
            del self.running_tasks[task_id]
    
    async def _schedule_maintenance_tasks(self):
        """Schedule system maintenance tasks."""
        
        # Daily system health check
        self.schedule_task(
            task_id="daily_health_check",
            name="Daily Health Check",
            task_function=self._health_check_task,
            schedule_config={'hours': 24},
            schedule_type=ScheduleType.INTERVAL,
            description="Daily system health and performance check"
        )
        
        # Weekly cleanup
        self.schedule_task(
            task_id="weekly_cleanup",
            name="Weekly Cleanup",
            task_function=self._cleanup_task,
            schedule_config={'days': 7},
            schedule_type=ScheduleType.INTERVAL,
            description="Weekly system cleanup and optimization"
        )
        
        # Autonomous business cycle (can be customized)
        self.schedule_task(
            task_id="autonomous_cycle",
            name="Autonomous Business Cycle",
            task_function=self._autonomous_cycle_task,
            schedule_config={'hours': 6},  # Every 6 hours
            schedule_type=ScheduleType.INTERVAL,
            description="Main autonomous business optimization cycle"
        )
    
    async def _health_check_task(self):
        """System health check task."""
        logger.info("Running daily health check")
        
        # Placeholder for health check logic
        health_status = {
            'scheduler_uptime': (datetime.now() - self.scheduler_stats['uptime_start']).total_seconds(),
            'tasks_scheduled': len(self.scheduled_tasks),
            'tasks_running': len(self.running_tasks),
            'total_executions': self.scheduler_stats['tasks_executed'],
            'failure_rate': (
                self.scheduler_stats['tasks_failed'] / 
                max(1, self.scheduler_stats['tasks_executed'])
            ) * 100
        }
        
        logger.info(f"Health check completed: {health_status}")
        return health_status
    
    async def _cleanup_task(self):
        """System cleanup task."""
        logger.info("Running weekly cleanup")
        
        # Clean up old task data
        for task in self.scheduled_tasks.values():
            if task.failure_count >= task.max_failures and not task.enabled:
                # Reset failure count for disabled tasks (give them another chance)
                task.failure_count = 0
        
        # Update maintenance timestamp
        self.scheduler_stats['last_maintenance'] = datetime.now()
        
        return {"status": "cleanup_completed", "timestamp": datetime.now()}
    
    async def _autonomous_cycle_task(self):
        """Main autonomous business cycle task."""
        logger.info("Running autonomous business cycle")
        
        # This would integrate with the main orchestrator
        # For now, it's a placeholder
        
        cycle_result = {
            'cycle_start': datetime.now(),
            'opportunities_discovered': 0,
            'content_created': 0,
            'campaigns_optimized': 0,
            'performance_analyzed': True
        }
        
        return cycle_result
    
    def get_scheduler_status(self) -> Dict[str, Any]:
        """Get current scheduler status."""
        
        uptime = (datetime.now() - self.scheduler_stats['uptime_start']).total_seconds()
        
        task_summary = {}
        for task in self.scheduled_tasks.values():
            status = 'running' if task.task_id in self.running_tasks else ('enabled' if task.enabled else 'disabled')
            if status not in task_summary:
                task_summary[status] = 0
            task_summary[status] += 1
        
        return {
            'is_running': self.is_running,
            'uptime_seconds': uptime,
            'total_tasks': len(self.scheduled_tasks),
            'running_tasks': len(self.running_tasks),
            'task_summary': task_summary,
            'execution_stats': {
                'total_executed': self.scheduler_stats['tasks_executed'],
                'total_failed': self.scheduler_stats['tasks_failed'],
                'success_rate': (
                    (self.scheduler_stats['tasks_executed'] - self.scheduler_stats['tasks_failed']) /
                    max(1, self.scheduler_stats['tasks_executed']) * 100
                ),
                'avg_execution_time': (
                    self.scheduler_stats['total_execution_time'] /
                    max(1, self.scheduler_stats['tasks_executed'])
                )
            },
            'last_maintenance': self.scheduler_stats['last_maintenance'].isoformat() if self.scheduler_stats['last_maintenance'] else None
        }
    
    def list_scheduled_tasks(self) -> List[Dict[str, Any]]:
        """List all scheduled tasks."""
        
        tasks = []
        
        for task in self.scheduled_tasks.values():
            task_info = {
                'task_id': task.task_id,
                'name': task.name,
                'description': task.description,
                'schedule_type': task.schedule_type.value,
                'enabled': task.enabled,
                'next_run': task.next_run.isoformat() if task.next_run else None,
                'last_run': task.last_run.isoformat() if task.last_run else None,
                'run_count': task.run_count,
                'failure_count': task.failure_count,
                'is_running': task.task_id in self.running_tasks
            }
            tasks.append(task_info)
        
        return sorted(tasks, key=lambda t: t['next_run'] or '9999-12-31')
    
    def enable_task(self, task_id: str) -> bool:
        """Enable a scheduled task."""
        
        if task_id in self.scheduled_tasks:
            task = self.scheduled_tasks[task_id]
            task.enabled = True
            task.next_run = self._calculate_next_run(task)
            logger.info(f"Enabled task {task_id}")
            return True
        
        return False
    
    def disable_task(self, task_id: str) -> bool:
        """Disable a scheduled task."""
        
        if task_id in self.scheduled_tasks:
            self.scheduled_tasks[task_id].enabled = False
            logger.info(f"Disabled task {task_id}")
            return True
        
        return False
    
    def remove_task(self, task_id: str) -> bool:
        """Remove a scheduled task."""
        
        if task_id in self.scheduled_tasks:
            # Cancel if running
            if task_id in self.running_tasks:
                self.running_tasks[task_id].cancel()
                del self.running_tasks[task_id]
            
            del self.scheduled_tasks[task_id]
            logger.info(f"Removed task {task_id}")
            return True
        
        return False