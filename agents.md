# VitiliGO Agent Guidelines & Architecture

## Tech Stack & Core Dependencies
- **Language & Framework**: Python 3.10+, FastAPI, Uvicorn
- **Database**: SQLite (SQLAlchemy / Alembic for ORM & migrations)
- **Computer Vision (CV)**: OpenCV, PyTorch / torchvision, PIL
- **RAG & Search**: LangChain / LlamaIndex, ChromaDB / FAISS, OpenAI / HuggingFace embeddings

## Folder Structure
```text
/VitiliGO
├── AGENTS.md               # Developer/Agent guidelines & system architecture
├── requirements.txt        # Project python dependencies
├── main.py                 # FastAPI application entrypoint
├── db/                     # Database models, schemas, and migrations
├── cv/                     # Computer Vision pipelines & model inference
├── rag/                    # RAG pipelines, vector store & embeddings
└── api/                    # FastAPI routes/endpoints & controllers
```

## Coding Conventions
- **Style Standard**: PEP8 compliant (formatted via `black` & `isort`, checked via `flake8`/`ruff`).
- **Type Annotations**: Enforce strict type hints (`typing` module / standard types) on all function signatures & API payloads.
- **FastAPI Standards**: Use Pydantic models for request/response validation; dependency injection for DB sessions.
- **Async & IO**: Use standard `async`/`await` handlers for I/O bound routes and non-blocking tasks.
