
import cv2
import numpy as np
from pathlib import Path

IMAGE_PATH = Path("debug_ocr/page_3_table_straight.png")
OUTPUT_DIR = Path("debug_ocr")


def main():
    # Verify input and output paths.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Image not found: {IMAGE_PATH.resolve()}"
        )

    image = cv2.imread(str(IMAGE_PATH), cv2.IMREAD_GRAYSCALE)

    if image is None:
        raise RuntimeError("OpenCV could not read the image.")

    height, width = image.shape
    print(f"Image dimensions: {width} x {height}")

    # Convert dark text and borders into white pixels.
    binary = cv2.adaptiveThreshold(
        image,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        35,
        10,
    )

    # -------------------------------
    # 1. Detect horizontal table lines
    # -------------------------------
    horizontal_kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (max(50, width // 40), 1),
    )

    horizontal = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        horizontal_kernel,
        iterations=1,
    )

    # Close small gaps in horizontal borders.
    horizontal_close_kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (25, 1),
    )

    horizontal = cv2.morphologyEx(
        horizontal,
        cv2.MORPH_CLOSE,
        horizontal_close_kernel,
        iterations=1,
    )

    # -----------------------------
    # 2. Detect vertical table lines
    # -----------------------------
    # Use the original binarized image rather than the horizontal mask.
    vertical_kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (1, max(50, height // 40)),
    )

    vertical = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        vertical_kernel,
        iterations=1,
    )

    # Join short interruptions in vertical borders.
    vertical_close_kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (1, 25),
    )

    vertical = cv2.morphologyEx(
        vertical,
        cv2.MORPH_CLOSE,
        vertical_close_kernel,
        iterations=1,
    )

    # -------------------------------
    # 3. Combine detected table lines
    # -------------------------------
    grid = cv2.bitwise_or(horizontal, vertical)

    # Save diagnostic images.
    outputs = {
        "grid_binary.png": binary,
        "grid_horizontal.png": horizontal,
        "grid_vertical.png": vertical,
        "grid_detected.png": grid,
    }

    for filename, result in outputs.items():
        output_path = OUTPUT_DIR / filename

        if not cv2.imwrite(str(output_path), result):
            raise RuntimeError(f"Could not save {output_path}")

    # Overlay detected borders in red on the original image.
    preview = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    preview[grid > 0] = (0, 0, 255)

    preview_path = OUTPUT_DIR / "grid_overlay.png"

    if not cv2.imwrite(str(preview_path), preview):
        raise RuntimeError(f"Could not save {preview_path}")

    print("\nDiagnostic images saved:")
    for filename in outputs:
        print((OUTPUT_DIR / filename).resolve())

    print(preview_path.resolve())
    print("\nDiagnostic only: no OCR or database records changed.")


if __name__ == "__main__":
    main()
