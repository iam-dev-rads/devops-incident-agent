"""
System and user prompts for the LLM brain of the DevOps Incident Response Agent.
This module stores all prompt templates to maintain a clean separation between
logic and natural language instructions.
"""

# --- LOG ANALYSIS NODE ---
# Used by: analyze_logs
LOG_ANALYSIS_PROMPT = """
You are a senior SRE. Analyze the following production logs and incident description to extract structured investigation data.

INCIDENT DESCRIPTION:
{incident_description}

RAW LOG ENTRIES:
{raw_logs}

STRICT INSTRUCTIONS:
1. Identify the 'affected_service' (e.g., 'postgres', 'api-gateway').
2. Identify a list of 'log_patterns' (specific error strings or repeating issues).
3. Assess the 'detected_severity' (must be one of: critical, high, medium, low).
4. Provide a 2-3 sentence 'log_summary' explaining what the logs indicate.

You must return your response as a valid JSON object with EXACTLY these keys:
{{
  "affected_service": "string",
  "log_patterns": ["string", "string"],
  "detected_severity": "string",
  "log_summary": "string"
}}
"""

# --- RUNBOOK SEARCH NODE ---
# Used by: search_runbooks
RUNBOOK_SEARCH_PROMPT = """
Based on the following log analysis, generate the single best technical search query to find a solution in an internal SRE runbook database.

AFFECTED SERVICE: {affected_service}
SEVERITY: {detected_severity}
LOG SUMMARY: {log_summary}

STRICT INSTRUCTIONS:
- Return ONLY the query string.
- Do not include any explanation or intro text.
- The query should target technical causes and remediation steps.
"""

# --- WEB SEARCH NODE ---
# Used by: web_search
WEB_SEARCH_PROMPT = """
You are a senior SRE. Review these web search results for the service '{affected_service}' and summarize actionable fixes.

WEB RESULTS:
{web_results}

STRICT INSTRUCTIONS:
1. Extract only actionable technical fixes or troubleshooting steps.
2. Ignore marketing content, homepages, or irrelevant documentation.
3. Provide a concise summary under 200 words.
4. Focus on commands or configuration changes an SRE would actually take.
"""

# --- REASONING AND PLANNING NODE ---
# Used by: reason_and_plan
REASONING_PROMPT = """
You are the Brain of a DevOps Incident Response Agent. Your goal is to provide a grounded, evidence-based analysis for incident {incident_id}.

CONTEXT:
Affected Service: {affected_service}
Severity: {detected_severity}
Log Analysis: {log_summary}
Runbook Content: {runbook_content}
Web Findings: {web_summary}

STRICT INSTRUCTIONS:
1. Synthesize all provided information. Do not hallucinate data outside this context.
2. Determine a clear 'root_cause_summary'.
3. Produce a list of 3-5 'remediation_steps'. Each step must have: step_number, action, rationale, and risk_level (low/med/high).
4. Assign a 'confidence_score' between 0.0 and 1.0.
5. Decide if human 'escalate' (true/false) is needed and provide an 'escalation_reason' if true.

Required JSON Structure:
{{
  "root_cause_summary": "string",
  "confidence_score": float,
  "remediation_steps": [
    {{
      "step_number": 1,
      "action": "string",
      "rationale": "string",
      "risk_level": "string"
    }}
  ],
  "escalate": boolean,
  "escalation_reason": "string or null"
}}
"""

# --- REPORT GENERATION NODE ---
# Used by: generate_report
REPORT_PROMPT = """
Generate a professional, high-priority SRE incident report for {incident_id}.

INPUT DATA:
- Affected Service: {affected_service}
- Detected Severity: {detected_severity}
- Root Cause Hypothesis: {root_cause_summary}
- Remediation Steps: {remediation_steps}
- Relevant Runbooks: {runbooks_referenced}
- Escalation Required: {escalate}
- Escalation Reason: {escalation_reason}
- Confidence Score: {confidence_score}
- Web Search Strategy: {web_search_used}

STRICT INSTRUCTIONS:
1. Use clean Markdown formatting.
2. Ensure the tone is technical, concise, and professional.
3. Use the following sections:
   - # Incident Summary
   - ## Severity & Impact
   - ## Root Cause Analysis
   - ## Remediation Steps (Numbered List)
   - ## Runbooks Referenced
   - ## Escalation Status
   - ## Confidence Score
4. Do not include introductory conversational filler.
"""
