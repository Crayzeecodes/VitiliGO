"""
Test script: Sign up a brand-new user -> verify POST /api/patches creates patch -> verify patch appears in GET /api/patches.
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


def test_add_patch_for_new_user():
    print("=" * 60)
    print("  Test: Add Patch as Fresh Signed-up User")
    print("=" * 60)

    # 1. Sign up a fresh brand-new user
    login_resp = client.post(
        "/api/login",
        json={"email": "fresh.user@example.com", "name": "Fresh User"},
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    user_data = login_resp.json()
    user_id = user_data["user_id"]
    patient_id = user_data["patient_id"]
    print(f"[SUCCESS] Fresh user signed up: user_id={user_id}, patient_id={patient_id}")

    # 2. Verify initial empty patch list returns 200 + [] (not 404 — fixed in journal task)
    patches_before = client.get(f"/api/patches/{patient_id}", params={"user_id": user_id})
    assert patches_before.status_code == 200, f"Expected 200 empty list, got {patches_before.status_code}: {patches_before.text}"
    assert patches_before.json() == [], f"Expected empty list, got: {patches_before.json()}"
    print("[SUCCESS] Initial patch list is empty — 200 + [] ✓")

    # 3. Create first patch via POST /api/patches
    create_resp = client.post(
        "/api/patches",
        json={
            "patient_id": patient_id,
            "user_id": user_id,
            "body_location": "Left Neck",
            "notes": "Initial size ~2cm, noticed recently",
        },
    )
    assert create_resp.status_code == 201, f"Create patch failed: {create_resp.text}"
    created_patch = create_resp.json()
    patch_id = created_patch["id"]
    assert created_patch["body_location"] == "Left Neck"
    print(f"[SUCCESS] Patch created: patch_id={patch_id}, location='{created_patch['body_location']}'")

    # 4. Verify patch appears in GET /api/patches
    patches_after = client.get(f"/api/patches/{patient_id}", params={"user_id": user_id})
    assert patches_after.status_code == 200, f"Get patches failed: {patches_after.text}"
    patch_list = patches_after.json()
    assert len(patch_list) == 1
    assert patch_list[0]["id"] == patch_id
    assert patch_list[0]["body_location"] == "Left Neck"
    print(f"[SUCCESS] Patch appears in patient's patch list! ({len(patch_list)} patch found)")

    # 5. Verify 403 authorization rejection if another user tries to add patch for this patient_id
    unauth_resp = client.post(
        "/api/patches",
        json={
            "patient_id": patient_id,
            "user_id": 1,  # Jane Doe trying to add patch to Fresh User's patient profile
            "body_location": "Right Arm",
        },
    )
    assert unauth_resp.status_code == 403, f"Expected 403, got {unauth_resp.status_code}"
    print("[SUCCESS] Unauthorized patch creation attempt rejected with 403 Forbidden")

    print("\n" + "=" * 60)
    print("  ALL ADD PATCH TESTS PASSED PERFECTLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_add_patch_for_new_user()
