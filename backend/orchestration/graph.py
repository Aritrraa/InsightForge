import os
import uuid
from typing import Dict, Any, TypedDict, Literal
import logging
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session
from orchestration.state import ExecutionState
from orchestration.router import Router
from orchestration.planner import Planner
from orchestration.executor import ToolExecutor
from orchestration.context_assembler import ContextAssembler
from orchestration.synthesizer import Synthesizer
from database.models import UploadedFile

logger = logging.getLogger(__name__)

def _resolve_api_key(provider: str, api_key: str) -> str:
    if api_key and api_key != "key":
        return api_key
    p = (provider or "groq").lower()
    if p == "groq":
        return os.getenv("DEFAULT_GROQ_API_KEY", "")
    elif p == "gemini":
        return os.getenv("DEFAULT_GEMINI_API_KEY", "")
    return ""

# LangGraph state is simply the framework-independent ExecutionState dict wrapper
class GraphState(TypedDict):
    state: ExecutionState
    provider: str
    api_key: str
    db: Session
    context_str: str

async def route_node(data: GraphState) -> GraphState:
    state = data["state"]
    db = data["db"]
    
    # Load sources
    sources = db.query(UploadedFile).filter(
        UploadedFile.id.in_([uuid.UUID(s) for s in state.authorized_sources])
    ).all()
    
    from tools.registry import registry
    available_tools = registry.discover_tools()
    
    resolved_key = _resolve_api_key(data["provider"], data["api_key"])
    router = Router(provider=data["provider"], api_key=resolved_key)
    decision = await router.route(state.query, sources, available_tools)
    
    state.router_decision = decision
    return data

async def plan_node(data: GraphState) -> GraphState:
    state = data["state"]
    planner = Planner()
    if state.router_decision:
        state.execution_plan = planner.create_plan(state.router_decision)
        state.status = "PLANNED"
    return data

async def execute_tools_node(data: GraphState) -> GraphState:
    state = data["state"]
    db = data["db"]
    
    executor = ToolExecutor(db)
    state = await executor.execute_plan(state)
    return data

async def assemble_context_node(data: GraphState) -> GraphState:
    state = data["state"]
    db = data["db"]
    
    assembler = ContextAssembler(db)
    context_str = assembler.assemble(state)
    
    data["context_str"] = context_str
    return data

async def synthesize_node(data: GraphState) -> GraphState:
    state = data["state"]
    db = data["db"]
    context_str = data.get("context_str", "")
    
    resolved_key = _resolve_api_key(data["provider"], data["api_key"])
    synthesizer = Synthesizer(db, provider=data["provider"], api_key=resolved_key)
    state = await synthesizer.synthesize(state, context_str)
    
    return data

# Edges
def should_continue(data: GraphState) -> Literal["assemble_context", "end"]:
    state = data["state"]
    if state.status == "FAILED" or not state.evidence_ids:
        return "end"
    return "assemble_context"

# Build Graph
builder = StateGraph(GraphState)

builder.add_node("route", route_node)
builder.add_node("plan", plan_node)
builder.add_node("execute_tools", execute_tools_node)
builder.add_node("assemble_context", assemble_context_node)
builder.add_node("synthesize", synthesize_node)

builder.set_entry_point("route")
builder.add_edge("route", "plan")
builder.add_edge("plan", "execute_tools")

# Conditional edge from execute_tools
builder.add_conditional_edges(
    "execute_tools",
    should_continue,
    {
        "assemble_context": "assemble_context",
        "end": END
    }
)

builder.add_edge("assemble_context", "synthesize")
builder.add_edge("synthesize", END)

orchestrator_graph = builder.compile()

async def run_investigation(
    db: Session, 
    provider: str, 
    api_key: str, 
    investigation_id: str, 
    user_id: str, 
    query: str, 
    authorized_sources: list[str],
    execution_id: str = None
) -> ExecutionState:
    """Entry point for testing and executing the full orchestration pipeline."""
    initial_state = ExecutionState(
        investigation_id=investigation_id,
        user_id=user_id,
        query=query,
        authorized_sources=authorized_sources,
        status="RECEIVED",
        execution_id=execution_id
    )
    
    inputs = {
        "state": initial_state,
        "provider": provider,
        "api_key": api_key,
        "db": db,
        "context_str": ""
    }
    
    output = await orchestrator_graph.ainvoke(inputs)
    return output["state"]
