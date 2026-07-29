"""
Re-run segmentation on the real hand photo using the final improved tracker.
Produces a fresh debug overlay and prints a per-blob breakdown.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2
from cv.tracker import segment_patch, generate_debug_overlay

TARGET    = PROJECT_ROOT / "uploads" / "patches" / "patch_4_1785262386979.jpg"
DEBUG_OUT = TARGET.with_name("patch_4_1785262386979_debug_final.jpg")

area, filtered_mask, accepted, rejected = segment_patch(str(TARGET))
generate_debug_overlay(str(TARGET), accepted, rejected, str(DEBUG_OUT))

img = cv2.imread(str(TARGET))
total_px = img.shape[0] * img.shape[1]

print("=" * 65)
print("  Final Improved Segmentation — Hand Photo")
print("=" * 65)
print(f"Image dimensions   : {img.shape[1]} × {img.shape[0]} px  ({total_px:,} total px)")
print(f"Blobs accepted     : {len(accepted)} (counted toward area)")
print(f"Contours rejected  : {len(rejected)} (noise / creases)")
print(f"Total patch area   : {area:,} px²  ({100*area/total_px:.2f}% of image)")
print()
print("  Accepted blobs (vitiligo patches):")
for i, cnt in enumerate(sorted(accepted, key=cv2.contourArea, reverse=True), 1):
    a = cv2.contourArea(cnt)
    x, y, w, h = cv2.boundingRect(cnt)
    ar = max(w, h) / max(min(w, h), 1)
    m = cv2.moments(cnt)
    cx = int(m['m10']/m['m00']) if m['m00'] else x+w//2
    cy = int(m['m01']/m['m00']) if m['m00'] else y+h//2
    print(f"    [{i}] {int(a):4d} px²  bbox {w}×{h}  aspect {ar:.1f}:1  centre ({cx},{cy})")

print()
print("  Rejected contours:")
for i, cnt in enumerate(sorted(rejected, key=cv2.contourArea, reverse=True), 1):
    a = cv2.contourArea(cnt)
    x, y, w, h = cv2.boundingRect(cnt)
    ar = max(w, h) / max(min(w, h), 1)
    reason = f"noise (<{int(0.0003*total_px)} px)" if a < 0.0003*total_px else f"crease (aspect {ar:.1f}:1)"
    print(f"    [{i}] {int(a):4d} px²  bbox {w}×{h}  → {reason}")

print()
print(f"Debug overlay saved: {DEBUG_OUT.name}")
