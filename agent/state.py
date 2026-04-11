"""
Defines the state schema for the LangGraph agent.
This schema carries data across all nodes in the incident response pipeline.
"""

from typing import List, Dict, Any, Optional, TypedDict


class AgentState(TypedDict, total=False):
    """
    TypedDict representing the shared state of the DevOps Incident Response Agent.
    Use total=False to allow incremental updates by graph nodes.
    """

    # --- INPUT LAYER ---
    incident_id: str
    incident_description: str
    raw_logs: str

    # --- LOG ANALYSIS LAYER ---
    log_patterns: List[str]
    affected_service: str
    detected_severity: str
    log_summary: str

    # --- RUNBOOK SEARCH LAYER ---
    runbook_results: List[Dict[str, Any]]
    top_runbook_id: str
    top_runbook_score: float
    runbook_content: str

    # --- WEB SEARCH LAYER ---
    web_search_used: bool
    web_search_query: str
    web_results: List[Dict[str, Any]]
    web_summary: str

    # --- REASONING LAYER ---
    llm_reasoning: str
    structured_analysis: Dict[str, Any]

    # --- REPORT LAYER ---
    report_path: str
    report_markdown: str

    # --- METADATA LAYER ---
    tools_used: List[str]
    llm_calls: int
    errors: List[str]
    should_escalate: bool
    escalation_reason: Optional[str]
