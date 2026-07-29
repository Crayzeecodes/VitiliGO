"""
Test: GET /api/journal/{patient_id} returns 200 with empty entries array
      for a fresh user (zero entries), not 403/404/error.
      Also confirms existing entries still render for a user who has logged them.
      Cross-user access remains blocked with 403.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from main import app
from db.seed_data import seed_data

DB_PATH = PROJECT_ROOT / "db" / "vitiligo.db"
seed_data(DB_PATH)

client = TestClient(app)

SEPARATOR = "=" * 60

print(SEPARATOR)
print("  Test: Journal Empty State & Entries Rendering")
print(SEPARATOR)

# ── helper: create a brand-new user via /api/login (creates on first call) ────
def login_new(email, name):
    res = client.post("/api/login", json={"email": email, "name": name})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["user_id"], res.json()["patient_id"]

# ── 1. Fresh user with zero journal entries ────────────────────────────────────
user_id, patient_id = login_new("freshuser_journal_empty@test.com", "Fresh Journal User")
print(f"[OK] Fresh user logged in  user_id={user_id}  patient_id={patient_id}")

# ── 2. GET journal — must return 200 + empty list, not 403/404 ────────────────
res = client.get(f"/api/journal/{patient_id}?user_id={user_id}")
assert res.status_code == 200, (
    f"Expected 200 for zero-entry patient, got {res.status_code}: {res.text}"
)
body = res.json()
assert "entries" in body, f"Response missing 'entries' key: {body}"
assert body["entries"] == [], (
    f"Expected empty list for fresh user, got: {body['entries']}"
)
print("[OK] Fresh user journal -> HTTP 200 with [] (friendly empty state will render) ✓")

# ── 3. Log one entry, then confirm GET returns it ─────────────────────────────
post_res = client.post("/api/journal", json={
    "patient_id": patient_id,
    "user_id":    user_id,
    "entry_text": "Feeling cautiously optimistic today.",
    "mood_score": 4,
})
assert post_res.status_code == 201, f"Journal POST failed: {post_res.text}"
quote = post_res.json().get("motivational_quote", "")
print(f"[OK] Logged entry (mood=4) -> quote: '{quote}'")

res2 = client.get(f"/api/journal/{patient_id}?user_id={user_id}")
assert res2.status_code == 200, f"Expected 200 after entry, got {res2.status_code}"
entries = res2.json()["entries"]
assert len(entries) == 1, f"Expected 1 entry, got {len(entries)}"
assert entries[0]["entry_text"] == "Feeling cautiously optimistic today.", \
    f"Entry text mismatch: {entries[0]['entry_text']}"
print("[OK] After logging, GET journal returns 1 entry correctly ✓")

# ── 4. Cross-user access still blocked (403) ──────────────────────────────────
other_user_id, _ = login_new("other_journal_test@test.com", "Other Journal User")
cross_res = client.get(f"/api/journal/{patient_id}?user_id={other_user_id}")
assert cross_res.status_code == 403, (
    f"Expected 403 for cross-user access, got {cross_res.status_code}: {cross_res.text}"
)
print("[OK] Cross-user journal access correctly blocked with 403 ✓")

print()
print(SEPARATOR)
print("  ALL JOURNAL EMPTY STATE TESTS PASSED!")
print(SEPARATOR)
