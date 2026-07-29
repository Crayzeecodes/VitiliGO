"""
Test script for real photo upload and image persistence.
Validates:
1. Creating a real PNG image file on the fly (using PIL/numpy or simple byte buffer).
2. Posting measurement via POST /api/measurements.
3. Confirming the file is saved to disk in /uploads/patches/.
4. Confirming the measurement record in DB contains the relative image_path starting with /uploads/patches/.
5. Confirming GET /api/measurements/{patch_id} returns the saved image_path.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2
import numpy as np
from fastapi.testclient import TestClient
from main import app
from db.seed_data import seed_data

DB_PATH = PROJECT_ROOT / "db" / "vitiligo.db"
seed_data(DB_PATH)

client = TestClient(app)


def test_real_photo_upload_persistence():
    print("=" * 60)
    print("  Test: Real Photo Upload & Image Persistence")
    print("=" * 60)

    # 1. Login user Jane Doe (user_id=1, patient_id=1, patch_id=1)
    login_resp = client.post(
        "/api/login",
        json={"email": "jane.doe@example.com", "name": "Jane Doe"},
    )
    assert login_resp.status_code == 200
    user_id = login_resp.json()["user_id"]

    # 2. Generate a real test skin patch image (200x200 PNG) in memory
    img = np.zeros((200, 200, 3), dtype=np.uint8)
    img[:] = (100, 120, 180)  # Skin tone base
    # Add depigmented white patch area
    cv2.circle(img, (100, 100), 40, (240, 240, 255), -1)

    is_success, buffer = cv2.imencode(".png", img)
    assert is_success, "Failed to encode PNG image"
    image_bytes = buffer.tobytes()

    # 3. Upload real photo to POST /api/measurements
    upload_resp = client.post(
        "/api/measurements",
        data={"patch_id": 1, "user_id": user_id, "notes": "Real photo upload test"},
        files={"image": ("test_patch_photo.png", image_bytes, "image/png")},
    )

    assert upload_resp.status_code == 200, f"Upload failed: {upload_resp.text}"
    data = upload_resp.json()
    print(f"[SUCCESS] Measurement response: {data}")

    image_path = data["image_path"]
    assert image_path.startswith("/uploads/patches/patch_1_"), f"Unexpected image path format: {image_path}"
    assert data["area_pixels"] > 0, "CV segmentation area should be non-zero"
    
    debug_image_path = data.get("debug_image_path")
    assert debug_image_path and debug_image_path.endswith("_debug.png"), f"Unexpected debug image path: {debug_image_path}"

    # 4. Verify original & debug overlay files actually exist on local disk
    disk_file_path = PROJECT_ROOT / image_path.lstrip("/")
    assert disk_file_path.exists(), f"Original image file not found on disk at {disk_file_path}"
    
    debug_disk_file_path = PROJECT_ROOT / debug_image_path.lstrip("/")
    assert debug_disk_file_path.exists(), f"Debug overlay image file not found on disk at {debug_disk_file_path}"
    print(f"[SUCCESS] Original & debug overlay saved on disk: {disk_file_path.name}, {debug_disk_file_path.name}")

    # 5. Verify GET /api/measurements/1 returns the image_path
    list_resp = client.get("/api/measurements/1", params={"user_id": user_id})
    assert list_resp.status_code == 200
    measurements = list_resp.json()
    assert len(measurements) >= 1
    newest_m = measurements[0]  # sorted DESC
    assert newest_m["image_path"] == image_path
    print(f"[SUCCESS] DB record correctly links relative image_path: {newest_m['image_path']}")

    # 6. Verify static file serving via GET /uploads/patches/...
    static_resp = client.get(image_path)
    assert static_resp.status_code == 200, f"Static file request failed with {static_resp.status_code}"
    print(f"[SUCCESS] Static file endpoint successfully served image (HTTP 200)")

    print("\n" + "=" * 60)
    print("  REAL PHOTO UPLOAD & PERSISTENCE TEST PASSED PERFECTLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_real_photo_upload_persistence()
