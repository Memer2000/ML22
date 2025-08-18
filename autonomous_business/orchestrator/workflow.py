"""
Workflow management for autonomous business operations.
"""

import logging
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import json

logger = logging.getLogger(__name__)


class WorkflowStatus(Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class StepStatus(Enum):
    """Workflow step status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class WorkflowStep:
    """Represents a single step in a workflow."""
    step_id: str
    name: str
    description: str
    handler: Callable
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    timeout: int = 300  # 5 minutes default
    retry_count: int = 3
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time: float = 0.0


@dataclass
class Workflow:
    """Represents a complete workflow."""
    workflow_id: str
    name: str
    description: str
    steps: List[WorkflowStep]
    status: WorkflowStatus = WorkflowStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_execution_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class WorkflowManager:
    """Manages workflow creation, execution, and monitoring."""
    
    def __init__(self):
        """Initialize workflow manager."""
        self.workflows: Dict[str, Workflow] = {}
        self.active_workflows: Dict[str, asyncio.Task] = {}
        self.workflow_history: List[Workflow] = []
        self.max_history_size = 100
        
        # Predefined workflow templates
        self.workflow_templates = {
            'autonomous_cycle': self._create_autonomous_cycle_workflow,
            'opportunity_discovery': self._create_opportunity_discovery_workflow,
            'content_creation': self._create_content_creation_workflow,
            'campaign_optimization': self._create_campaign_optimization_workflow,
            'performance_analysis': self._create_performance_analysis_workflow
        }
        
        logger.info("WorkflowManager initialized")
    
    def create_workflow(
        self, 
        name: str, 
        description: str, 
        steps: List[WorkflowStep],
        workflow_id: Optional[str] = None
    ) -> str:
        """
        Create a new workflow.
        
        Args:
            name: Workflow name
            description: Workflow description
            steps: List of workflow steps
            workflow_id: Optional custom workflow ID
        
        Returns:
            Workflow ID
        """
        try:
            if not workflow_id:
                workflow_id = f"workflow_{int(datetime.now().timestamp() * 1000)}"
            
            # Validate workflow
            validation_result = self._validate_workflow(steps)
            if not validation_result['is_valid']:
                raise ValueError(f"Workflow validation failed: {validation_result['errors']}")
            
            # Create workflow
            workflow = Workflow(
                workflow_id=workflow_id,
                name=name,
                description=description,
                steps=steps
            )
            
            self.workflows[workflow_id] = workflow
            
            logger.info(f"Created workflow '{name}' with ID {workflow_id} ({len(steps)} steps)")
            
            return workflow_id
            
        except Exception as e:
            logger.error(f"Error creating workflow: {e}")
            raise
    
    def create_workflow_from_template(
        self, 
        template_name: str, 
        parameters: Dict[str, Any] = None
    ) -> str:
        """
        Create workflow from predefined template.
        
        Args:
            template_name: Name of workflow template
            parameters: Template parameters
        
        Returns:
            Workflow ID
        """
        try:
            if template_name not in self.workflow_templates:
                raise ValueError(f"Unknown workflow template: {template_name}")
            
            template_func = self.workflow_templates[template_name]
            workflow_data = template_func(parameters or {})
            
            return self.create_workflow(
                name=workflow_data['name'],
                description=workflow_data['description'],
                steps=workflow_data['steps']
            )
            
        except Exception as e:
            logger.error(f"Error creating workflow from template '{template_name}': {e}")
            raise
    
    def _validate_workflow(self, steps: List[WorkflowStep]) -> Dict[str, Any]:
        """Validate workflow structure and dependencies."""
        
        errors = []
        warnings = []
        
        # Check for duplicate step IDs
        step_ids = [step.step_id for step in steps]
        if len(step_ids) != len(set(step_ids)):
            errors.append("Duplicate step IDs found")
        
        # Check dependencies
        for step in steps:
            for dep in step.dependencies:
                if dep not in step_ids:
                    errors.append(f"Step '{step.step_id}' depends on non-existent step '{dep}'")
        
        # Check for circular dependencies
        if self._has_circular_dependencies(steps):
            errors.append("Circular dependencies detected")
        
        # Check step handlers
        for step in steps:
            if not callable(step.handler):
                errors.append(f"Step '{step.step_id}' has invalid handler")
        
        # Performance warnings
        total_timeout = sum(step.timeout for step in steps)
        if total_timeout > 3600:  # 1 hour
            warnings.append(f"Total workflow timeout is {total_timeout}s, consider optimization")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _has_circular_dependencies(self, steps: List[WorkflowStep]) -> bool:
        """Check for circular dependencies in workflow steps."""
        
        # Build dependency graph
        graph = {step.step_id: step.dependencies for step in steps}
        
        # Use DFS to detect cycles
        visited = set()
        recursion_stack = set()
        
        def has_cycle(node):
            if node in recursion_stack:
                return True
            if node in visited:
                return False
            
            visited.add(node)
            recursion_stack.add(node)
            
            for neighbor in graph.get(node, []):
                if has_cycle(neighbor):
                    return True
            
            recursion_stack.remove(node)
            return False
        
        for step_id in graph:
            if step_id not in visited:
                if has_cycle(step_id):
                    return True
        
        return False
    
    async def execute_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """
        Execute a workflow asynchronously.
        
        Args:
            workflow_id: ID of workflow to execute
        
        Returns:
            Execution result
        """
        try:
            if workflow_id not in self.workflows:
                raise ValueError(f"Workflow {workflow_id} not found")
            
            workflow = self.workflows[workflow_id]
            
            if workflow.status != WorkflowStatus.PENDING:
                raise ValueError(f"Workflow {workflow_id} is not in pending state")
            
            logger.info(f"Starting workflow execution: {workflow.name}")
            
            # Update workflow status
            workflow.status = WorkflowStatus.RUNNING
            workflow.started_at = datetime.now()
            
            try:
                # Execute steps in dependency order
                execution_order = self._calculate_execution_order(workflow.steps)
                
                for step in execution_order:
                    await self._execute_step(step)
                    
                    if step.status == StepStatus.FAILED:
                        workflow.status = WorkflowStatus.FAILED
                        break
                
                # Mark workflow as completed if all steps succeeded
                if workflow.status == WorkflowStatus.RUNNING:
                    workflow.status = WorkflowStatus.COMPLETED
                
                workflow.completed_at = datetime.now()
                workflow.total_execution_time = (
                    workflow.completed_at - workflow.started_at
                ).total_seconds()
                
                # Add to history
                self._add_to_history(workflow)
                
                logger.info(
                    f"Workflow '{workflow.name}' completed with status: {workflow.status.value} "
                    f"in {workflow.total_execution_time:.2f}s"
                )
                
                return {
                    'workflow_id': workflow_id,
                    'status': workflow.status.value,
                    'execution_time': workflow.total_execution_time,
                    'steps_completed': len([s for s in workflow.steps if s.status == StepStatus.COMPLETED]),
                    'steps_failed': len([s for s in workflow.steps if s.status == StepStatus.FAILED])
                }
                
            except Exception as e:
                workflow.status = WorkflowStatus.FAILED
                workflow.completed_at = datetime.now()
                
                logger.error(f"Workflow execution failed: {e}")
                
                return {
                    'workflow_id': workflow_id,
                    'status': WorkflowStatus.FAILED.value,
                    'error': str(e)
                }
            
        except Exception as e:
            logger.error(f"Error executing workflow {workflow_id}: {e}")
            raise
    
    def _calculate_execution_order(self, steps: List[WorkflowStep]) -> List[WorkflowStep]:
        """Calculate the execution order based on dependencies."""
        
        # Topological sort
        visited = set()
        temp_visited = set()
        result = []
        
        step_map = {step.step_id: step for step in steps}
        
        def visit(step_id):
            if step_id in temp_visited:
                raise ValueError("Circular dependency detected")
            
            if step_id not in visited:
                temp_visited.add(step_id)
                
                step = step_map[step_id]
                for dep in step.dependencies:
                    if dep in step_map:
                        visit(dep)
                
                temp_visited.remove(step_id)
                visited.add(step_id)
                result.append(step)
        
        for step in steps:
            if step.step_id not in visited:
                visit(step.step_id)
        
        return result
    
    async def _execute_step(self, step: WorkflowStep):
        """Execute a single workflow step."""
        
        try:
            logger.info(f"Executing step: {step.name}")
            
            step.status = StepStatus.RUNNING
            step.started_at = datetime.now()
            
            # Check dependencies
            dependencies_met = self._check_step_dependencies(step)
            if not dependencies_met:
                step.status = StepStatus.SKIPPED
                step.error = "Dependencies not met"
                return
            
            # Execute step with timeout
            try:
                result = await asyncio.wait_for(
                    self._run_step_handler(step),
                    timeout=step.timeout
                )
                
                step.result = result
                step.status = StepStatus.COMPLETED
                
            except asyncio.TimeoutError:
                step.status = StepStatus.FAILED
                step.error = f"Step timed out after {step.timeout}s"
                
            except Exception as e:
                step.status = StepStatus.FAILED
                step.error = str(e)
                
                # Retry logic
                if hasattr(step, '_retry_count'):
                    step._retry_count += 1
                else:
                    step._retry_count = 1
                
                if step._retry_count <= step.retry_count:
                    logger.warning(f"Retrying step {step.name} (attempt {step._retry_count})")
                    await asyncio.sleep(2 ** step._retry_count)  # Exponential backoff
                    await self._execute_step(step)
                    return
            
            step.completed_at = datetime.now()
            step.execution_time = (step.completed_at - step.started_at).total_seconds()
            
            logger.info(
                f"Step '{step.name}' completed with status: {step.status.value} "
                f"in {step.execution_time:.2f}s"
            )
            
        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            logger.error(f"Error executing step '{step.name}': {e}")
    
    def _check_step_dependencies(self, step: WorkflowStep) -> bool:
        """Check if step dependencies are satisfied."""
        
        # Find the workflow containing this step
        workflow = None
        for wf in self.workflows.values():
            if step in wf.steps:
                workflow = wf
                break
        
        if not workflow:
            return True  # No workflow context, assume dependencies met
        
        step_map = {s.step_id: s for s in workflow.steps}
        
        for dep_id in step.dependencies:
            if dep_id in step_map:
                dep_step = step_map[dep_id]
                if dep_step.status != StepStatus.COMPLETED:
                    return False
        
        return True
    
    async def _run_step_handler(self, step: WorkflowStep):
        """Run the step handler function."""
        
        if asyncio.iscoroutinefunction(step.handler):
            return await step.handler(**step.parameters)
        else:
            return step.handler(**step.parameters)
    
    def _add_to_history(self, workflow: Workflow):
        """Add completed workflow to history."""
        
        self.workflow_history.append(workflow)
        
        # Maintain history size
        if len(self.workflow_history) > self.max_history_size:
            self.workflow_history = self.workflow_history[-self.max_history_size//2:]
    
    def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific workflow."""
        
        if workflow_id not in self.workflows:
            return None
        
        workflow = self.workflows[workflow_id]
        
        step_summary = {}
        for status in StepStatus:
            step_summary[status.value] = len([s for s in workflow.steps if s.status == status])
        
        return {
            'workflow_id': workflow_id,
            'name': workflow.name,
            'status': workflow.status.value,
            'created_at': workflow.created_at.isoformat(),
            'started_at': workflow.started_at.isoformat() if workflow.started_at else None,
            'completed_at': workflow.completed_at.isoformat() if workflow.completed_at else None,
            'execution_time': workflow.total_execution_time,
            'step_summary': step_summary,
            'total_steps': len(workflow.steps)
        }
    
    def list_workflows(self, status_filter: Optional[WorkflowStatus] = None) -> List[Dict[str, Any]]:
        """List all workflows with optional status filter."""
        
        workflows = list(self.workflows.values())
        
        if status_filter:
            workflows = [w for w in workflows if w.status == status_filter]
        
        # Sort by creation time (newest first)
        workflows.sort(key=lambda w: w.created_at, reverse=True)
        
        return [self.get_workflow_status(w.workflow_id) for w in workflows]
    
    def cancel_workflow(self, workflow_id: str) -> bool:
        """Cancel a running workflow."""
        
        try:
            if workflow_id not in self.workflows:
                return False
            
            workflow = self.workflows[workflow_id]
            
            if workflow.status == WorkflowStatus.RUNNING:
                workflow.status = WorkflowStatus.CANCELLED
                workflow.completed_at = datetime.now()
                
                # Cancel any running steps
                for step in workflow.steps:
                    if step.status == StepStatus.RUNNING:
                        step.status = StepStatus.FAILED
                        step.error = "Workflow cancelled"
                
                logger.info(f"Cancelled workflow {workflow_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error cancelling workflow {workflow_id}: {e}")
            return False
    
    # Workflow template methods
    
    def _create_autonomous_cycle_workflow(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create the main autonomous business cycle workflow."""
        
        steps = [
            WorkflowStep(
                step_id="discover_opportunities",
                name="Discover Opportunities",
                description="Find and score new content opportunities",
                handler=self._placeholder_handler,
                parameters={'limit': parameters.get('opportunity_limit', 20)},
                timeout=300
            ),
            WorkflowStep(
                step_id="generate_content",
                name="Generate Content",
                description="Create content for selected opportunities",
                handler=self._placeholder_handler,
                parameters={'content_types': parameters.get('content_types', ['blog_post'])},
                dependencies=["discover_opportunities"],
                timeout=600
            ),
            WorkflowStep(
                step_id="optimize_marketing",
                name="Optimize Marketing",
                description="Create and optimize marketing campaigns",
                handler=self._placeholder_handler,
                parameters={'budget': parameters.get('marketing_budget', 100)},
                dependencies=["generate_content"],
                timeout=300
            ),
            WorkflowStep(
                step_id="analyze_performance",
                name="Analyze Performance",
                description="Analyze system performance and generate insights",
                handler=self._placeholder_handler,
                parameters={},
                dependencies=["optimize_marketing"],
                timeout=180
            ),
            WorkflowStep(
                step_id="apply_learning",
                name="Apply Learning",
                description="Apply machine learning insights to improve system",
                handler=self._placeholder_handler,
                parameters={},
                dependencies=["analyze_performance"],
                timeout=120
            )
        ]
        
        return {
            'name': 'Autonomous Business Cycle',
            'description': 'Complete autonomous business optimization cycle',
            'steps': steps
        }
    
    def _create_opportunity_discovery_workflow(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create opportunity discovery workflow."""
        
        steps = [
            WorkflowStep(
                step_id="collect_trends",
                name="Collect Trending Data",
                description="Collect trending keywords from all sources",
                handler=self._placeholder_handler,
                parameters={'sources': parameters.get('sources', ['google_trends', 'ecommerce'])},
                timeout=120
            ),
            WorkflowStep(
                step_id="score_opportunities",
                name="Score Opportunities",
                description="Score and rank discovered opportunities",
                handler=self._placeholder_handler,
                parameters={'scoring_weights': parameters.get('scoring_weights', {})},
                dependencies=["collect_trends"],
                timeout=180
            ),
            WorkflowStep(
                step_id="filter_opportunities",
                name="Filter Opportunities",
                description="Filter opportunities based on criteria",
                handler=self._placeholder_handler,
                parameters={
                    'min_confidence': parameters.get('min_confidence', 0.6),
                    'max_competition': parameters.get('max_competition', 0.8)
                },
                dependencies=["score_opportunities"],
                timeout=60
            )
        ]
        
        return {
            'name': 'Opportunity Discovery',
            'description': 'Discover and evaluate new content opportunities',
            'steps': steps
        }
    
    def _create_content_creation_workflow(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create content creation workflow."""
        
        steps = [
            WorkflowStep(
                step_id="select_opportunities",
                name="Select Opportunities",
                description="Select top opportunities for content creation",
                handler=self._placeholder_handler,
                parameters={'limit': parameters.get('content_limit', 5)},
                timeout=60
            ),
            WorkflowStep(
                step_id="generate_content",
                name="Generate Content",
                description="Generate AI content for selected opportunities",
                handler=self._placeholder_handler,
                parameters={'content_types': parameters.get('content_types', ['blog_post'])},
                dependencies=["select_opportunities"],
                timeout=900
            ),
            WorkflowStep(
                step_id="review_compliance",
                name="Review Compliance",
                description="Check content for compliance issues",
                handler=self._placeholder_handler,
                parameters={},
                dependencies=["generate_content"],
                timeout=300
            ),
            WorkflowStep(
                step_id="optimize_seo",
                name="Optimize SEO",
                description="Optimize content for search engines",
                handler=self._placeholder_handler,
                parameters={},
                dependencies=["review_compliance"],
                timeout=180
            )
        ]
        
        return {
            'name': 'Content Creation',
            'description': 'Create and optimize content for opportunities',
            'steps': steps
        }
    
    def _create_campaign_optimization_workflow(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create campaign optimization workflow."""
        
        steps = [
            WorkflowStep(
                step_id="analyze_campaigns",
                name="Analyze Campaign Performance",
                description="Analyze current campaign performance",
                handler=self._placeholder_handler,
                parameters={},
                timeout=180
            ),
            WorkflowStep(
                step_id="optimize_bids",
                name="Optimize Bidding",
                description="Optimize campaign bidding strategies",
                handler=self._placeholder_handler,
                parameters={'optimization_target': parameters.get('target', 'roi')},
                dependencies=["analyze_campaigns"],
                timeout=300
            ),
            WorkflowStep(
                step_id="adjust_budgets",
                name="Adjust Budgets",
                description="Adjust campaign budgets based on performance",
                handler=self._placeholder_handler,
                parameters={'max_increase': parameters.get('max_budget_increase', 0.2)},
                dependencies=["optimize_bids"],
                timeout=120
            ),
            WorkflowStep(
                step_id="pause_underperformers",
                name="Pause Underperforming Campaigns",
                description="Pause campaigns with poor ROI",
                handler=self._placeholder_handler,
                parameters={'roi_threshold': parameters.get('min_roi', 1.2)},
                dependencies=["adjust_budgets"],
                timeout=60
            )
        ]
        
        return {
            'name': 'Campaign Optimization',
            'description': 'Optimize marketing campaigns for better performance',
            'steps': steps
        }
    
    def _create_performance_analysis_workflow(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create performance analysis workflow."""
        
        steps = [
            WorkflowStep(
                step_id="collect_metrics",
                name="Collect Performance Metrics",
                description="Collect system performance metrics",
                handler=self._placeholder_handler,
                parameters={'time_period': parameters.get('analysis_period', 30)},
                timeout=120
            ),
            WorkflowStep(
                step_id="analyze_trends",
                name="Analyze Trends",
                description="Analyze performance trends and patterns",
                handler=self._placeholder_handler,
                parameters={},
                dependencies=["collect_metrics"],
                timeout=300
            ),
            WorkflowStep(
                step_id="generate_insights",
                name="Generate Insights",
                description="Generate actionable insights from analysis",
                handler=self._placeholder_handler,
                parameters={},
                dependencies=["analyze_trends"],
                timeout=180
            ),
            WorkflowStep(
                step_id="create_recommendations",
                name="Create Recommendations",
                description="Create optimization recommendations",
                handler=self._placeholder_handler,
                parameters={},
                dependencies=["generate_insights"],
                timeout=120
            )
        ]
        
        return {
            'name': 'Performance Analysis',
            'description': 'Analyze system performance and generate recommendations',
            'steps': steps
        }
    
    async def _placeholder_handler(self, **kwargs):
        """Placeholder handler for workflow steps."""
        # This would be replaced with actual implementation
        await asyncio.sleep(1)  # Simulate work
        return {"status": "success", "parameters": kwargs}