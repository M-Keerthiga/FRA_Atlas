
import pytesseract
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from pathlib import Path

image_path = Path("debug_ocr/page_3_table_crop.png")
image = Image.open(image_path).convert("L")

# Test representative regions from the table.
# Coordinates are provisional and will be adjusted after inspection.
regions = {
    "top_left": (0, 250, 900, 550),
    "middle": (900, 700, 2300, 1200),
    "bottom": (0, 1800, 4068, 2300),
}

output_dir = Path("debug_ocr/cell_tests")
output_dir.mkdir(parents=True, exist_ok=True)

for name, box in regions.items():
    crop = image.crop(box)

    # Enlarge the region for OCR.
    crop = crop.resize(
        (crop.width * 2, crop.height * 2),
        Image.Resampling.LANCZOS,
    )
    crop = ImageOps.autocontrast(crop)
    crop = ImageEnhance.Sharpness(crop).enhance(2)

    crop_path = output_dir / f"{name}.png"
    crop.save(crop_path)

    print(f"\n--- {name} ---")
    print("Crop saved:", crop_path.resolve())

    for psm in (6, 11, 12):
        text = pytesseract.image_to_string(
            crop,
            lang="eng",
            config=f"--oem 3 --psm {psm}",
            timeout=120,
        )
        print(f"\nPSM {psm}:\n{text.strip()}")
