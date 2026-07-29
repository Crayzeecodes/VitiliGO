"""
API integration test script — hits every endpoint and prints each response.
Run with the server already started:
    cd VitiliGO && venv/bin/uvicorn main:app --port 8000
Then in a second terminal:
    venv/bin/python3 api/test_api.py
"""
import json
import sys
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASE_URL = "http://127.0.0.1:8000/api"
TEST_IMAGE = PROJECT_ROOT / "test_images" / "synthetic_patch.png"

# Ensure seed data + test image exist before running
from cv.generate_test_image import create_synthetic_patch_image
from db.seed_data import seed_data

DB_PATH = PROJECT_ROOT / "db" / "vitiligo.db"
seed_data(DB_PATH)

if not TEST_IMAGE.exists():
    create_synthetic_patch_image(TEST_IMAGE)


def section(title: str) -> None:
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)


def pretty(data) -> None:
    print(json.dumps(data, indent=2, default=str))


# ── 0. POST /login ─────────────────────────────────────────────────────────────
section("POST /api/login  (Jane Doe login)")
resp = requests.post(
    f"{BASE_URL}/login",
    json={"email": "jane.doe@example.com", "name": "Jane Doe"},
    timeout=10,
)
print(f"Status: {resp.status_code}")
pretty(resp.json())
user_id_1 = resp.json()["user_id"]

section("POST /api/login  (John Smith login)")
resp = requests.post(
    f"{BASE_URL}/login",
    json={"email": "john.smith@example.com", "name": "John Smith"},
    timeout=10,
)
print(f"Status: {resp.status_code}")
pretty(resp.json())
user_id_2 = resp.json()["user_id"]


# ── 1. GET /patches/{patient_id} ──────────────────────────────────────────────
section("GET /api/patches/1  (Jane Doe's patches)")
resp = requests.get(f"{BASE_URL}/patches/1", params={"user_id": user_id_1}, timeout=10)
print(f"Status: {resp.status_code}")
pretty(resp.json())


# ── 2. GET /treatments/{patch_id} ─────────────────────────────────────────────
section("GET /api/treatments/1  (treatments for patch #1)")
resp = requests.get(f"{BASE_URL}/treatments/1", params={"user_id": user_id_1}, timeout=10)
print(f"Status: {resp.status_code}")
pretty(resp.json())


# ── 3. GET /triggers/{patch_id} ───────────────────────────────────────────────
section("GET /api/triggers/1  (triggers for patch #1)")
resp = requests.get(f"{BASE_URL}/triggers/1", params={"user_id": user_id_1}, timeout=10)
print(f"Status: {resp.status_code}")
pretty(resp.json())


# ── 4. POST /measurements  (upload synthetic image) ───────────────────────────
section("POST /api/measurements  (upload synthetic patch image)")
with open(TEST_IMAGE, "rb") as f:
    resp = requests.post(
        f"{BASE_URL}/measurements",
        data={"patch_id": 1, "user_id": user_id_1, "notes": "API integration test"},
        files={"image": ("synthetic_patch.png", f, "image/png")},
        timeout=20,
    )
print(f"Status: {resp.status_code}")
pretty(resp.json())


# ── 5. GET /uv-risk?lat=&lon= ─────────────────────────────────────────────────
section("GET /api/uv-risk?lat=18.5679&lon=73.9143  (Pune, India)")
resp = requests.get(f"{BASE_URL}/uv-risk", params={"lat": 18.5679, "lon": 73.9143}, timeout=10)
print(f"Status: {resp.status_code}")
pretty(resp.json())


# ── 6. POST /ask  (RAG assistant) ─────────────────────────────────────────────
section("POST /api/ask  (RAG question for patient 2)")
resp = requests.post(
    f"{BASE_URL}/ask",
    json={
        "patient_id": 2,
        "user_id": user_id_2,
        "question": "Someone said coconut oil helps, should I try it on my hand patch?",
    },
    timeout=30,
)
print(f"Status: {resp.status_code}")
pretty(resp.json())

print("\n\nAll endpoint tests complete.")
