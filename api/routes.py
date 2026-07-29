import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cv.tracker import track_patch_measurement
from db.db import (
    create_journal_entry,
    create_patch,
    create_user,
    get_connection,
    get_patch,
    get_patient,
    get_patient_for_user,
    get_user,
    is_patch_owned_by_user,
    is_patient_owned_by_user,
    list_journal_entries_for_patient,
    list_measurements_for_patch,
    list_patches_for_patient,
    list_treatments_for_patch,
    list_triggers_for_patch,
)
from rag.query import query_rag_assistant
from uv.uv_alert import get_uv_by_coords

router = APIRouter()


# ─── Request / Response models ────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str
    name: str


class LoginResponse(BaseModel):
    user_id: int
    patient_id: int
    email: str
    name: str


class AskRequest(BaseModel):
    patient_id: int
    user_id: int
    question: str


class AskResponse(BaseModel):
    answer: str
    cited_sources: List[str]


class MeasurementResponse(BaseModel):
    measurement_id: int
    patch_id: int
    area_pixels: float
    image_path: str
    debug_image_path: str | None = None


class UVRiskResponse(BaseModel):
    lat: float
    lon: float
    uv_index: float
    risk_level: str
    warning: str | None


class CreatePatchRequest(BaseModel):
    patient_id: int
    user_id: int
    body_location: str
    notes: str = ""


class CreatePatchResponse(BaseModel):
    id: int
    patient_id: int
    body_location: str
    notes: str | None
    created_at: str | None


class JournalEntryRequest(BaseModel):
    patient_id: int
    user_id: int
    entry_text: str
    mood_score: int


class JournalEntryResponse(BaseModel):
    id: int
    patient_id: int
    entry_text: str
    mood_score: int
    created_at: str | None
    motivational_quote: str | None = None


class JournalListResponse(BaseModel):
    entries: List[Dict[str, Any]]


class ProgressSummaryResponse(BaseModel):
    patch_id: int
    status: str
    summary: str
    measurement_count: int
    latest_area: float | None



class GreetingResponse(BaseModel):
    message: str
    user_id: int
    has_patches: bool
    recent_patch_location: str | None = None


# ─── AUTH: POST /login & GET /greeting ────────────────────────────────────────

@router.get("/greeting", response_model=GreetingResponse, summary="Get short personalized session greeting")
async def get_greeting_endpoint(user_id: int) -> Dict[str, Any]:
    """
    Returns a warm, lightweight, personalized greeting referencing the user's name
    and recent patch (if any). Does NOT invoke Gemini/LLM to remain fast.
    """
    user = get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User #{user_id} not found")

    patient = get_patient_for_user(user_id)
    patches = list_patches_for_patient(patient["id"]) if patient else []

    first_name = user["name"].split()[0]
    has_patches = len(patches) > 0
    recent_patch_location = patches[0]["body_location"] if has_patches else None

    if has_patches:
        msg = f"Welcome back, {first_name}! Warm wishes on your journey today. We're keeping an eye on your {recent_patch_location} patch together."
    else:
        msg = f"Welcome, {first_name}! We're glad you're here. Take things one step at a time on your vitiligo companion journey."

    return {
        "message": msg,
        "user_id": user_id,
        "has_patches": has_patches,
        "recent_patch_location": recent_patch_location,
    }

@router.post("/login", response_model=LoginResponse, summary="Email-based login or signup")
async def login_endpoint(body: LoginRequest) -> Dict[str, Any]:
    """
    Takes email and name, creates the user if new (signup) or fetches existing,
    and returns user_id.
    """
    email = body.email.strip()
    name = body.name.strip()
    if not email or not name:
        raise HTTPException(status_code=400, detail="Email and name are required")

    user_id = create_user(email=email, name=name)
    user = get_user(user_id)
    if not user:
        raise HTTPException(status_code=500, detail="User creation failed")

    patient = get_patient_for_user(user_id)
    if not patient:
        raise HTTPException(status_code=500, detail="Patient profile creation failed")

    return {
        "user_id": user["id"],
        "patient_id": patient["id"],
        "email": user["email"],
        "name": user["name"],
    }


# ─── CV: POST /measurements ───────────────────────────────────────────────────

