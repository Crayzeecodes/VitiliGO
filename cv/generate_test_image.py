import numpy as np
import cv2
from pathlib import Path

def create_synthetic_patch_image(output_path: Path) -> Path:
    """Generate a synthetic skin image with a depigmented (vitiligo) patch blob."""
    # 400x400 RGB image with a skin tone background (HSV or BGR skin tone)
    # BGR skin-like background: e.g., (140, 180, 220)
    img = np.full((400, 400, 3), (140, 180, 220), dtype=np.uint8)

    # Draw a lighter/depigmented oval patch (vitiligo lesion)
    # BGR depigmented color: e.g., (230, 240, 245)
    cv2.ellipse(img, (200, 200), (80, 50), 30, 0, 360, (230, 240, 245), -1)

    # Add slight Gaussian blur to make edges realistic
    img = cv2.GaussianBlur(img, (7, 7), 0)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), img)
    return output_path

if __name__ == "__main__":
    test_img_path = Path(__file__).resolve().parent.parent / "test_images" / "synthetic_patch.png"
    create_synthetic_patch_image(test_img_path)
    print(f"Created synthetic image at {test_img_path}")
