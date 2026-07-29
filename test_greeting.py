import sys
from pathlib import Path
from fastapi.testclient import TestClient
from main import app
from db.seed_data import seed_data
from db.db import get_user

DB_PATH = Path("db/vitiligo.db").resolve()
client = TestClient(app)

res = client.post("/api/login", json={"email": "jane.doe@example.com", "name": "Jane Doe"})
user_id = res.json()["user_id"]
print(f"Logged in user_id={user_id}")

greet = client.get(f"/api/greeting?user_id={user_id}")
print(greet.status_code)
print(greet.text)
