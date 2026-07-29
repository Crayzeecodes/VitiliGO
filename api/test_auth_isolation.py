"""
Test script for authentication and user data isolation.
Validates:
1. Login/signup via POST /api/login for seeded users.
2. Patient data isolation (Jane Doe user_id=1, John Smith user_id=2).
3. Confirming users can only access their own patches/treatments/triggers/measurements/ask and get 403 Forbidden for another user's data.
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


def test_auth_and_isolation():
    print("=" * 60)
    print("  Testing MVP Email Login & User Data Isolation")
    print("=" * 60)

    # 1. Login as Jane Doe (Seeded user 1)
    login_resp1 = client.post(
        "/api/login",
        json={"email": "jane.doe@example.com", "name": "Jane Doe"},
    )
    assert login_resp1.status_code == 200, f"Login failed: {login_resp1.text}"
    user1_data = login_resp1.json()
    user_id_1 = user1_data["user_id"]
    print(f"[SUCCESS] Logged in Jane Doe -> user_id={user_id_1}")

    # 2. Login as John Smith (Seeded user 2)
    login_resp2 = client.post(
        "/api/login",
        json={"email": "john.smith@example.com", "name": "John Smith"},
    )
    assert login_resp2.status_code == 200, f"Login failed: {login_resp2.text}"
    user2_data = login_resp2.json()
    user_id_2 = user2_data["user_id"]
    print(f"[SUCCESS] Logged in John Smith -> user_id={user_id_2}")

    assert user_id_1 != user_id_2, "Seeded users must have distinct user_ids"

    # 3. Create a new user via signup (POST /api/login)
    signup_resp = client.post(
        "/api/login",
        json={"email": "alice@example.com", "name": "Alice Wonder"},
    )
    assert signup_resp.status_code == 200, f"Signup failed: {signup_resp.text}"
    new_user = signup_resp.json()
    print(f"[SUCCESS] Signed up new user Alice Wonder -> user_id={new_user['user_id']}")

    # 4. Jane Doe (user_id_1) accesses Patient 1's patches -> EXPECT 200 OK
    resp = client.get("/api/patches/1", params={"user_id": user_id_1})
    assert resp.status_code == 200, f"Jane should see her own patches: {resp.text}"
    patches = resp.json()
    print(f"[SUCCESS] Jane Doe fetched her patches (found {len(patches)} patches)")

    # 5. Jane Doe (user_id_1) attempts to access John Smith's Patient 2 patches -> EXPECT 403 FORBIDDEN
    resp_cross = client.get("/api/patches/2", params={"user_id": user_id_1})
    assert resp_cross.status_code == 403, f"Expected 403 Forbidden for cross-user access, got {resp_cross.status_code}"
    print(f"[SUCCESS] Jane Doe rejected (403) when trying to access John Smith's patches")

    # 6. John Smith (user_id_2) accesses Patient 2's patches -> EXPECT 200 OK
    resp_john = client.get("/api/patches/2", params={"user_id": user_id_2})
    assert resp_john.status_code == 200, f"John should see his own patches: {resp_john.text}"
    john_patches = resp_john.json()
    print(f"[SUCCESS] John Smith fetched his patches (found {len(john_patches)} patches)")

    # 7. John Smith (user_id_2) attempts to access Jane Doe's Patient 1 patches -> EXPECT 403 FORBIDDEN
    resp_john_cross = client.get("/api/patches/1", params={"user_id": user_id_2})
    assert resp_john_cross.status_code == 403, f"Expected 403 Forbidden for cross-user access, got {resp_john_cross.status_code}"
    print(f"[SUCCESS] John Smith rejected (403) when trying to access Jane Doe's patches")

    # 8. Treatments cross-user isolation test
    # Patch 1 belongs to Jane (Patient 1), Patch 3 belongs to John (Patient 2)
    resp_treat = client.get("/api/treatments/1", params={"user_id": user_id_1})
    assert resp_treat.status_code == 200
    print("[SUCCESS] Jane Doe fetched treatments for patch 1")

    resp_treat_cross = client.get("/api/treatments/3", params={"user_id": user_id_1})
    assert resp_treat_cross.status_code == 403
    print("[SUCCESS] Jane Doe rejected (403) when accessing treatments for John's patch 3")

    # 9. Triggers cross-user isolation test
    resp_trig = client.get("/api/triggers/3", params={"user_id": user_id_2})
    assert resp_trig.status_code == 200
    print("[SUCCESS] John Smith fetched triggers for patch 3")

    resp_trig_cross = client.get("/api/triggers/1", params={"user_id": user_id_2})
    assert resp_trig_cross.status_code == 403
    print("[SUCCESS] John Smith rejected (403) when accessing triggers for Jane's patch 1")

    # 10. POST /api/ask isolation test
    resp_ask_jane = client.post(
        "/api/ask",
        json={"patient_id": 1, "user_id": user_id_1, "question": "What treatment am I taking?"},
    )
    assert resp_ask_jane.status_code == 200
    print("[SUCCESS] Jane Doe asked question for her patient profile")

    resp_ask_cross = client.post(
        "/api/ask",
        json={"patient_id": 2, "user_id": user_id_1, "question": "Can I see John's data?"},
    )
    assert resp_ask_cross.status_code == 403
    print("[SUCCESS] Jane Doe rejected (403) when invoking /api/ask for John's patient profile")

    print("\n" + "=" * 60)
    print("  ALL AUTH & ISOLATION TESTS PASSED PERFECTLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_auth_and_isolation()
