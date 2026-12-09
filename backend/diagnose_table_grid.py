
import cv2
import numpy as np
from pathlib import Path

image_path = Path("debug_ocr/page_3_table_crop.png")
output_dir = Path("debug_ocr")
output_dir.mkdir(exist_ok=True)

gray = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)

if gray is None:
    raise FileNotFoundError(f"Cannot read {image_path.resolve()}")

height, width = gray.shape
print(f"Image size: {width} x {height}")

# Binarize the image: dark pixels become white.
binary = cv2.adaptiveThreshold(
    gray,
    255,
    cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
    cv2.THRESH_BINARY_INV,
    41,
    8,
)

# Detect long horizontal structures.
kernel = cv2.getStructuringElement(
    cv2.MORPH_RECT,
    (max(30, width // 60), 3),
)

lines = cv2.morphologyEx(
    binary,
    cv2.MORPH_OPEN,
    kernel,
    iterations=1,
)

# Connect gaps between line fragments.
lines = cv2.morphologyEx(
    lines,
    cv2.MORPH_CLOSE,
    cv2.getStructuringElement(cv2.MORPH_RECT, (31, 3)),
    iterations=2,
)

# Save a zoomable diagnostic image.
preview = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
preview[lines > 0] = (0, 0, 255)

preview_path = output_dir / "horizontal_lines_preview.png"
cv2.imwrite(str(preview_path), preview)

# Report horizontal bands containing detected line pixels.
row_counts = np.count_nonzero(lines, axis=1)
threshold = int(width * 0.20)
candidate_rows = np.where(row_counts >= threshold)[0]

bands = []

for y in candidate_rows:
    if not bands or y > bands[-1][-1] + 2:
        bands.append([int(y)])
    else:
        bands[-1].append(int(y))

positions = [
    round(sum(band) / len(band))
    for band in bands
]

print(f"Candidate horizontal bands: {len(positions)}")
print("Y positions:", positions)
print(f"Preview saved: {preview_path.resolve()}")
