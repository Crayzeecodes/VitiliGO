import sys
from pathlib import Path
from typing import List, Optional, Tuple
import cv2
import numpy as np

# Ensure root directory is in sys.path to access db module
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from db.db import create_measurement

# ─── Segmentation constants ────────────────────────────────────────────────────

# HSV thresholds tuned for depigmented vitiligo tissue:
#   · Any hue (0-180) — patches occur on all skin tones
#   · Low saturation  — depigmented tissue has minimal colour
#   · High brightness — white/pale tissue reflects maximally
HSV_SAT_MAX = 45    # Strict saturation ceiling: nails and skin are usually S>50
HSV_VAL_MIN = 200   # Only the very brightest, palest regions qualify

# Shape-filter thresholds
# Area expressed as a fraction of total image pixels so the filter is
# resolution-independent (works for both phone photos and low-res uploads).
MIN_AREA_FRAC = 0.0003   # ~0.03% of image = ~55 px on 350×525, ~3 600 px on 4K
MAX_ASPECT_RATIO = 3.0   # Rejects long thin creases (width/height or height/width)


def _get_hsv_mask(img: np.ndarray) -> np.ndarray:
    """
    Apply tightly-tuned HSV thresholding for depigmented (vitiligo) tissue:
    very low saturation + very high brightness, followed by morphological
    cleanup to close small gaps inside patches.
    """
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower = np.array([0,         0,         HSV_VAL_MIN], dtype=np.uint8)
    upper = np.array([180, HSV_SAT_MAX,             255], dtype=np.uint8)
    mask = cv2.inRange(hsv, lower, upper)

    # Remove speckle; close small interior gaps (e.g. a mole inside a patch)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    return mask


def _classify_contours(
    contours: List[np.ndarray],
    min_area_px: float,
) -> Tuple[List[np.ndarray], List[np.ndarray]]:
    """
    Split contours into accepted (vitiligo-like blobs) and rejected (noise / creases).

    Reject if ANY of:
        • area < min_area_px  — speckle / compression artefact
        • bounding-box aspect ratio > MAX_ASPECT_RATIO — long thin crease / fold
    """
    accepted, rejected = [], []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area_px:
            rejected.append(cnt)
            continue

        x, y, w, h = cv2.boundingRect(cnt)
        # Always divide larger dimension by smaller so ratio ≥ 1 regardless of orientation
        aspect = max(w, h) / max(min(w, h), 1)
        if aspect > MAX_ASPECT_RATIO:
            rejected.append(cnt)
            continue

        accepted.append(cnt)

    return accepted, rejected


def segment_patch(image_path: str) -> Tuple[int, np.ndarray, List, List]:
    """
    Segment vitiligo patches using tightly-tuned HSV thresholding followed by
    contour-shape filtering to exclude finger creases, speckle noise, and
    specular reflections.

    Returns:
        area_pixels       (int):   Sum of pixel areas from accepted contours only.
        filtered_mask (ndarray):   Binary uint8 mask (255=accepted, 0=background).
        accepted_contours  (list): Contours classified as vitiligo patches.
        rejected_contours  (list): Contours rejected as noise / creases.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Unable to read image file at {image_path}")

    h, w = img.shape[:2]
    min_area_px = max(50, MIN_AREA_FRAC * h * w)   # floor of 50 px for tiny images

    raw_mask = _get_hsv_mask(img)
    contours, _ = cv2.findContours(raw_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    accepted, rejected = _classify_contours(list(contours), min_area_px)

    # Reconstruct a clean binary mask from the accepted contours only
    filtered_mask = np.zeros_like(raw_mask)
    if accepted:
        cv2.drawContours(filtered_mask, accepted, -1, 255, thickness=cv2.FILLED)

    area_pixels = int(np.count_nonzero(filtered_mask))
    return area_pixels, filtered_mask, accepted, rejected


def generate_debug_overlay(
    image_path: str,
    accepted_contours: List[np.ndarray],
    rejected_contours: List[np.ndarray],
    output_path: str,
) -> None:
    """
    Save a debug image over the original photo showing:
      ■ GREEN  (semi-transparent fill + bold outline)  — accepted vitiligo patches
      ■ YELLOW (faint fill + thin outline)             — rejected contours (noise/creases)

    The colour split makes it immediately obvious what area is being measured
    versus what is being excluded.
    """
    img = cv2.imread(image_path)
    if img is None:
        return

    debug_img = img.copy()

    # Rejected: faint yellow tint so the user can see what was discarded
    if rejected_contours:
        ov = debug_img.copy()
        cv2.drawContours(ov, rejected_contours, -1, (0, 210, 255), cv2.FILLED)
        cv2.addWeighted(ov, 0.25, debug_img, 0.75, 0, debug_img)
        cv2.drawContours(debug_img, rejected_contours, -1, (0, 185, 255), 1)

    # Accepted: bright green — clearly signals "this is what we measured"
    if accepted_contours:
        ov = debug_img.copy()
        cv2.drawContours(ov, accepted_contours, -1, (0, 255, 80), cv2.FILLED)
        cv2.addWeighted(ov, 0.45, debug_img, 0.55, 0, debug_img)
        cv2.drawContours(debug_img, accepted_contours, -1, (0, 215, 50), 2)

    cv2.imwrite(output_path, debug_img)


def track_patch_measurement(
    patch_id: int,
    image_path: str,
    notes: Optional[str] = None,
    db_path: Optional[Path] = None,
    debug_output_path: Optional[str] = None,
) -> int:
    """
    Full measurement pipeline:
      1. HSV threshold + morphological cleanup
      2. Contour extraction
      3. Shape filtering (rejects creases and noise)
      4. Area summation over accepted contours only
      5. Optional debug overlay generation
      6. DB persistence

    TODO: pixel-to-cm² calibration via reference object in frame.
    """
    area_pixels, _mask, accepted, rejected = segment_patch(image_path)

    if debug_output_path:
        generate_debug_overlay(image_path, accepted, rejected, debug_output_path)

    relative_area = float(area_pixels)
    n_acc = len(accepted)
    n_rej = len(rejected)
    measurement_notes = (
        (notes or "")
        + f" [area={area_pixels}px | {n_acc} patch blobs kept, {n_rej} contours rejected]"
    )

    kwargs = {
        "patch_id": patch_id,
        "area_sq_cm": relative_area,
        "image_path": image_path,
        "notes": measurement_notes,
    }
    if db_path:
        kwargs["db_path"] = db_path

    return create_measurement(**kwargs)
