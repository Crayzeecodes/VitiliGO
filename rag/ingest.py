import os
from pathlib import Path
from typing import List
import chromadb
from chromadb.utils import embedding_functions

# Directories
RAG_DIR = Path(__file__).resolve().parent
SOURCES_DIR = RAG_DIR / "sources"
CHROMA_DIR = RAG_DIR / "chroma_db"

COLLECTION_NAME = "vitiligo_knowledge_base"


def get_embedding_function():
    """Return SentenceTransformer embedding function for ChromaDB."""
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )


def chunk_text(text: str, chunk_size_words: int = 250, overlap_words: int = 30) -> List[str]:
    """Chunk text by word count (approx 300 tokens) with overlap."""
    words = text.split()
    if not words:
        return []

    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + chunk_size_words])
        chunks.append(chunk)
        i += chunk_size_words - overlap_words
    return chunks


def ingest_documents(
    sources_dir: Path = SOURCES_DIR, chroma_dir: Path = CHROMA_DIR
) -> int:
    """Ingest .txt files from sources_dir into ChromaDB vector store."""
    if not sources_dir.exists():
        raise FileNotFoundError(f"Sources directory not found at {sources_dir}")

    client = chromadb.PersistentClient(path=str(chroma_dir))
    embedding_fn = get_embedding_function()

    # Re-create or get collection
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME, embedding_function=embedding_fn
    )

    documents = []
    metadatas = []
    ids = []

    doc_id_counter = 0

    for file_path in sources_dir.glob("*.txt"):
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read().strip()

        chunks = chunk_text(text)
        for idx, chunk in enumerate(chunks):
            doc_id_counter += 1
            documents.append(chunk)
            metadatas.append(
                {
                    "source": file_path.name,
                    "chunk_index": idx,
                }
            )
            ids.append(f"doc_{file_path.stem}_{idx}")

    if documents:
        collection.upsert(documents=documents, metadatas=metadatas, ids=ids)
        print(
            f"Successfully ingested {len(documents)} chunks from {len(list(sources_dir.glob('*.txt')))} files into ChromaDB."
        )

    return len(documents)


if __name__ == "__main__":
    ingest_documents()
