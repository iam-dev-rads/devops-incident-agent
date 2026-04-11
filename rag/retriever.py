"""
Logic for retrieving relevant runbook snippets from ChromaDB.
"""


# rag/retriever.py

import logging
from typing import List, Dict, Any

import chromadb
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

CHROMA_PATH = "./chroma_db"
COLLECTION  = "runbooks"
EMBED_MODEL = "all-MiniLM-L6-v2"


class RunbookRetriever:

    def __init__(self, top_k: int = 3):
        self.top_k  = top_k
        self.model  = SentenceTransformer(EMBED_MODEL)
        self.client = chromadb.PersistentClient(path=CHROMA_PATH)

        try:
            self.collection = self.client.get_collection(name=COLLECTION)
            count = self.collection.count()
            logger.info(f"Retriever ready — {count} chunks in collection")
        except Exception as e:
            raise RuntimeError(
                f"Collection '{COLLECTION}' not found. "
                f"Run rag/embedder.py first. Error: {e}"
            )

    # ─────────────────────────────────────────────
    # Core semantic search
    # ─────────────────────────────────────────────
    def search(
        self,
        query     : str,
        top_k     : int = None
    ) -> List[Dict[str, Any]]:

        if not query or not query.strip():
            logger.warning("Empty query received by retriever")
            return []

        k = top_k or self.top_k

        # Embed the query
        query_embedding = self.model.encode(
            [query],
            show_progress_bar=False
        ).tolist()

        # Query ChromaDB
        results = self.collection.query(
            query_embeddings = query_embedding,
            n_results        = k,
            include          = ["documents", "metadatas", "distances"]
        )

        # Format results
        formatted = []
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for doc, meta, dist in zip(documents, metadatas, distances):
            # Cosine distance → similarity score (0.0–1.0)
            similarity = round(1 - dist, 4)

            formatted.append({
                "runbook_id" : meta.get("runbook_id", "unknown"),
                "section"    : meta.get("section",    "unknown"),
                "content"    : doc,
                "similarity" : similarity,
                "filepath"   : meta.get("filepath",   "")
            })

        # Sort by similarity descending
        formatted.sort(key=lambda x: x["similarity"], reverse=True)

        logger.info(
            f"Query: '{query[:60]}' → {len(formatted)} results | "
            f"Top: {formatted[0]['runbook_id']} "
            f"({formatted[0]['similarity']})"
            if formatted else
            f"Query: '{query[:60]}' → 0 results"
        )

        return formatted

    # ─────────────────────────────────────────────
    # Deduplicated runbook-level summary
    # ─────────────────────────────────────────────
    def get_relevant_runbooks(
        self,
        query : str,
        top_k : int = 3
    ) -> List[Dict[str, Any]]:
        """
        Returns one result per unique runbook_id.
        Best section match per runbook is kept.
        Used by the agent to build context.
        """
        chunks = self.search(query, top_k=top_k * 3)

        seen       = set()
        deduped    = []

        for chunk in chunks:
            rb_id = chunk["runbook_id"]
            if rb_id not in seen:
                seen.add(rb_id)
                deduped.append(chunk)
            if len(deduped) >= top_k:
                break

        return deduped