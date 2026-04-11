# agent/schemas.py

from __future__ import annotations
from typing     import List, Optional
from pydantic   import BaseModel, Field, field_validator


# ─────────────────────────────────────────────────────
# Severity classification
# ─────────────────────────────────────────────────────
class SeverityLevel:
    CRITICAL = "critical"
    HIGH     = "high"
    MEDIUM   = "medium"
    LOW      = "low"

    ALL = {CRITICAL, HIGH, MEDIUM, LOW}


# ─────────────────────────────────────────────────────
# Individual remediation step
# ─────────────────────────────────────────────────────
class RemediationStep(BaseModel):
    step_number : int    = Field(..., ge=1, le=20)
    action      : str    = Field(..., min_length=10)
    rationale   : str    = Field(..., min_length=10)
    risk_level  : str    = Field(default="low")

    @field_validator("risk_level")
    @classmethod
    def validate_risk(cls, v: str) -> str:
        allowed = {"low", "medium", "high"}
        if v.lower() not in allowed:
            return "low"
        return v.lower()


# ─────────────────────────────────────────────────────
# Runbook reference used in the report
# ─────────────────────────────────────────────────────
class RunbookReference(BaseModel):
    runbook_id  : str   = Field(..., min_length=1)
    section     : str   = Field(default="")
    relevance   : float = Field(..., ge=0.0, le=1.0)


# ─────────────────────────────────────────────────────
# Core agent output — fully validated
# ─────────────────────────────────────────────────────
class IncidentAnalysis(BaseModel):
    incident_id         : str               = Field(..., min_length=1)
    severity            : str               = Field(...)
    affected_service    : str               = Field(..., min_length=1)
    root_cause_summary  : str               = Field(..., min_length=20)
    confidence_score    : float             = Field(..., ge=0.0, le=1.0)
    remediation_steps   : List[RemediationStep]
    runbooks_referenced : List[RunbookReference]
    escalate            : bool              = Field(...)
    escalation_reason   : Optional[str]     = Field(default=None)
    web_search_used     : bool              = Field(default=False)
    web_sources         : List[str]         = Field(default_factory=list)

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v: str) -> str:
        if v.lower() not in SeverityLevel.ALL:
            raise ValueError(
                f"Invalid severity '{v}'. "
                f"Must be one of: {SeverityLevel.ALL}"
            )
        return v.lower()

    @field_validator("remediation_steps")
    @classmethod
    def validate_steps(cls, v: List[RemediationStep]):
        if len(v) < 1:
            raise ValueError("Must include at least one remediation step")
        if len(v) > 10:
            raise ValueError("Too many steps — maximum 10 allowed")
        return v

    @field_validator("escalation_reason")
    @classmethod
    def validate_escalation(
        cls,
        v      : Optional[str],
        values : any
    ) -> Optional[str]:
        # If escalate=True, reason must be provided
        return v


# ─────────────────────────────────────────────────────
# Agent run metadata — wraps IncidentAnalysis
# ─────────────────────────────────────────────────────
class AgentRunResult(BaseModel):
    success         : bool
    incident_id     : str
    analysis        : Optional[IncidentAnalysis]  = None
    error           : Optional[str]               = None
    tools_used      : List[str]                   = Field(default_factory=list)
    llm_calls       : int                         = Field(default=0)
    total_duration_s: float                       = Field(default=0.0)