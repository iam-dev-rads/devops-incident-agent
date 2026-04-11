import os
import time
from typing import List, Dict, Any, Optional
from tavily import TavilyClient
from config.settings import settings


class WebSearchTool:
    """
    A tool for searching the web using the Tavily API.
    """

    def __init__(self):
        """
        Initializes the TavilyClient and sets retry parameters.
        """
        self.client = TavilyClient(api_key=settings.tavily_api_key)
        self.max_retries = 3
        self.retry_delay = 2

    def search(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """
        Searches the web with retry logic and timeout handling.

        Args:
            query: The search query string.
            max_results: Maximum number of results to return.

        Returns:
            A dictionary containing query, results, result_count, and status.

        Raises:
            ValueError: If the query is empty.
        """
        query = query.strip()
        if not query:
            raise ValueError("Search query cannot be empty.")

        last_error = ""
        for attempt in range(self.max_retries):
            try:
                # Tavily search call
                response = self.client.search(query=query, max_results=max_results)
                
                results = []
                for res in response.get("results", []):
                    results.append({
                        "title": res.get("title", ""),
                        "url": res.get("url", ""),
                        "content": res.get("content", ""),
                        "score": res.get("score", 0.0)
                    })

                return {
                    "query": query,
                    "results": results,
                    "result_count": len(results),
                    "status": "success"
                }
            except Exception as e:
                last_error = str(e)
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                continue

        return {
            "query": query,
            "results": [],
            "result_count": 0,
            "status": "error",
            "message": f"Final failure after {self.max_retries} attempts: {last_error}"
        }

    def search_incident_fixes(self, incident_description: str, error_codes: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Targets a search for incident fixes by building a specific query.

        Args:
            incident_description: Description of the incident.
            error_codes: Optional list of error codes to include in search.

        Returns:
            The search results dictionary.
        """
        query_parts = [incident_description]
        if error_codes:
            query_parts.extend(error_codes)
        
        query_parts.append("fix solution runbook")
        built_query = " ".join(query_parts)
        
        return self.search(query=built_query)

    def format_results_for_llm(self, search_results: Dict[str, Any]) -> str:
        """
        Formats search results into a clean text block for LLM consumption.

        Args:
            search_results: The dictionary returned by search().

        Returns:
            A formatted string of results.
        """
        if search_results.get("status") == "error":
            return f"Web search failed: {search_results.get('message', 'Unknown error')}"

        query = search_results.get("query", "")
        results = search_results.get("results", [])

        output = [
            f"SEARCH RESULTS FOR: {query}",
            "════════════════════════════",
            ""
        ]

        if not results:
            output.append("No relevant findings.")
            return "\n".join(output)

        for i, res in enumerate(results, 1):
            output.append(f"Result {i}:")
            output.append(f"Title: {res.get('title')}")
            output.append(f"URL: {res.get('url')}")
            output.append(f"Summary: {res.get('content')}")
            output.append("")

        return "\n".join(output)
