
import cv2
import numpy as np
from pathlib import Path

FOLDER = Path("debug_ocr")
IMAGE_PATH = FOLDER / "page_3_table_straight.png"
HORIZONTAL_PATH = FOLDER / "grid_horizontal.png"
VERTICAL_PATH = FOLDER / "grid_vertical.png"

image = cv2.imread(str(IMAGE_PATH))
horizontal = cv2.imread(str(HORIZONTAL_PATH), cv2.IMREAD_GRAYSCALE)
vertical = cv2.imread(str(VERTICAL_PATH), cv2.IMREAD_GRAYSCALE)

if image is None or horizontal is None or vertical is None:
    raise FileNotFoundError(
        "Required images are missing. Run detect_table_grid.py first."
    )

height, width = horizontal.shape


def find_groups(counts, threshold, max_gap=8):
    active = np.flatnonzero(counts >= threshold)
    if len(active) == 0:
        return []

    groups = []
    start = previous = int(active[0])

    for position in active[1:]:
        position = int(position)
        if position - previous > max_gap + 1:
            groups.append((start, previous))
            start = position
        previous = position

    groups.append((start, previous))

    # Return the centre of each continuous line group.
    return [(start + end) // 2 for start, end in groups]


# Find long horizontal lines.
row_counts = np.count_nonzero(horizontal > 0, axis=1)
y_positions = find_groups(
    row_counts,
    threshold=int(width * 0.15),
    max_gap=8,
)

# Find vertical lines using a more tolerant threshold.
col_counts = np.count_nonzero(vertical > 0, axis=0)
x_positions = find_groups(
    col_counts,
    threshold=200,
    max_gap=20,
)

print(f"Image dimensions: {width} x {height}")
print(f"Horizontal boundaries ({len(y_positions)}): {y_positions}")
print(f"Vertical boundaries ({len(x_positions)}): {x_positions}")

# Create a clear preview with line coordinates.
preview = image.copy()

for index, y in enumerate(y_positions):
    cv2.line(preview, (0, y), (width - 1, y), (0, 0, 255), 2)
    cv2.putText(
        preview, f"Y{index}:{y}", (10, max(20, y - 4)),
        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1,
        cv2.LINE_AA,
    )

for index, x in enumerate(x_positions):
    cv2.line(preview, (x, 0), (x, height - 1), (255, 0, 0), 2)
    cv2.putText(
        preview, f"X{index}:{x}", (min(x + 3, width - 100), 20),
        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 0, 0), 1,
        cv2.LINE_AA,
    )

output_path = FOLDER / "numbered_detected_boundaries.png"
cv2.imwrite(str(output_path), preview)

# Save coordinates separately for inspection only.
coordinates_path = FOLDER / "detected_boundary_coordinates.txt"
coordinates_path.write_text(
    "Horizontal Y coordinates:\n"
    + str(y_positions)
    + "\n\nVertical X coordinates:\n"
    + str(x_positions)
    + "\n",
    encoding="utf-8",
)

print("Preview saved:", output_path.resolve())
print("Coordinates saved:", coordinates_path.resolve())
print("Diagnostic only: no OCR or database records changed.")
