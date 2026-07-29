import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import chromadb
from dotenv import load_dotenv
from google import genai


# Ensure root directory is accessible
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from db.db import (
    get_patient,
    list_measurements_for_patch,
    list_patches_for_patient,
    list_treatments_for_patch,
    list_triggers_for_patch,
)
from rag.ingest import CHROMA_DIR, COLLECTION_NAME, get_embedding_function, ingest_documents

# Load environment variables (.env)
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")


def get_structured_patient_context(patient_id: int, db_path: Optional[Path] = None) -> str:
    """Retrieve structured patient profile, patches, treatments, triggers, and measurements."""
    patient = get_patient(patient_id, db_path=db_path) if db_path else get_patient(patient_id)
    if not patient:
        return f"Patient ID {patient_id} not found."

    context_lines = [
        f"Patient Name: {patient['name']}",
        "Patches & Medical History:",
    ]

    patches = list_patches_for_patient(patient_id, db_path=db_path) if db_path else list_patches_for_patient(patient_id)
    for patch in patches:
        patch_id = patch["id"]
        context_lines.append(f" - Patch #{patch_id} Location: {patch['body_location']} (Notes: {patch['notes'] or 'None'})")

        treatments = list_treatments_for_patch(patch_id, db_path=db_path) if db_path else list_treatments_for_patch(patch_id)
        if treatments:
            context_lines.append("   Treatments:")
            for t in treatments:
                context_lines.append(
                    f"     * {t['treatment_type']} ({t['dosage'] or 'N/A'}, {t['frequency'] or 'N/A'}), Started: {t['start_date']}"
                )

        triggers = list_triggers_for_patch(patch_id, db_path=db_path) if db_path else list_triggers_for_patch(patch_id)
        if triggers:
            context_lines.append("   Triggers:")
            for tr in triggers:
                context_lines.append(f"     * {tr['trigger_name']} (Severity: {tr['severity']}), Logged: {tr['logged_date']}")

    return "\n".join(context_lines)


def retrieve_relevant_chunks(
    question: str, top_k: int = 3, chroma_dir: Path = CHROMA_DIR
) -> Tuple[List[str], List[str]]:
    """Retrieve top-k relevant text chunks and unique cited sources from ChromaDB."""
    # Ensure collection exists and is populated
    client = chromadb.PersistentClient(path=str(chroma_dir))
    embedding_fn = get_embedding_function()

    try:
        collection = client.get_collection(name=COLLECTION_NAME, embedding_function=embedding_fn)
    except Exception:
        print("Chroma collection not found. Ingesting documents...")
        ingest_documents(chroma_dir=chroma_dir)
        collection = client.get_collection(name=COLLECTION_NAME, embedding_function=embedding_fn)

    results = collection.query(query_texts=[question], n_results=top_k)

    retrieved_chunks: List[str] = []
    cited_sources: List[str] = []

    if results and "documents" in results and results["documents"]:
        docs = results["documents"][0]
        metas = results["metadatas"][0] if "metadatas" in results else []

        for doc, meta in zip(docs, metas):
            source_file = meta.get("source", "Unknown Source")
            retrieved_chunks.append(f"[{source_file}]\n{doc}")
            if source_file not in cited_sources:
                cited_sources.append(source_file)

    return retrieved_chunks, cited_sources


def query_rag_assistant(
    patient_id: int,
    question: str,
    db_path: Optional[Path] = None,
    chroma_dir: Path = CHROMA_DIR,
) -> Dict[str, Any]:
    """
    RAG Query Assistant:
    1. Fetches structured patient record from SQLite DB.
    2. Retrieves top-k RAG knowledge chunks from ChromaDB.
    3. Prompts Gemini API for grounded answer.
    4. Returns answer + cited sources.
    """
    # 1. Patient Context
    patient_context = get_structured_patient_context(patient_id, db_path=db_path)

    # 2. Vector DB Retrieval
    retrieved_chunks, cited_sources = retrieve_relevant_chunks(question, top_k=3, chroma_dir=chroma_dir)
    knowledge_context = "\n\n".join(retrieved_chunks)

    # 3. Construct Grounded System & User Prompt
    prompt = f"""You are a warm, friendly, and supportive VitiliGO Companion. You act as an encouraging personal partner on the user's vitiligo journey (not a formal or clinical Q&A bot).

PERSONA & TONE GUIDELINES:
- Respond in a warm, encouraging, empathetic, and friendly tone.
- Use supportive, honest, and gentle language.
- NEVER use alarming or harsh clinical terms like "worsening", "unstable", or "deteriorating".
- If a patch has expanded or changed size, phrase it gently and constructively (e.g., "this patch has changed noticeably - it might be worth mentioning to your dermatologist at your next visit").
- Always validate the user's feelings with warmth while staying grounded in reality.

CRITICAL SAFETY & GROUNDING RULES:
- You must ONLY use the provided Medical Knowledge Context to answer questions regarding medical facts, myths, or treatments.
- Do not make ungrounded medical claims or provide medical diagnoses/prescription advice.
- Always include citations to the source document filenames (e.g., Myths_vs_facts.txt) when citing facts.
- Gently remind the user to consult their dermatologist for personalized medical advice or treatment changes.

--- PATIENT PROFILE & HISTORY ---
{patient_context}

--- RETRIEVED MEDICAL KNOWLEDGE CONTEXT ---
{knowledge_context}

--- USER QUESTION ---
{question}

Provide a warm, friendly, and grounded response answering the user's question using the retrieved context and citing the relevant source files.
"""

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "YOUR_GEMINI_API_KEY_HERE":
        # Fallback response if API key is not configured
        fallback_answer = (
            f"[API Key Warning: GEMINI_API_KEY not set in .env]\n\n"
            f"Grounding Context Retrieved:\n{knowledge_context}\n\n"
            f"Patient Record:\n{patient_context}"
        )
        return {"answer": fallback_answer, "cited_sources": cited_sources}

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )


    return {
        "answer": response.text if response and hasattr(response, "text") else "No response generated.",
        "cited_sources": cited_sources,
    }
