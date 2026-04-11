"""
Integration tests for the incident response agent.
"""




import logging
logging.basicConfig(level=logging.INFO)

from agent.graph import run_agent

print("=" * 60)
print("RUNNING FULL AGENT PIPELINE")
print("=" * 60)

final_state = run_agent(
    incident_id          = "INC-2025-001",
    incident_description = """PostgreSQL database 
      is consuming 100% CPU causing all API 
      requests to time out""",
    raw_logs             = """
      ERROR: connection to server failed
      FATAL: max_connections exceeded
      WARNING: autovacuum: found orphan temp table
      ERROR: deadlock detected on relation orders
      FATAL: remaining connection slots reserved
      ERROR: query timeout after 30000ms
    """
)

print("\n" + "=" * 60)
print("PIPELINE RESULTS")
print("=" * 60)
print(f"Incident ID     : {final_state['incident_id']}")
print(f"Affected Service: {final_state['affected_service']}")
print(f"Severity        : {final_state['detected_severity']}")
print(f"Tools Used      : {final_state['tools_used']}")
print(f"LLM Calls       : {final_state['llm_calls']}")
print(f"Web Search Used : {final_state['web_search_used']}")
print(f"Should Escalate : {final_state['should_escalate']}")
print(f"Top Runbook     : {final_state['top_runbook_id']}")
print(f"Report Path     : {final_state['report_path']}")
print(f"Errors          : {final_state['errors']}")
print("\n--- REPORT PREVIEW (first 500 chars) ---")
print(final_state['report_markdown'][:500])
print("=" * 60)
print("END-TO-END PIPELINE COMPLETE")
