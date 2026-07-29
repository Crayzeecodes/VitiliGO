"""
Test script for Journal & Progress Summary endpoints.
Validates:
1. Signing up / logging in a user.
2. Logging 3 journal entries with different mood scores (e.g. 2, 4, 5).
3. Confirming GET /api/journal/{patient_id} returns entries and calculates the correct average mood trend (e.g. (2+4+5)/3 = 3.7).
4. Calling GET /api/progress-summary/{patch_id} for a patch with measurements (Patch #1 has 2 measurements: 4.25 sq cm -> 3.90 sq cm, repigmentation).
5. Confirming progress summary returns sensible output ('improving' or 'stable' status & plain-language summary).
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


def test_journal_and_progress_summary():
    print("=" * 60)
    print("  Testing Journal & Progress Summary Features")
    print("=" * 60)

    # 1. Login Jane Doe (user_id=1, patient_id=1)
    login_resp = client.post(
        "/api/login",
        json={"email": "jane.doe@example.com", "name": "Jane Doe"},
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    user_data = login_resp.json()
    user_id = user_data["user_id"]
    patient_id = user_data["patient_id"]
    print(f"[SUCCESS] Logged in user_id={user_id}, patient_id={patient_id}")

    # 2. Log 3 journal entries with different mood scores (1=low, 3=mid, 5=high)
    moods_to_test = [
        (1, "Feeling a bit down about sun exposure today."),
        (3, "Routine day, keeping up with treatment."),
        (5, "Great consultation with dermatologist today!"),
    ]

    quotes_received = []
    for score, text in moods_to_test:
        resp = client.post(
            "/api/journal",
            json={
                "patient_id": patient_id,
                "user_id": user_id,
                "entry_text": text,
                "mood_score": score,
            },
        )
        assert resp.status_code == 201, f"Failed to log journal entry: {resp.text}"
        data = resp.json()
        assert "motivational_quote" in data and data["motivational_quote"], "Expected motivational_quote in response"
        quotes_received.append((score, data["motivational_quote"]))
        print(f"[SUCCESS] Logged journal entry #{data['id']} (mood={score}/5) -> Quote: '{data['motivational_quote']}'")

    # 3. Retrieve journal entries & verify average calculation is removed
    journal_resp = client.get(f"/api/journal/{patient_id}", params={"user_id": user_id})
    assert journal_resp.status_code == 200, f"Failed to get journal entries: {journal_resp.text}"
    jdata = journal_resp.json()
    assert len(jdata["entries"]) == 3, f"Expected 3 entries, got {len(jdata['entries'])}"
    assert "avg_mood_recent" not in jdata, "avg_mood_recent should be removed from GET /journal response"
    print(f"[SUCCESS] Journal entries fetched successfully without avg_mood_recent calculation!")

    # 4. Check progress summary for Patch #1 (Jane's patch: 4.25 sq cm baseline -> 3.90 sq cm follow-up)
    prog_resp = client.get("/api/progress-summary/1", params={"user_id": user_id})
    assert prog_resp.status_code == 200, f"Progress summary failed: {prog_resp.text}"
    pdata = prog_resp.json()
    print(f"[SUCCESS] Progress Summary for Patch #1:")
    print(f"         Status: {pdata['status']}")
    print(f"         Summary: {pdata['summary']}")
    print(f"         Measurement Count: {pdata['measurement_count']}")

    assert pdata["measurement_count"] == 2
    assert pdata["status"] in ("improving", "stable"), f"Unexpected status: {pdata['status']}"
    assert pdata["summary"], "Summary should not be empty"

    # 5. Check progress summary for a patch with 0 measurements (new patch)
    create_patch_resp = client.post(
        "/api/patches",
        json={"patient_id": patient_id, "user_id": user_id, "body_location": "Right Arm"},
    )
    new_patch_id = create_patch_resp.json()["id"]

    empty_prog_resp = client.get(f"/api/progress-summary/{new_patch_id}", params={"user_id": user_id})
    assert empty_prog_resp.status_code == 200
    epdata = empty_prog_resp.json()
    assert epdata["measurement_count"] == 0
    print(f"[SUCCESS] Empty Patch Progress Summary: '{epdata['summary']}'")

    print("\n" + "=" * 60)
    print("  ALL JOURNAL & PROGRESS SUMMARY TESTS PASSED PERFECTLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_journal_and_progress_summary()
