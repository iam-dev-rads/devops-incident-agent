import json
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from config.settings import settings


class IncidentReporter:
    """
    A tool for generating and saving structured incident reports.
    """

    def __init__(self):
        """
        Sets the output directory and ensures it exists.
        """
        self.output_directory = settings.log_output_directory
        if not os.path.exists(self.output_directory):
            os.makedirs(self.output_directory, exist_ok=True)

    def generate_report(
        self,
        incident_description: str,
        log_analysis: Dict[str, Any],
        web_search_results: Dict[str, Any],
        runbook_results: List[Dict[str, Any]],
        agent_reasoning: str,
        recommended_actions: List[str],
        severity: str
    ) -> Dict[str, Any]:
        """
        Builds a structured report dictionary.

        Args:
            incident_description: Input description of incident.
            log_analysis: Result from LogAnalyzer.
            web_search_results: Result from WebSearchTool.
            runbook_results: Result from RunbookSearchTool.
            agent_reasoning: The LLM's thought process.
            recommended_actions: List of steps to take.
            severity: LOW, MEDIUM, HIGH, or CRITICAL.

        Returns:
            The structured report dictionary.
        """
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        report_id = f"INC-{timestamp}"
        
        valid_severities = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        if severity.upper() not in valid_severities:
            severity = "MEDIUM"
        else:
            severity = severity.upper()

        summary = log_analysis.get("summary", {})
        
        # Format web findings
        web_findings = []
        for res in web_search_results.get("results", []):
            web_findings.append({
                "title": res.get("title"),
                "url": res.get("url")
            })

        # Relevant runbooks
        relevant_runbooks = [rb.get("runbook_id") for rb in runbook_results]

        report = {
            "report_id": report_id,
            "generated_at": datetime.now().isoformat(),
            "severity": severity,
            "incident": {
                "description": incident_description,
                "affected_services": summary.get("affected_services", []),
                "error_count": summary.get("error_count", 0) + summary.get("critical_count", 0)
            },
            "investigation": {
                "log_summary": summary,
                "web_findings": web_findings,
                "relevant_runbooks": relevant_runbooks
            },
            "diagnosis": {
                "agent_reasoning": agent_reasoning,
                "root_cause_hypothesis": agent_reasoning[:200]
            },
            "response": {
                "recommended_actions": recommended_actions,
                "action_count": len(recommended_actions)
            },
            "metadata": {
                "model_used": settings.llm_model_name,
                "report_version": "1.0"
            }
        }
        return report

    def save_report(self, report: Dict[str, Any]) -> str:
        """
        Saves the report as JSON to the output directory.

        Args:
            report: The report dictionary.

        Returns:
            The full file path of the saved report.
        """
        report_id = report.get("report_id", "unknown-inc")
        file_path = os.path.join(self.output_directory, f"{report_id}.json")
        
        try:
            with open(file_path, "w") as f:
                json.dump(report, f, indent=2)
            return file_path
        except Exception as e:
            # Re-raise or handle as needed
            raise IOError(f"Failed to save report: {str(e)}")

    def format_report_as_markdown(self, report: Dict[str, Any]) -> str:
        """
        Converts the report dictionary into a readable markdown string.

        Args:
            report: The report dictionary.

        Returns:
            A formatted markdown string.
        """
        md = [
            f"# Incident Report: {report['report_id']}",
            f"**Severity:** {report['severity']}",
            f"**Generated At:** {report['generated_at']}",
            "",
            "## 📝 Incident Description",
            report['incident']['description'],
            "",
            "## 🔍 Investigation Metrics",
            f"- **Affected Services:** {', '.join(report['incident']['affected_services'])}",
            f"- **Error Count:** {report['incident']['error_count']}",
            "",
            "## 🛠 Investigation Findings",
            "### Log Summary",
            f"Total Logs: {report['investigation']['log_summary'].get('total_entries')}",
            f"Critical: {report['investigation']['log_summary'].get('critical_count')}",
            f"Errors: {report['investigation']['log_summary'].get('error_count')}",
            "",
            "### Web Findings",
        ]

        for finding in report['investigation']['web_findings']:
            md.append(f"- [{finding['title']}]({finding['url']})")

        md.extend([
            "",
            "### Relevant Runbooks",
            f"Identified: {', '.join(report['investigation']['relevant_runbooks']) if report['investigation']['relevant_runbooks'] else 'None'}",
            "",
            "## 🧠 Diagnosis",
            report['diagnosis']['agent_reasoning'],
            "",
            "## 🚀 Response Plan",
        ])

        for i, action in enumerate(report['response']['recommended_actions'], 1):
            md.append(f"{i}. {action}")

        md.extend([
            "",
            "---",
            f"*Generated by {report['metadata']['model_used']} (v{report['metadata']['report_version']})*"
        ])

        return "\n".join(md)

    def generate_and_save(
        self,
        incident_description: str,
        log_analysis: Dict[str, Any],
        web_search_results: Dict[str, Any],
        runbook_results: List[Dict[str, Any]],
        agent_reasoning: str,
        recommended_actions: List[str],
        severity: str
    ) -> Dict[str, Any]:
        """
        Orchestrates report generation, saving, and markdown formatting.

        Returns:
            A dictionary containing the report, saved path, and markdown string.
        """
        report = self.generate_report(
            incident_description,
            log_analysis,
            web_search_results,
            runbook_results,
            agent_reasoning,
            recommended_actions,
            severity
        )
        saved_path = self.save_report(report)
        markdown = self.format_report_as_markdown(report)
        
        return {
            "report": report,
            "saved_path": saved_path,
            "markdown": markdown
        }
