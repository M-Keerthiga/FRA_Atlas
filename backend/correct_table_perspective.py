
import cv2
import numpy as np
from pathlib import Path

INPUT_PATH = Path("debug_ocr/page_3_table_crop.png")
OUTPUT_PATH = Path("debug_ocr/page_3_table_straight.png")

image = cv2.imread(str(INPUT_PATH))

if image is None:
    raise FileNotFoundError(f"Image not found: {INPUT_PATH.resolve()}")

# The table's four outer corners, estimated from the supplied image.
# Coordinates refer to the 4068 x 2646 crop.
source_points = np.float32([
    [50, 10],       # top-left
    [4010, 35],     # top-right
    [4035, 2315],   # bottom-right
    [35, 2285],     # bottom-left
])

# Preserve the approximate original table dimensions.
target_width = 4000
target_height = 2300

target_points = np.float32([
    [0, 0],
    [target_width - 1, 0],
    [target_width - 1, target_height - 1],
    [0, target_height - 1],
])

matrix = cv2.getPerspectiveTransform(source_points, target_points)

straightened = cv2.warpPerspective(
    image,
    matrix,
    (target_width, target_height),
    flags=cv2.INTER_CUBIC,
    borderMode=cv2.BORDER_REPLICATE,
)

if not cv2.imwrite(str(OUTPUT_PATH), straightened):
    raise RuntimeError("Failed to save the corrected image.")

print("Corrected image saved:", OUTPUT_PATH.resolve())
print("Image dimensions:", straightened.shape[1], "x", straightened.shape[0])
