import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from db.db import (
    create_measurement,
    create_patch,
    create_treatment,
    create_trigger,
    create_user,
    get_patient_for_user,
)
from db.init_db import init_db


def seed_data(db_path: Path = Path(__file__).resolve().parent / "vitiligo.db") -> None:
    """Populate database with sample seed data."""
    # Ensure fresh DB schema initialization
    init_db(db_path)

    # 1. Users  (create_user also auto-creates a linked patient profile)
    u1 = create_user(name="Jane Doe", email="jane.doe@example.com", db_path=db_path)
    u2 = create_user(name="John Smith", email="john.smith@example.com", db_path=db_path)

    # 2. Retrieve the auto-created patient IDs
    patient1 = get_patient_for_user(u1, db_path=db_path)
    patient2 = get_patient_for_user(u2, db_path=db_path)
    p1 = patient1["id"]
    p2 = patient2["id"]

    # 3. Patches
    patch1 = create_patch(patient_id=p1, body_location="Left Forearm", notes="Initial patch noticed last year", db_path=db_path)
    patch2 = create_patch(patient_id=p1, body_location="Right Knee", notes="Slight repigmentation ongoing", db_path=db_path)
    patch3 = create_patch(patient_id=p2, body_location="Dorsal Right Hand", notes="Stable boundary", db_path=db_path)

    # 3. Treatments
    create_treatment(
        patch_id=patch1,
        treatment_type="Tacrolimus Ointment 0.1%",
        dosage="Apply twice daily",
        frequency="Daily",
        start_date="2026-01-10",
        notes="Prescribed by dermatologist",
        db_path=db_path,
    )
    create_treatment(
        patch_id=patch2,
        treatment_type="NB-UVB Phototherapy",
        dosage="300 mJ/cm2",
        frequency="3x per week",
        start_date="2026-03-01",
        notes="Clinical therapy sessions",
        db_path=db_path,
    )
    create_treatment(
        patch_id=patch3,
        treatment_type="Topical Corticosteroid",
        dosage="Thin layer",
        frequency="Daily for 2 weeks",
        start_date="2026-05-15",
        end_date="2026-05-29",
        notes="Pulse therapy cycle",
        db_path=db_path,
    )

    # 4. Triggers
    create_trigger(
        patch_id=patch1,
        trigger_name="Sunburn",
        severity="high",
        logged_date="2026-06-20",
        notes="Prolonged sun exposure during beach trip",
        db_path=db_path,
    )
    create_trigger(
        patch_id=patch2,
        trigger_name="Frictional Stress (Kneepad)",
        severity="medium",
        logged_date="2026-07-01",
        notes="Tight gear during gardening",
        db_path=db_path,
    )
    create_trigger(
        patch_id=patch3,
        trigger_name="Emotional Stress",
        severity="medium",
        logged_date="2026-07-10",
        notes="Work deadline pressure",
        db_path=db_path,
    )

    # 5. Measurements
    create_measurement(
        patch_id=patch1,
        area_sq_cm=4.25,
        image_path="/test_images/patch1_baseline.png",
        notes="Baseline segment analysis",
        db_path=db_path,
    )
    create_measurement(
        patch_id=patch1,
        area_sq_cm=3.90,
        image_path="/test_images/patch1_followup1.png",
        notes="5% reduction observed",
        db_path=db_path,
    )
    create_measurement(
        patch_id=patch2,
        area_sq_cm=8.50,
        image_path="/test_images/patch2_baseline.png",
        notes="Right knee measurement",
        db_path=db_path,
    )
    create_measurement(
        patch_id=patch3,
        area_sq_cm=2.10,
        image_path="/test_images/patch3_baseline.png",
        notes="Right hand dorsal measurement",
        db_path=db_path,
    )

    print("Seed data populated successfully.")


if __name__ == "__main__":
    seed_data()
