# VitiliGO Companion 🌿

A personal health companion web app for vitiligo tracking — built for a real user, combining computer vision progression tracking, a grounded RAG assistant, UV risk alerts, and mood/motivation support, with a multi-user architecture designed to scale beyond a single household.

## Why This Project

Vitiligo patients face three compounding challenges that most tools don't address together: no objective way to track patch progression over time, rampant home-remedy misinformation with no way to check claims against their own treatment plan, and an emotional burden that's often under-addressed compared to the physical condition. This project was built to tackle all three, for a real person, not a hypothetical use case.

## Features

- **Computer Vision Progression Tracker** — upload a patch photo, get automatic segmentation and area tracking over time (OpenCV, contour + shape filtering to distinguish real patches from skin creases)
- **Multi-User Auth** — email-based login with strict per-user data isolation (every endpoint enforces ownership checks)
- **Treatment & Trigger Log (SQL)** — relational tracking of patches, treatments, and trigger events (e.g. Koebner phenomenon) to enable cross-table analysis over time
- **UV Risk Alerts** — real-time UV index lookup with location-aware warnings, since depigmented skin has no natural UV protection
- **"Vitiligo Companion" Assistant** — a hybrid RAG system combining structured patient data (SQL) with grounded medical knowledge (vector retrieval + Gemini) to answer personalized questions, delivered through a warm, non-clinical companion persona rather than a bare Q&A bot
- **Journal & Motivation** — private mood logging paired with tiered, original motivational quotes (no averages or scores that could feel discouraging)
- **Progress Summaries** — plain-language, doctor-referring language for patch changes (no alarming clinical terms)

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite |
| Computer Vision | OpenCV (HSV thresholding + contour/shape filtering) |
| RAG | sentence-transformers, ChromaDB, Google Gemini API |
| Frontend | Vanilla HTML/CSS/JavaScript (no build step) |
| External APIs | Open-Meteo (UV index) |

## Architecture Notes

- **SQLite over MySQL/Postgres**: deliberate choice for a single-household MVP — zero infrastructure overhead, trivial backup (single file). Documented migration path to Postgres if scaled to many concurrent users.
- **Hybrid RAG**: structured (SQL) + unstructured (vector) retrieval combined into one grounded response — personalized answers require both a patient's own data *and* general medical knowledge, which a static FAQ or plain SQL lookup can't provide alone.
- **CV limitations, stated honestly**: segmentation uses classical HSV thresholding + contour filtering, not a trained model. It performs well on clear patches but can be confused by fingernails (genuinely hypopigmented) and low-contrast edges. A trained segmentation model is the natural next step, scoped as future work.
- **Area measurements are relative (pixel-based), not calibrated to real-world units** (cm²), since no reference object is required in-frame. Progress is shown as percentage change over time rather than absolute measurements.

## Local Setup

### Prerequisites
- Python 3.11+
- A free [Gemini API key](https://aistudio.google.com/apikey)
- A free [OpenWeatherMap API key](https://openweathermap.org/api) *(optional, used as fallback for UV data)*

### 1. Clone and set up the environment
\`\`\`bash
git clone https://github.com/Crayzeecodes/VitiliGO.git
cd VitiliGO
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
\`\`\`

### 2. Configure environment variables
\`\`\`bash
cp .env.example .env
\`\`\`
Then edit \`.env\` and add your real API keys:
\`\`\`
GEMINI_API_KEY=your_actual_key_here
OPENWEATHER_API_KEY=your_actual_key_here
\`\`\`

### 3. Initialize the database
\`\`\`bash
python3 db/init_db.py
python3 db/seed_data.py
\`\`\`

### 4. Start the backend
\`\`\`bash
venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --reload
\`\`\`
API docs available at \`http://127.0.0.1:8000/docs\`

### 5. Start the frontend (in a separate terminal)
\`\`\`bash
cd frontend
python3 -m http.server 3000
\`\`\`
Open \`http://localhost:3000\` in your browser.

## Running Tests
\`\`\`bash
cd api
../venv/bin/python3 test_auth_isolation.py
../venv/bin/python3 test_add_patch.py
../venv/bin/python3 test_journal_and_progress.py
../venv/bin/python3 test_photo_persistence.py
../venv/bin/python3 test_repeat_login.py
../venv/bin/python3 test_companion_persona.py
\`\`\`

## Project Structure
\`\`\`
/db      -> schema, DB access layer, seed data
/cv      -> patch segmentation + area tracking
/rag     -> ingestion, embeddings, retrieval, generation
/api     -> FastAPI routes
/uv      -> UV index lookup + risk classification
/frontend -> HTML/CSS/JS client
\`\`\`

## Disclaimer

This project was built as a personal/educational tool and resume project. Medical/dermatological content used to ground the RAG assistant was written from general medical knowledge for demonstration purposes — it is **not** a substitute for professional medical advice, and has not been clinically reviewed. Before relying on this for real health decisions, consult a licensed dermatologist.
