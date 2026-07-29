"""
Test: Companion persona features (warm toasts & progress summary phrasing).
Validates:
1. Progress summary for a patch showing area expansion uses supportive, doctor-referring phrasing:
   "This patch has changed noticeably ... worth mentioning at your next dermatologist visit"
   and avoids alarmist/clinical wording.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from main import app
from db.seed_data import seed_data
from db.db import create_measurement

DB_PATH = PROJECT_ROOT / "db" / "vitiligo.db"
seed_data(DB_PATH)

client = TestClient(app)

SEPARATOR = "=" * 60

print(SEPARATOR)
print("  Testing Companion Persona & Progress Wording")
print(SEPARATOR)

# Login existing user
res = client.post("/api/login", json={"email": "jane.doe@example.com", "name": "Jane Doe"})
assert res.status_code == 200
user_id = res.json()["user_id"]

# Create a fresh patch for user Jane Doe (patient_id=1)
from db.db import create_patch
fresh_patch_id = create_patch(patient_id=1, body_location="Test Shoulder", db_path=DB_PATH)
create_measurement(patch_id=fresh_patch_id, area_sq_cm=1000.0, db_path=DB_PATH)
create_measurement(patch_id=fresh_patch_id, area_sq_cm=1200.0, db_path=DB_PATH)

summary_res = client.get(f"/api/progress-summary/{fresh_patch_id}?user_id={user_id}")
assert summary_res.status_code == 200, f"Failed progress summary: {summary_res.text}"
data = summary_res.json()

summary_text = data["summary"]
print(f"[OK] Summary text: '{summary_text}'")

assert "changed noticeably" in summary_text, "Summary should mention 'changed noticeably'"
assert "dermatologist visit" in summary_text, "Summary should refer user to dermatologist visit"
assert "worsening" not in summary_text.lower(), "Summary text should avoid alarmist 'worsening' wording"
assert "unstable" not in summary_text.lower(), "Summary text should avoid alarmist 'unstable' wording"

print(f"[SUCCESS] Progress summary uses warm, doctor-referring wording!")
print(SEPARATOR)
