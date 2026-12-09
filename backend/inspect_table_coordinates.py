
from PIL import Image, ImageDraw
from pathlib import Path

IMAGE_PATH = Path("debug_ocr/page_3_table_straight.png")
OUTPUT_PATH = Path("debug_ocr/numbered_table_grid.png")

if not IMAGE_PATH.exists():
    raise FileNotFoundError(
        f"Image not found: {IMAGE_PATH.resolve()}"
    )

image = Image.open(IMAGE_PATH).convert("RGB")
draw = ImageDraw.Draw(image)

width, height = image.size

print(f"Image dimensions: {width} x {height}")

# Draw vertical guides every 100 pixels.
for x in range(0, width, 100):
    draw.line((x, 0, x, height), fill="red", width=1)
    draw.text((x + 3, 5), str(x), fill="blue")

# Draw horizontal guides every 50 pixels.
for y in range(0, height, 50):
    draw.line((0, y, width, y), fill="red", width=1)
    draw.text((5, y + 3), str(y), fill="blue")

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
image.save(OUTPUT_PATH)

print(f"Grid preview saved: {OUTPUT_PATH.resolve()}")