@router.post("/measurements", response_model=MeasurementResponse, summary="Upload image and record CV measurement")
async def create_measurement_endpoint(
    patch_id: int = Form(..., description="ID of the patch this image belongs to"),
    user_id: int = Form(..., description="ID of the requesting user"),
    notes: str = Form("", description="Optional notes for this measurement"),
    image: UploadFile = File(..., description="Patch image file (PNG/JPG)"),
) -> Dict[str, Any]:
    """
    Upload a patch image, run CV segmentation, and store the relative pixel area
    in the measurements table. Rejects if patch does not belong to user_id.
    """
    if not is_patch_owned_by_user(patch_id, user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patch_id={patch_id} does not belong to user_id={user_id}",
        )

    import time
    stem = Path(image.filename).stem if image.filename else "image"
    suffix = Path(image.filename).suffix if image.filename and Path(image.filename).suffix else ".png"
    timestamp = int(time.time() * 1000)
    upload_dir = PROJECT_ROOT / "uploads" / "patches"
    upload_dir.mkdir(parents=True, exist_ok=True)

    saved_filename = f"patch_{patch_id}_{timestamp}{suffix}"
    saved_file_path = upload_dir / saved_filename
    relative_image_path = f"/uploads/patches/{saved_filename}"

    debug_filename = f"patch_{patch_id}_{timestamp}_debug{suffix}"
    debug_file_path = upload_dir / debug_filename
    relative_debug_path = f"/uploads/patches/{debug_filename}"

    with open(saved_file_path, "wb") as f:
        shutil.copyfileobj(image.file, f)

    try:
        measurement_id = track_patch_measurement(
            patch_id=patch_id,
            image_path=str(saved_file_path),
            notes=notes or None,
            debug_output_path=str(debug_file_path),
        )
        # Update measurement record with relative_image_path
        with get_connection() as conn:
            conn.execute(
                "UPDATE measurements SET image_path = ? WHERE id = ?",
                (relative_image_path, measurement_id),
            )
            conn.commit()
    except FileNotFoundError as exc:
        saved_file_path.unlink(missing_ok=True)
        debug_file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        saved_file_path.unlink(missing_ok=True)
        debug_file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"CV processing failed: {exc}") from exc

    # Retrieve the newly stored record to return area
    measurements = list_measurements_for_patch(patch_id)
    record = next((m for m in measurements if m["id"] == measurement_id), None)

    return {
        "measurement_id": measurement_id,
        "patch_id": patch_id,
        "area_pixels": record["area_sq_cm"] if record else 0.0,
        "image_path": relative_image_path,
        "debug_image_path": relative_debug_path if debug_file_path.exists() else None,
    }


# ─── RAG: POST /ask ───────────────────────────────────────────────────────────

@router.post("/ask", response_model=AskResponse, summary="Ask a question about vitiligo using patient context")
async def ask_question(body: AskRequest) -> Dict[str, Any]:
    """
    Retrieves relevant knowledge chunks from ChromaDB, combines with the
    patient's DB record, and calls Gemini for a grounded, cited answer.
    Rejects if patient_id does not belong to user_id.
    """
    if not is_patient_owned_by_user(body.patient_id, body.user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patient_id={body.patient_id} does not belong to user_id={body.user_id}",
        )

    try:
        result = query_rag_assistant(
            patient_id=body.patient_id,
            question=body.question,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"RAG query failed: {exc}") from exc

    return {"answer": result["answer"], "cited_sources": result["cited_sources"]}


# ─── UV: GET /uv-risk ─────────────────────────────────────────────────────────

@router.get("/uv-risk", response_model=UVRiskResponse, summary="Get UV risk for a location")
async def uv_risk(lat: float, lon: float) -> Dict[str, Any]:
    """
    Fetches the current UV index for the given coordinates using the free
    OpenWeatherMap data/2.5/uvi endpoint and returns a risk classification
    with a vitiligo-specific warning if the level is high or above.
    """
    try:
        result = get_uv_by_coords(lat=lat, lon=lon)
    except EnvironmentError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"UV fetch failed: {exc}") from exc

    return result


# ─── DB: GET /patches/{patient_id} ────────────────────────────────────────────

@router.get("/patches/{patient_id}", summary="List all patches for a patient")
async def get_patches(patient_id: int, user_id: int) -> List[Dict[str, Any]]:
    """Return all patch records for the given patient_id if owned by user_id."""
    if not is_patient_owned_by_user(patient_id, user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patient_id={patient_id} does not belong to user_id={user_id}",
        )

    patches = list_patches_for_patient(patient_id)
    return patches


# ─── DB: POST /patches ────────────────────────────────────────────────────────

@router.post("/patches", response_model=CreatePatchResponse, status_code=201, summary="Create a new patch for a patient")
async def add_patch(body: CreatePatchRequest) -> Dict[str, Any]:
    """
    Create a new vitiligo patch record linked to the given patient_id.
    Validates that patient_id belongs to the requesting user_id (403 if not).
    """
    if not is_patient_owned_by_user(body.patient_id, body.user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patient_id={body.patient_id} does not belong to user_id={body.user_id}",
        )

    body_location = body.body_location.strip()
    if not body_location:
        raise HTTPException(status_code=400, detail="body_location is required")

    patch_id = create_patch(
        patient_id=body.patient_id,
        body_location=body_location,
        notes=body.notes.strip() or None,
    )
    patch = get_patch(patch_id)
    if not patch:
        raise HTTPException(status_code=500, detail="Patch creation failed")

    return patch


