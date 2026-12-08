from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import uuid

class RouterDecision(BaseModel):
    intent: str
    required_tools: List[str]
    source_ids: List[str]
    routing_reason: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)

class ExecutionPlanStep(BaseModel):
    step_id: str
    tool_id: str
    source_ids: List[str]
    parameters: Dict[str, Any] = Field(default_factory=dict)
    optional: bool = False

class ExecutionPlan(BaseModel):
    steps: List[ExecutionPlanStep]

class ToolRunRecord(BaseModel):
    tool_run_id: str
    tool_id: str
    status: str
    result_payload: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    evidence_ids: List[str] = Field(default_factory=list)

class ExecutionState(BaseModel):
    execution_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    investigation_id: str
    user_id: str
    query: str
    authorized_sources: List[str] = Field(default_factory=list)
    
    router_decision: Optional[RouterDecision] = None
    execution_plan: Optional[ExecutionPlan] = None
    
    current_step_index: int = 0
    tool_runs: List[ToolRunRecord] = Field(default_factory=list)
    evidence_ids: List[str] = Field(default_factory=list)
    
    finding_id: Optional[str] = None
    status: str = "RECEIVED"
    
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    
    # Internal context for multi-turn if needed
    context_budget: int = 10000
