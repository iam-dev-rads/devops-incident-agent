# TODO: Replace keyword search with ChromaDB RAG in Prompt 3
import os
import re
from typing import List, Dict, Any, Optional
from config.settings import settings


class RunbookSearchTool:
    """
    A placeholder runbook search tool using simple keyword matching.
    """

    def __init__(self):
        """
        Initializes the tool and loads runbooks from directory.
        """
        self.runbooks_directory = "./runbooks"
        self.runbooks: Dict[str, Dict[str, Any]] = {}
        self._load_runbooks()

    def _load_runbooks(self) -> None:
        """
        Reads all .md files from current directory and caches them.
        """
        if not os.path.exists(self.runbooks_directory):
            # Graceful handling if directory missing
            return

        for filename in os.listdir(self.runbooks_directory):
            if filename.endswith(".md"):
                file_path = os.path.join(self.runbooks_directory, filename)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    rb_id = os.path.splitext(filename)[0]
                    self.runbooks[rb_id] = {
                        "filename": filename,
                        "content": content,
                        "path": file_path
                    }
                except Exception:
                    # Log failure silently or skip
                    continue

    def search(self, query: str, max_results: int = 3) -> List[Dict[str, Any]]:
        """
        Simple keyword search across all cached runbook content.

        Args:
            query: The search query string.
            max_results: Max number of results to return.

        Returns:
            List of matching runbooks sorted by keyword relevance score.
        """
        if not query.strip():
            return []

        # Split query into keywords (lowercase, alphanumerum only)
        keywords = re.findall(r'\w+', query.lower())
        if not keywords:
            return []

        results = []
        for rb_id, data in self.runbooks.items():
            content_lower = data["content"].lower()
            score = 0.0
            
            for word in keywords:
                if word in content_lower:
                    score += 1.0
            
            if score > 0:
                results.append({
                    "runbook_id": rb_id,
                    "content": data["content"],
                    "score": score,
                    "match_type": "keyword"
                })

        # Sort by score descending
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:max_results]

    def get_runbook(self, runbook_id: str) -> Optional[Dict[str, Any]]:
        """
        Returns a specific runbook by its ID.

        Args:
            runbook_id: ID of the runbook (filename without extension).

        Returns:
            The runbook data or None if not found.
        """
        return self.runbooks.get(runbook_id)