# ─── DB: GET /treatments/{patch_id} ──────────────────────────────────────────

@router.get("/treatments/{patch_id}", summary="List all treatments for a patch")
async def get_treatments(patch_id: int, user_id: int) -> List[Dict[str, Any]]:
    """Return all treatment records for the given patch_id if owned by user_id."""
    if not is_patch_owned_by_user(patch_id, user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patch_id={patch_id} does not belong to user_id={user_id}",
        )

    treatments = list_treatments_for_patch(patch_id)
    if not treatments:
        raise HTTPException(status_code=404, detail=f"No treatments found for patch_id={patch_id}")
    return treatments


# ─── DB: GET /triggers/{patch_id} ────────────────────────────────────────────

@router.get("/triggers/{patch_id}", summary="List all triggers for a patch")
async def get_triggers(patch_id: int, user_id: int) -> List[Dict[str, Any]]:
    """Return all trigger records for the given patch_id if owned by user_id."""
    if not is_patch_owned_by_user(patch_id, user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patch_id={patch_id} does not belong to user_id={user_id}",
        )

    triggers = list_triggers_for_patch(patch_id)
    if not triggers:
        raise HTTPException(status_code=404, detail=f"No triggers found for patch_id={patch_id}")
    return triggers


# ─── DB: GET /measurements/{patch_id} ─────────────────────────────────────────

@router.get("/measurements/{patch_id}", summary="List all measurements for a patch")
async def get_measurements(patch_id: int, user_id: int) -> List[Dict[str, Any]]:
    """Return all measurement records for the given patch_id if owned by user_id."""
    if not is_patch_owned_by_user(patch_id, user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patch_id={patch_id} does not belong to user_id={user_id}",
        )

    measurements = list_measurements_for_patch(patch_id)
    return measurements


# ─── JOURNAL: POST /journal & GET /journal/{patient_id} ────────────────────────

# Curated warm, non-clinical original encouragement quotes grouped by mood score tier
MOOD_QUOTES = {
    # Low mood (1-2): Gentle, encouraging, comforting
    "low": [
        "Be gentle with yourself today. Every step forward, no matter how small, counts.",
        "Your worth is not defined by a single day or a single moment. Take it one breath at a time.",
        "Rest when you need to, and trust that tomorrow brings a fresh perspective.",
        "Healing isn't linear. Giving yourself grace is the kindest thing you can do today.",
        "You are doing the best you can, and that is more than enough.",
        "Softness toward yourself is a quiet form of strength.",
    ],
    # Mid mood (3): Affirming, steady, grounded
    "mid": [
        "Good things take time. Steady progress is still progress.",
        "Focus on the present moment—you are growing stronger every day.",
        "Consistency and patience are quiet companions on your journey.",
        "Every reflection is an opportunity to honour where you are right now.",
        "Balance comes from accepting today just as it is.",
        "Keep moving forward with calm confidence in your path.",
    ],
    # High mood (4-5): Celebratory, uplifting, empowering
    "high": [
        "Your positive energy illuminates your path—keep shining brightly!",
        "Celebrate how far you have come and the strength you bring to each new day.",
        "Joy is contagious. Take a moment to soak in this wonderful feeling!",
        "Embrace your unique story with pride and quiet confidence.",
        "Your resilience and warmth are true reflections of your inner strength.",
        "Today is a beautiful milestone on your personal wellness journey.",
    ],
}


def get_quote_for_mood(mood_score: int) -> str:
    """Return a warm, curated quote matched to the user's mood score tier."""
    import random
    if mood_score <= 2:
        tier = "low"
    elif mood_score == 3:
        tier = "mid"
    else:
        tier = "high"
    return random.choice(MOOD_QUOTES[tier])


