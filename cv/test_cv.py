import sys
from pathlib import Path

# Ensure root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cv.generate_test_image import create_synthetic_patch_image
from cv.tracker import segment_patch, track_patch_measurement
from db.db import list_measurements_for_patch
from db.seed_data import seed_data


def test_cv_pipeline():
    test_dir = PROJECT_ROOT / "test_images"
    test_img_path = test_dir / "synthetic_patch.png"

    # Step 1: Ensure test image exists or generate synthetic image
    if not test_img_path.exists():
        print("Test image not found. Generating synthetic image...")
        create_synthetic_patch_image(test_img_path)
    
    print(f"Testing segmentation on: {test_img_path}")

    # Step 2: Test segmentation standalone
    area_pixels, mask = segment_patch(str(test_img_path))
    print(f"Segmentation successful! Patch area: {area_pixels} pixels.")
    assert area_pixels > 0, "Area must be greater than zero!"

    # Step 3: Test DB integration
    db_path = PROJECT_ROOT / "db" / "vitiligo.db"
    seed_data(db_path)

    patch_id = 1
    measurement_id = track_patch_measurement(
        patch_id=patch_id,
        image_path=str(test_img_path),
        notes="Automated CV segment test",
        db_path=db_path,
    )
    print(f"Measurement persisted to DB with ID: {measurement_id}")

    # Step 4: Verify record in DB
    measurements = list_measurements_for_patch(patch_id, db_path=db_path)
    created_measurement = next((m for m in measurements if m["id"] == measurement_id), None)
    print(f"Verified created DB measurement record: {created_measurement}")

    assert created_measurement is not None
    assert created_measurement["area_sq_cm"] == float(area_pixels)
    print("CV pipeline verification completed successfully!")



if __name__ == "__main__":
    test_cv_pipeline()
