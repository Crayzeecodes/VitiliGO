"""
Test repeat login & patch persistence flow end-to-end.
Steps:
1. Log in as a new user (test_repeat@example.com).
2. Create a patch ("Left Wrist").
3. Log in AGAIN with the exact same email (test_repeat@example.com).
4. Confirm:
   - user_id and patient_id returned on 2nd login MATCH the 1st login.
   - GET /api/patches/{patient_id}?user_id={user_id} returns the previously added patch ("Left Wrist").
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


def test_repeat_login_patch_persistence():
    print("=" * 60)
    print("  Testing Repeat Login & Patch Persistence")
    print("=" * 60)

    # 1. First-time Signup / Login
    email = "repeat_user@example.com"
    name = "Repeat Tester"

    login1_resp = client.post("/api/login", json={"email": email, "name": name})
    assert login1_resp.status_code == 200, f"Login 1 failed: {login1_resp.text}"
    data1 = login1_resp.json()
    user_id1 = data1["user_id"]
    patient_id1 = data1["patient_id"]
    print(f"[SUCCESS 1st LOGIN] user_id={user_id1}, patient_id={patient_id1}")

    # 2. Add a patch for this user
    patch_resp = client.post(
        "/api/patches",
        json={"patient_id": patient_id1, "user_id": user_id1, "body_location": "Left Wrist", "notes": "Initial test patch"},
    )
    assert patch_resp.status_code == 201, f"Create patch failed: {patch_resp.text}"
    created_patch_id = patch_resp.json()["id"]
    print(f"[SUCCESS PATCH CREATED] patch_id={created_patch_id} ('Left Wrist') for patient_id={patient_id1}")

    # 3. Perform Repeat Login with the exact same email
    login2_resp = client.post("/api/login", json={"email": email, "name": name})
    assert login2_resp.status_code == 200, f"Login 2 failed: {login2_resp.text}"
    data2 = login2_resp.json()
    user_id2 = data2["user_id"]
    patient_id2 = data2["patient_id"]
    print(f"[SUCCESS 2nd LOGIN] user_id={user_id2}, patient_id={patient_id2}")

    # Verify ID persistence
    assert user_id1 == user_id2, f"User IDs do not match! {user_id1} != {user_id2}"
    assert patient_id1 == patient_id2, f"Patient IDs do not match! {patient_id1} != {patient_id2}"
    print("[SUCCESS MATCH] user_id and patient_id match perfectly across logins.")

    # 4. Fetch patches automatically triggered after repeat login
    patches_resp = client.get(f"/api/patches/{patient_id2}", params={"user_id": user_id2})
    assert patches_resp.status_code == 200, f"Fetch patches failed: {patches_resp.text}"
    patches_list = patches_resp.json()
    print(f"[SUCCESS FETCH PATCHES] Found {len(patches_list)} patch(es):", patches_list)

    assert len(patches_list) == 1, f"Expected 1 patch, got {len(patches_list)}"
    assert patches_list[0]["id"] == created_patch_id
    assert patches_list[0]["body_location"] == "Left Wrist"

    print("\n" + "=" * 60)
    print("  REPEAT LOGIN & PATCH PERSISTENCE TEST PASSED PERFECTLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_repeat_login_patch_persistence()
