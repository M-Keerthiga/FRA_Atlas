
import cv2
import json
import numpy as np
from pathlib import Path

FOLDER = Path("debug_ocr")
IMAGE_PATH = FOLDER / "page_3_table_straight.png"
HORIZONTAL_PATH = FOLDER / "grid_horizontal.png"
COORDINATES_PATH = FOLDER / "detected_boundary_coordinates.txt"
OUTPUT_DIR = FOLDER / "cell_review_preview"

# First three state rows and the total row, using detected boundary indices.
ROWS_TO_REVIEW = [3, 4, 5, 24]

# Inset from detected border pixels to keep the borders out of the crop.
BORDER_MARGIN = 5


def load_image(path, grayscale=False):
    mode = cv2.IMREAD_GRAYSCALE if grayscale else cv2.IMREAD_COLOR
    image = cv2.imread(str(path), mode)

    if image is None:
        raise FileNotFoundError(f"Cannot read: {path.resolve()}")

    return image


def load_coordinates():
    if not COORDINATES_PATH.exists():
        raise FileNotFoundError(
            f"Run inspect_detected_boundaries.py first: "
            f"{COORDINATES_PATH.resolve()}"
        )

    lines = COORDINATES_PATH.read_text(encoding="utf-8").splitlines()

    try:
        y_positions = json.loads(lines[1].replace("'", '"'))
        x_positions = json.loads(lines[4].replace("'", '"'))
    except (IndexError, json.JSONDecodeError) as exc:
        raise ValueError(
            "Could not read boundary coordinates. "
            "Run inspect_detected_boundaries.py again."
        ) from exc

    return sorted(set(y_positions)), sorted(set(x_positions))


def refine_horizontal_border(binary_image, expected_y, x_start, x_end,
                             search_radius=18):
    """Find the strongest horizontal line near an expected row boundary."""
    height, width = binary_image.shape

    x_start = max(0, min(width - 1, x_start))
    x_end = max(x_start + 1, min(width, x_end))

    y_start = max(0, expected_y - search_radius)
    y_end = min(height, expected_y + search_radius + 1)

    region = binary_image[y_start:y_end, x_start:x_end]

    if region.size == 0:
        return expected_y

    row_scores = np.count_nonzero(region > 0, axis=1)

    if row_scores.size == 0 or row_scores.max() == 0:
        return expected_y

    best_y = y_start + int(np.argmax(row_scores))

    # Do not accept a weak match; retain the detected coordinate instead.
    required_pixels = max(30, int((x_end - x_start) * 0.25))

    if row_scores.max() < required_pixels:
        return expected_y

    return best_y


def main():
    image = load_image(IMAGE_PATH)
    horizontal = load_image(HORIZONTAL_PATH, grayscale=True)

    height, width = image.shape[:2]

    if horizontal.shape != (height, width):
        raise ValueError(
            "The horizontal-line image and source image have different sizes."
        )

    y_positions, x_positions = load_coordinates()

    if len(y_positions) < 2 or len(x_positions) < 2:
        raise ValueError("Not enough detected boundaries to crop cells.")

    # Convert the detected horizontal mask into a binary image.
    _, horizontal_binary = cv2.threshold(
        horizontal, 0, 255, cv2.THRESH_BINARY
    )

    # Remove old PNG crops so stale results cannot be confused with new ones.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for old_file in OUTPUT_DIR.glob("*.png"):
        old_file.unlink()

    # Refine each horizontal border using the full table width.
    refined_y = [
        refine_horizontal_border(
            horizontal_binary,
            y,
            x_positions[0],
            x_positions[-1] + 1,
        )
        for y in y_positions
    ]

    print(f"Source dimensions: {width} x {height}")
    print("Original Y boundaries:", y_positions)
    print("Refined Y boundaries:", refined_y)
    print("X boundaries:", x_positions)

    row_count = len(refined_y) - 1

    # Crop requested rows and every column between detected boundaries.
    for row_index in ROWS_TO_REVIEW:
        if row_index < 0 or row_index >= row_count:
            print(f"Skipping invalid row index: {row_index}")
            continue

        top_border = refined_y[row_index]
        bottom_border = refined_y[row_index + 1]

        if bottom_border <= top_border:
            print(f"Skipping invalid row {row_index}: bad boundaries.")
            continue

        y1 = max(0, top_border + BORDER_MARGIN)
        y2 = min(height, bottom_border - BORDER_MARGIN)

        for col_index in range(len(x_positions) - 1):
            left_border = x_positions[col_index]
            right_border = x_positions[col_index + 1]

            x1 = max(0, left_border + BORDER_MARGIN)
            x2 = min(width, right_border - BORDER_MARGIN)

            if x2 <= x1 or y2 <= y1:
                print(
                    f"Skipping row {row_index}, column {col_index}: "
                    "invalid crop dimensions."
                )
                continue

            cell = image[y1:y2, x1:x2]

            filename = (
                f"row_{row_index:02d}_col_{col_index:02d}.png"
            )
            output_path = OUTPUT_DIR / filename

            if not cv2.imwrite(str(output_path), cell):
                raise RuntimeError(f"Could not save: {output_path.resolve()}")

    print(f"\nNew cell crops saved to: {OUTPUT_DIR.resolve()}")
    print("Diagnostic only: no OCR values or database records changed.")


if __name__ == "__main__":
    main()
