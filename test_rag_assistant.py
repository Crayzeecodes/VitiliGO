import sys
from pathlib import Path
from fastapi.testclient import TestClient
from main import app
from db.seed_data import seed_data

DB_PATH = Path("db/vitiligo.db").resolve()
client = TestClient(app)

res = client.post("/api/login", json={"email": "jane.doe@example.com", "name": "Jane Doe"})
user_id = res.json()["user_id"]

# Send a message to the RAG assistant
chat_res = client.post("/api/ask", json={
    "patient_id": res.json()["patient_id"],
    "user_id": user_id,
    "question": "My patch on my arm seems to be growing. What should I do? I am getting very worried."
})

print("Status:", chat_res.status_code)
print("\nResponse:")
print(chat_res.json()["answer"])
print("\nSources:")
print(chat_res.json()["cited_sources"])
