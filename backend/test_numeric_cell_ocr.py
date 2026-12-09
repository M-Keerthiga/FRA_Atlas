
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

CELL_DIR = Path("debug_ocr/extracted_cells")
OUTPUT_DIR = Path("debug_ocr/numeric_tests")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FILES = [
    "row_01_total_titles_distributed.png",
    "row_01_individual_land_acres.png",
    "row_01_community_land_acres.png",
    "row_01_total_land_acres.png",
]

CONFIGS = [
    ("original_psm7", "--oem 3 --psm 7"),
    ("original_psm8", "--oem 3 --psm 8"),
    ("original_psm13", "--oem 3 --psm 13"),
    (
        "digits_psm7",
        "--oem 3 --psm 7 "
        "-c tessedit_char_whitelist=0123456789,.",
    ),
]

for filename in FILES:
    path = CELL_DIR / filename

    if not path.exists():
        print(f"\nMissing file: {path}")
        continue

    original = Image.open(path).convert("L")

    # Save the untouched crop for visual inspection.
    original.save(OUTPUT_DIR / filename)

    variants = {
        "original": original,
        "autocontrast": ImageOps.autocontrast(original),
        "sharpened": original.filter(ImageFilter.SHARPEN),
        "contrast": ImageEnhance.Contrast(original).enhance(1.8),
    }

    print(f"\n--- {filename} ---")
    print("Dimensions:", original.size)

    for variant_name, image in variants.items():
        # Enlarge only after preserving the original-size variant.
        enlarged = image.resize(
            (image.width * 2, image.height * 2),
            Image.Resampling.LANCZOS,
        )

        for config_name, config in CONFIGS:
            text = pytesseract.image_to_string(
                enlarged,
                lang="eng",
                config=config,
                timeout=60,
            ).strip()

            print(
                f"{variant_name:12} | "
                f"{config_name:14} | {text!r}"
            )

print(f"\nOriginal cell crops saved in: {OUTPUT_DIR.resolve()}")
