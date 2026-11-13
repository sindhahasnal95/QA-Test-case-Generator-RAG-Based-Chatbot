import json
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

from langchain_community.vectorstores import FAISS


def get_folder_size(folder_path):
    """Return the total size of files in a folder, in bytes."""
    folder = Path(folder_path)

    if not folder.exists():
        return 0

    return sum(
        file.stat().st_size
        for file in folder.rglob("*")
        if file.is_file()
    )


def format_size(size_bytes):
    """Convert bytes to a readable size."""
    if size_bytes < 1024:
        return f"{size_bytes} B"

    if size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.2f} KB"

    if size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.2f} MB"

    return f"{size_bytes / (1024 ** 3):.2f} GB"


def get_vector_db_stats(vectorstore, folder_path):
    """
    Get statistics for an already-loaded LangChain FAISS vector store.
    """
    folder = Path(folder_path)

    # Number of vectors in the FAISS index
    total_vectors = vectorstore.index.ntotal

    # Documents associated with the FAISS index
    documents = list(vectorstore.docstore._dict.values())

    # Exact duplicate content detection
    content_counts = Counter(
        doc.page_content.strip()
        for doc in documents
        if doc.page_content.strip()
    )

    duplicate_documents = sum(
        count - 1
        for count in content_counts.values()
        if count > 1
    )

    # Number of source documents represented in the index.
    # This is based on metadata and is not the vector count.
    source_documents = {
        doc.metadata.get("source")
        for doc in documents
        if doc.metadata.get("source")
    }

    return {
        "total_vectors": total_vectors,
        "stored_documents": len(documents),
        "source_documents": len(source_documents),
        "duplicate_documents": duplicate_documents,
        "database_size_bytes": get_folder_size(folder),
        "database_size": format_size(get_folder_size(folder)),
        "index_path": str(folder.resolve()),
        "last_checked": datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        ),
    }


def load_operation_stats(stats_path):
    """Load persistent ingestion counters."""
    path = Path(stats_path)

    if path.exists():
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    return {
        "new_vectors": 0,
        "updated_vectors": 0,
        "duplicate_vectors": 0,
        "total_uploads": 0,
    }


def save_operation_stats(stats_path, stats):
    """Persist ingestion counters between application restarts."""
    path = Path(stats_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(stats, file, indent=4)