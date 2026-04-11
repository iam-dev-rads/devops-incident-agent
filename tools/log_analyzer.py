import json
import re
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from config.settings import settings


class LogAnalyzer:
    """
    A tool for loading, filtering, and summarizing production logs.
    """

    def load_logs(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Reads a JSON log file from the given path.

        Args:
            file_path: The path to the JSON log file.

        Returns:
            A list of log entries.

        Raises:
            FileNotFoundError: If the file is missing.
            ValueError: If the JSON is invalid.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Log file not found at: {file_path}")

        try:
            with open(file_path, "r") as f:
                logs = json.load(f)
            # Basic validation that it's a list
            if not isinstance(logs, list):
                raise ValueError("Log file content must be a JSON array.")
            
            # Use standard print only in __main__ as per constraints, 
            # so we avoid any print here. 
            # The prompt says "Logs how many entries were loaded" 
            # but then says "No print statements - use standard print only in __main__".
            # I will interpret "Logs" as a internal state or just skip printing to adhere 
            # to the "No print statements" constraint.
            return logs
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format in log file: {str(e)}")

    def filter_by_level(self, logs: List[Dict[str, Any]], levels: List[str]) -> List[Dict[str, Any]]:
        """
        Filters log entries by severity level (case insensitive).

        Args:
            logs: List of log entries.
            levels: List of levels to include (e.g. ["ERROR", "CRITICAL"]).

        Returns:
            Filtered list of log entries.
        """
        target_levels = [lvl.upper() for lvl in levels]
        return [log for log in logs if log.get("level", "").upper() in target_levels]

    def extract_errors(self, logs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extracts only ERROR and CRITICAL entries sorted by timestamp ascending.

        Args:
            logs: List of log entries.

        Returns:
            Sorted list of error/critical log entries.
        """
        errors = self.filter_by_level(logs, ["ERROR", "CRITICAL"])
        return sorted(errors, key=lambda x: x.get("timestamp", ""))

    def summarize(self, logs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Returns a summary dictionary of the provided logs.

        Args:
            logs: List of log entries.

        Returns:
            A dictionary containing counts, services, time range, and top errors.
        """
        if not logs:
            return {
                "total_entries": 0,
                "error_count": 0,
                "critical_count": 0,
                "warn_count": 0,
                "info_count": 0,
                "affected_services": [],
                "time_range_start": "N/A",
                "time_range_end": "N/A",
                "top_errors": []
            }

        counts = {"ERROR": 0, "CRITICAL": 0, "WARN": 0, "INFO": 0}
        services = set()
        error_messages = {}

        timestamps = []

        for log in logs:
            level = log.get("level", "").upper()
            if level in counts:
                counts[level] += 1
            
            services.add(log.get("service", "unknown"))
            
            ts = log.get("timestamp")
            if ts:
                timestamps.append(ts)
            
            if level in ["ERROR", "CRITICAL"]:
                msg = log.get("message", "")
                error_messages[msg] = error_messages.get(msg, 0) + 1

        timestamps.sort()
        
        # Sort error messages by frequency
        sorted_errors = sorted(error_messages.items(), key=lambda x: x[1], reverse=True)
        top_errors = [msg for msg, count in sorted_errors[:3]]

        return {
            "total_entries": len(logs),
            "error_count": counts["ERROR"],
            "critical_count": counts["CRITICAL"],
            "warn_count": counts["WARN"],
            "info_count": counts["INFO"],
            "affected_services": sorted(list(services)),
            "time_range_start": timestamps[0] if timestamps else "N/A",
            "time_range_end": timestamps[-1] if timestamps else "N/A",
            "top_errors": top_errors
        }

    def analyze(self, file_path: str) -> Dict[str, Any]:
        """
        Main entry point that orchestrates loading, extracting errors, and summarizing.

        Args:
            file_path: Path to the log file.

        Returns:
            Analysis results or an error dictionary.
        """
        try:
            logs = self.load_logs(file_path)
            critical_events = self.extract_errors(logs)
            summary = self.summarize(logs)
            
            return {
                "summary": summary,
                "critical_events": critical_events,
                "raw_log_count": len(logs)
            }
        except Exception as e:
            return {"error": str(e)}


if __name__ == "__main__":
    # Test block
    analyzer = LogAnalyzer()
    sample_path = os.path.join(os.getcwd(), "logs/sample_logs.json")
    if os.path.exists(sample_path):
        results = analyzer.analyze(sample_path)
        import pprint
        pprint.pprint(results)
    else:
        print(f"Sample log file not found at {sample_path}")
