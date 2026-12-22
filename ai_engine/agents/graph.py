"""
ShelfLife LangGraph Orchestrator
================================
Compiles the 3-node stateful pipeline:
    triage_agent -> (flash_special_agent | rescue_escalation_agent | END)
Includes a deterministic pure-Python fallback if ``langgraph`` is unavailable.
"""

from ai_engine.agents.flash_special_agent import run_flash_special_agent
from ai_engine.agents.rescue_agent import run_rescue_escalation_agent
from ai_engine.agents.state import ShelfLifeGraphState
from ai_engine.agents.triage_agent import run_triage_agent
from ai_engine.schemas import AgentPipelineResult, BatchForecastInput

try:
    from langgraph.graph import END, StateGraph
    HAS_LANGGRAPH = True
except ImportError:  # pragma: no cover
    END = None
    StateGraph = None
    HAS_LANGGRAPH = False


def _route_after_triage(state: ShelfLifeGraphState) -> str:
    tier = state.get("triage_tier", "HEALTHY")
    if tier == "TIER_1_FLASH_SPECIAL":
        return "flash_special"
    if tier == "TIER_2_RESCUE_ESCALATION":
        return "rescue_escalation"
    return "end"


def _build_compiled_graph():
    if not HAS_LANGGRAPH:
        return None
    workflow = StateGraph(ShelfLifeGraphState)
    workflow.add_node("triage", run_triage_agent)
    workflow.add_node("flash_special", run_flash_special_agent)
    workflow.add_node("rescue_escalation", run_rescue_escalation_agent)

    workflow.set_entry_point("triage")
    workflow.add_conditional_edges(
        "triage",
        _route_after_triage,
        {
            "flash_special": "flash_special",
            "rescue_escalation": "rescue_escalation",
            "end": END,
        },
    )
    workflow.add_edge("flash_special", END)
    workflow.add_edge("rescue_escalation", END)
    return workflow.compile()


_COMPILED_GRAPH = _build_compiled_graph()


def run_shelflife_pipeline(
    batch_input: BatchForecastInput,
    force_rescue_escalation: bool = False,
) -> AgentPipelineResult:
    """
    Execute the 3-node ShelfLife agent pipeline for a single inventory batch.
    """
    initial_state: ShelfLifeGraphState = {
        "batch_input": batch_input,
        "force_rescue_escalation": force_rescue_escalation,
        "execution_trace": [],
    }

    if _COMPILED_GRAPH is not None:
        final_state = _COMPILED_GRAPH.invoke(initial_state)
    else:  # pragma: no cover
        final_state = run_triage_agent(initial_state)
        route = _route_after_triage(final_state)
        if route == "flash_special":
            final_state = run_flash_special_agent(final_state)
        elif route == "rescue_escalation":
            final_state = run_rescue_escalation_agent(final_state)

    return AgentPipelineResult(
        batch_id=batch_input.batch_id,
        triage_tier=final_state["triage_tier"],
        triage_reason=final_state["triage_reason"],
        forecast=final_state["forecast"],
        flash_special=final_state.get("flash_special"),
        rescue_proposal=final_state.get("rescue_proposal"),
        execution_trace=final_state.get("execution_trace", []),
    )
