"""
Logic for generating embeddings for runbooks.
"""
# rag/embedder.py

import re
import logging
from pathlib import Path
from typing import List, Dict

import chromadb
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

RUNBOOKS_DIR  = Path("runbooks")
CHROMA_PATH   = "./chroma_db"
COLLECTION    = "runbooks"
EMBED_MODEL   = "all-MiniLM-L6-v2"


class RunbookEmbedder:

    def __init__(self):
        self.model = SentenceTransformer(EMBED_MODEL)
        self.client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"ChromaDB ready — collection: {COLLECTION}")

    # ─────────────────────────────────────────────
    # Parse runbook into section-level chunks
    # ─────────────────────────────────────────────
    def _parse_runbook(self, filepath: Path) -> List[Dict]:
        content     = filepath.read_text(encoding="utf-8")
        runbook_id  = filepath.stem          # DB-003, API-004 etc.

        # Split on any ## header
        sections = re.split(r'\n(?=##\s)', content)

        chunks = []
        for section in sections:
            section = section.strip()
            if not section or len(section) < 30:
                continue

            lines         = section.split('\n')
            section_title = lines[0].strip('#').strip()

            chunks.append({
                "runbook_id"    : runbook_id,
                "section"       : section_title,
                "content"       : section,
                "filepath"      : str(filepath)
            })

        return chunks

    # ─────────────────────────────────────────────
    # Embed all runbooks — idempotent
    # ─────────────────────────────────────────────
    def embed_all(self) -> int:
        if not RUNBOOKS_DIR.exists():
            raise FileNotFoundError(f"Not found: {RUNBOOKS_DIR}")

        md_files = list(RUNBOOKS_DIR.glob("*.md"))
        if not md_files:
            raise ValueError("No .md files found in runbooks/")

        # Parse all files into chunks
        all_chunks = []
        for filepath in md_files:
            chunks = self._parse_runbook(filepath)
            all_chunks.extend(chunks)
            logger.info(f"Parsed {len(chunks)} chunks — {filepath.name}")

        # Generate embeddings
        texts      = [c["content"] for c in all_chunks]
        embeddings = self.model.encode(
            texts,
            show_progress_bar=False
        ).tolist()

        # Build ChromaDB inputs
        ids = [
            f"{c['runbook_id']}__{c['section'].replace(' ', '_')[:40]}"
            for c in all_chunks
        ]
        metadatas = [
            {
                "runbook_id" : c["runbook_id"],
                "section"    : c["section"],
                "filepath"   : c["filepath"]
            }
            for c in all_chunks
        ]

        # Wipe existing — keeps operation idempotent
        existing = self.collection.count()
        if existing > 0:
            logger.info(f"Clearing {existing} stale embeddings")
            stale_ids = self.collection.get()["ids"]
            self.collection.delete(ids=stale_ids)

        # Insert
        self.collection.add(
            documents  = texts,
            embeddings = embeddings,
            metadatas  = metadatas,
            ids        = ids
        )

        count = self.collection.count()
        logger.info(f"Embedded {count} chunks into ChromaDB")
        return count


# ─────────────────────────────────────────────────────
# Standalone entry point
# ─────────────────────────────────────────────────────
def run_embedding_pipeline() -> int:
    logging.basicConfig(level=logging.INFO)
    embedder = RunbookEmbedder()
    count    = embedder.embed_all()
    print(f"✅ Embedded {count} chunks into ChromaDB")
    return count


if __name__ == "__main__":
    run_embedding_pipeline()
