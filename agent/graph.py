"""
Defines the LangGraph StateGraph that connects all nodes into a unified
incident response pipeline. This file orchestrates the flow from log 
analysis to final report generation.
"""

import logging
from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes import (
    analyze_logs_node,
    search_runbooks_node,
    web_search_node,
    reason_and_plan_node,
    generate_report_node
)

# Configure logging
logger = logging.getLogger(__name__)

def should_continue(state: AgentState) -> str:
    """
    Condition function for the conditional edge after web search.
    
    Circuit breaker — too many errors means the run is degraded, 
    skip to report directly.
    """
    errors = state.get("errors", [])
    if len(errors) > 2:
        logger.warning(f"Circuit breaker triggered: {len(errors)} errors found. Skipping to report.")
        return "generate_report_node"
    
    return "reason_and_plan_node"

# Initialize the Graph Builder
workflow = StateGraph(AgentState)

# Add all 5 nodes
workflow.add_node("analyze_logs_node", analyze_logs_node)
workflow.add_node("search_runbooks_node", search_runbooks_node)
workflow.add_node("web_search_node", web_search_node)
workflow.add_node("reason_and_plan_node", reason_and_plan_node)
workflow.add_node("generate_report_node", generate_report_node)

# Set the Entry Point
workflow.set_entry_point("analyze_logs_node")

# Connect static edges
workflow.add_edge("analyze_logs_node", "search_runbooks_node")
workflow.add_edge("search_runbooks_node", "web_search_node")

# Add the Conditional Edge after web_search_node
workflow.add_conditional_edges(
    "web_search_node",
    should_continue,
    {
        "generate_report_node": "generate_report_node",
        "reason_and_plan_node": "reason_and_plan_node"
    }
)

# Connect the rest
workflow.add_edge("reason_and_plan_node", "generate_report_node")
workflow.add_edge("generate_report_node", END)

# Compile the graph
compiled_graph = workflow.compile()

def run_agent(
    incident_id: str,
    incident_description: str,
    raw_logs: str
) -> AgentState:
    """
    Core entry point to execute the incident response agent.
    
    Initializes the state and invokes the compiled graph.
    
    Args:
        incident_id: Unique ID for the incident.
        incident_description: Human-readable context.
        raw_logs: Raw log output from the production system.
        
    Returns:
        The final AgentState after passing through the graph nodes.
    """
    logger.info(f"Starting agent run for incident {incident_id}")
    
    # Build initial AgentState
    initial_state: AgentState = {
        "incident_id": incident_id,
        "incident_description": incident_description,
        "raw_logs": raw_logs,
        "tools_used": [],
        "llm_calls": 0,
        "errors": [],
        "web_search_used": False,
        "should_escalate": False
    }
    
    try:
        # Invoke the graph
        # Note: compile().invoke() returns the full state after all nodes finish.
        final_state = compiled_graph.invoke(initial_state)
        logger.info(f"Agent run completed successfully for incident {incident_id}")
        return final_state
    except Exception as e:
        logger.error(f"Agent run failed for incident {incident_id}: {str(e)}")
        # If the graph fails at the top level, we return the initial state with the error
        initial_state["errors"].append(f"Graph execution failure: {str(e)}")
        return initial_state
