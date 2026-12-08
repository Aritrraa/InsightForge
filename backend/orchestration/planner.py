import uuid
from typing import List
from orchestration.state import RouterDecision, ExecutionPlan, ExecutionPlanStep

class Planner:
    def create_plan(self, decision: RouterDecision) -> ExecutionPlan:
        steps: List[ExecutionPlanStep] = []
        
        # Parallel execution is safe here for reading tools
        for tool_id in decision.required_tools:
            # Bind all router sources to the tool for simplicity
            # (In a more complex implementation, we'd bind specific sources to specific tools based on file_type)
            steps.append(ExecutionPlanStep(
                step_id=str(uuid.uuid4()),
                tool_id=tool_id,
                source_ids=decision.source_ids,
                parameters=decision.parameters
            ))
            
        return ExecutionPlan(steps=steps)