@router.post("/journal", response_model=JournalEntryResponse, status_code=201, summary="Log a journal entry with mood score")
async def add_journal_entry(body: JournalEntryRequest) -> Dict[str, Any]:
    """
    Log a personal journal entry and 1-5 mood score for a patient profile.
    Returns the created entry along with a warm, encouraging motivational quote.
    Rejects with HTTP 403 if patient_id doesn't belong to requesting user_id.
    """
    if not is_patient_owned_by_user(body.patient_id, body.user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patient_id={body.patient_id} does not belong to user_id={body.user_id}",
        )

    entry_text = body.entry_text.strip()
    if not entry_text:
        raise HTTPException(status_code=400, detail="entry_text is required")

    if not (1 <= body.mood_score <= 5):
        raise HTTPException(status_code=400, detail="mood_score must be an integer between 1 and 5")

    entry_id = create_journal_entry(
        patient_id=body.patient_id,
        entry_text=entry_text,
        mood_score=body.mood_score,
    )

    entries = list_journal_entries_for_patient(body.patient_id)
    created_entry = next((e for e in entries if e["id"] == entry_id), None)
    if not created_entry:
        raise HTTPException(status_code=500, detail="Journal entry creation failed")

    result = dict(created_entry)
    result["motivational_quote"] = get_quote_for_mood(body.mood_score)
    return result


@router.get("/journal/{patient_id}", response_model=JournalListResponse, summary="Get journal entries")
async def get_journal_entries(patient_id: int, user_id: int) -> Dict[str, Any]:
    """
    Returns journal entries for a patient (newest first).
    Returns 200 with an empty list when the patient has no entries yet.
    Returns 403 only if the patient record exists but belongs to a different user.
    """
    patient = get_patient(patient_id)

    if patient is None:
        # Fresh user whose patient profile doesn't exist yet — return empty entries
        # gracefully rather than erroring, so the frontend shows the empty state.
        return {"entries": []}

    if patient["user_id"] != user_id:
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patient_id={patient_id} does not belong to user_id={user_id}",
        )

    entries = list_journal_entries_for_patient(patient_id)

    return {
        "entries": entries,
    }


# ─── PROGRESS SUMMARY: GET /progress-summary/{patch_id} ──────────────────────

@router.get("/progress-summary/{patch_id}", response_model=ProgressSummaryResponse, summary="Get CV progression trend summary for a patch")
async def get_progress_summary(patch_id: int, user_id: int) -> Dict[str, Any]:
    """
    Analyzes measurements for a patch to determine progression status
    ('stable', 'improving', or 'worsening') and generates a plain-language summary.
    Rejects with HTTP 403 if patch does not belong to user_id.
    """
    if not is_patch_owned_by_user(patch_id, user_id):
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: patch_id={patch_id} does not belong to user_id={user_id}",
        )

    # list_measurements_for_patch returns ordered by measured_at DESC
    measurements = list_measurements_for_patch(patch_id)
    count = len(measurements)

    if count == 0:
        return {
            "patch_id": patch_id,
            "status": "stable",
            "summary": "No area measurements recorded yet for this patch.",
            "measurement_count": 0,
            "latest_area": None,
        }

    latest_area = measurements[0]["area_sq_cm"]

    if count == 1:
        return {
            "patch_id": patch_id,
            "status": "stable",
            "summary": "Baseline recorded — trend will show once a follow-up photo is added.",
            "measurement_count": 1,
            "latest_area": latest_area,
        }

    # Order chronological (oldest to newest by measured_at ASC, id ASC)
    chronological = sorted(
        measurements,
        key=lambda m: (m.get("measured_at") or "", m.get("id") or 0)
    )
    oldest_area = float(chronological[0]["area_sq_cm"])
    newest_area = float(chronological[-1]["area_sq_cm"])

    # Log raw baseline and latest area for verification & debugging
    print(f"[DEBUG progress_summary patch_id={patch_id}] oldest_area={oldest_area}, newest_area={newest_area}, count={count}")

    # Calculate percentage change from initial baseline
    if oldest_area <= 0.0:
        diff_percent = 0.0
    else:
        diff_percent = ((newest_area - oldest_area) / oldest_area) * 100.0

    # Sanity-check / cap implausibly large swings (e.g. > 500% or small baseline noise)
    if abs(diff_percent) > 500.0:
        if diff_percent > 0:
            status = "worsening"
            summary = f"This patch has changed noticeably (significant area increase observed) — worth mentioning at your next dermatologist visit."
        else:
            status = "improving"
            summary = f"This patch shows significant repigmentation / area reduction across {count} logged measurements."
    elif diff_percent < -5.0:
        status = "improving"
        summary = f"This patch shows repigmentation / area reduction of {abs(diff_percent):.1f}% across {count} logged measurements."
    elif diff_percent > 5.0:
        status = "worsening"  # keep status key for API contract compatibility if needed, but summary text is supportive
        summary = f"This patch has changed noticeably (expanded by {diff_percent:.1f}%) — worth mentioning at your next dermatologist visit."
    else:
        status = "stable"
        summary = f"This patch has been stable (area change within ±5%) across {count} logged measurements."

    return {
        "patch_id": patch_id,
        "status": status,
        "summary": summary,
        "measurement_count": count,
        "latest_area": latest_area,
    }

