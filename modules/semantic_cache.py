import os
import json

from pathlib import Path
from typing import Optional
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from modules.utils import get_embedding_model
from datetime import datetime
from collections import Counter


class SemanticCache:
    def __init__(
        self,
        embedding_provider: str = "openai",
        cache_dir: str = "vectorstores/semantic_cache",
        similarity_threshold: float = 0.95,
    ):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.index_path = self.cache_dir / "index.faiss"
        self.metadata_path = self.cache_dir / "index.pkl"

        self.embedding_model = get_embedding_model(
            embedding_provider
        )

        self.similarity_threshold = similarity_threshold
        self.vectorstore = None

        if self.index_path.exists() and self.metadata_path.exists():
            self.vectorstore = FAISS.load_local(
                str(self.cache_dir),
                embeddings=self.embedding_model,
                allow_dangerous_deserialization=True,
            )

    def find_answer(self, question: str) -> Optional[str]:
        """Find a sufficiently similar cached question."""
        if self.vectorstore is None:
            return None

        results = self.vectorstore.similarity_search_with_score(
            question,
            k=1,
        )

        if not results:
            return None

        document, distance = results[0]

        # FAISS returns a distance for this search.
        # With the standard L2 index, smaller distances are better.
        # This threshold must be calibrated for your index.
        if distance > (1 - self.similarity_threshold):
            return None

        return document.metadata.get("answer")

    def save_answer(
        self,
        question: str,
        answer: str,
    ) -> None:
        """Save a question and its answer in the cache."""
        document = Document(
            page_content=question,
            metadata={
                "answer": answer,
                "cache_type": "llm_response",
            },
        )

        if self.vectorstore is None:
            self.vectorstore = FAISS.from_documents(
                [document],
                self.embedding_model,
            )
        else:
            self.vectorstore.add_documents([document])

        self.vectorstore.save_local(str(self.cache_dir))



        print("Cache index saved to:", self.cache_dir)
        print("FAISS index exists:", self.index_path.exists())
        print("Metadata file exists:", self.metadata_path.exists())

    def get_cache_stats(self) -> dict:
        """Return cache memory size, last updated timestamp, and duplicate stats."""
        # Reload from disk if index was updated
        if self.index_path.exists() and self.metadata_path.exists():
            self.vectorstore = FAISS.load_local(
                str(self.cache_dir),
                embeddings=self.embedding_model,
                allow_dangerous_deserialization=True,
            )

        if not self.index_path.exists() or self.vectorstore is None:
            return {
                "memory_size_kb": 0.0,
                "last_updated": "Never",
                "total_entries": 0,
                "unique_entries": 0,
                "duplicate_count": 0,
                "duplicate_questions": [],
                "records": [],
            }

        # 1. Calculate Memory Size (index.faiss + index.pkl)
        faiss_bytes = self.index_path.stat().st_size if self.index_path.exists() else 0
        pkl_bytes = self.metadata_path.stat().st_size if self.metadata_path.exists() else 0
        total_kb = round((faiss_bytes + pkl_bytes) / 1024, 2)

        # 2. Last Updated Timestamp
        mtime = max(
            self.index_path.stat().st_mtime,
            self.metadata_path.stat().st_mtime,
        )
        last_updated = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")

        # 3. Inspect FAISS Docstore for Entries & Duplicates
        docs = list(self.vectorstore.docstore._dict.values())
        normalized_questions = [doc.page_content.strip().lower() for doc in docs]
        counts = Counter(normalized_questions)

        total_entries = len(docs)
        unique_entries = len(counts)
        duplicate_count = total_entries - unique_entries

        duplicate_questions = [
            {"Question": q, "Occurrences": count}
            for q, count in counts.items()
            if count > 1
        ]

        records = [
            {
                "Question": doc.page_content,
                "Cached Answer": doc.metadata.get("answer", "")[:120] + "...",
            }
            for doc in docs
        ]

        return {
            "memory_size_kb": total_kb,
            "last_updated": last_updated,
            "total_entries": total_entries,
            "unique_entries": unique_entries,
            "duplicate_count": duplicate_count,
            "duplicate_questions": duplicate_questions,
            "records": records,
        }