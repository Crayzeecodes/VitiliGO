import sys
from pathlib import Path

# Ensure root directory is accessible
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from db.seed_data import seed_data
from rag.ingest import ingest_documents
from rag.query import query_rag_assistant


def test_rag_pipeline():
    db_path = PROJECT_ROOT / "db" / "vitiligo.db"
    
    # Step 1: Ensure DB is seeded with sample patient data
    print("Seeding SQLite database...")
    seed_data(db_path)

    # Step 2: Ingest knowledge sources into ChromaDB
    print("Ingesting text files into ChromaDB vector store...")
    num_chunks = ingest_documents()
    print(f"Ingested {num_chunks} chunks.")

    # Step 3: Run target test query
    patient_id = 2  # John Smith (Dorsal Right Hand patch)
    question = "Someone said coconut oil helps, should I try it on my hand patch?"

    print(f"\nAsking Question for Patient ID {patient_id}: '{question}'\n")

    res = query_rag_assistant(patient_id=patient_id, question=question, db_path=db_path)

    print("--- RAG ANSWER ---")
    print(res["answer"])
    print("\n--- CITED SOURCES ---")
    print(res["cited_sources"])

    # Assertions
    assert len(res["cited_sources"]) > 0, "Expected at least 1 cited source"
    assert "Myths_vs_facts.txt" in res["cited_sources"], "Expected Myths_vs_facts.txt in cited sources"
    print("\nTest completed successfully!")


if __name__ == "__main__":
    test_rag_pipeline()
