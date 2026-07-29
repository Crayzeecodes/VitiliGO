"""
Smoke test: brand-new user signup via POST /api/login
→ creates user + patient profile automatically
→ login response includes patient_id
→ patches endpoint returns 404 (clean, no 403)
→ login response for same email (existing user) returns same patient_id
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


def test_new_user_auto_patient():
    print("=" * 60)
    print("  Smoke Test: New User Signup → Auto Patient Profile")
    print("=" * 60)

    # 1. Sign up a brand-new user
    resp = client.post(
        "/api/login",
        json={"email": "newuser@example.com", "name": "New User"},
    )
    assert resp.status_code == 200, f"Signup failed: {resp.text}"
    data = resp.json()
    assert "patient_id" in data, f"Response missing patient_id: {data}"
    user_id = data["user_id"]
    patient_id = data["patient_id"]
    print(f"[SUCCESS] New user created: user_id={user_id}, patient_id={patient_id}")

    # 2. Patches endpoint should return 404 (empty, not 403)
    patches_resp = client.get(f"/api/patches/{patient_id}", params={"user_id": user_id})
    assert patches_resp.status_code == 404, (
        f"Expected 404 (no patches yet) for new user, got {patches_resp.status_code}: {patches_resp.text}"
    )
    print(f"[SUCCESS] /api/patches/{patient_id} returned 404 (empty, not access-denied)")

    # 3. Confirm cross-user 403 still works: new user cannot access Jane's patient_id=1
    cross_resp = client.get("/api/patches/1", params={"user_id": user_id})
    assert cross_resp.status_code == 403, (
        f"Expected 403 for cross-user access, got {cross_resp.status_code}"
    )
    print(f"[SUCCESS] New user rejected (403) when accessing seeded patient #1")

    # 4. Logging in again with same email returns the SAME patient_id (idempotent)
    resp2 = client.post(
        "/api/login",
        json={"email": "newuser@example.com", "name": "New User"},
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["user_id"] == user_id, "Re-login should return same user_id"
    assert data2["patient_id"] == patient_id, "Re-login should return same patient_id"
    print(f"[SUCCESS] Re-login is idempotent: same user_id={user_id}, patient_id={patient_id}")

    print("\n" + "=" * 60)
    print("  ALL NEW USER FLOW TESTS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    test_new_user_auto_patient()
