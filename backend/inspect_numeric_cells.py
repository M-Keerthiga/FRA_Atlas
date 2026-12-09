
from pathlib import Path
from PIL import Image

folder = Path("debug_ocr/extracted_cells")

files = [
    "row_01_total_titles_distributed.png",
    "row_01_individual_land_acres.png",
    "row_01_community_land_acres.png",
    "row_01_total_land_acres.png",
]

for name in files:
    path = folder / name

    print(f"\n{name}")

    if not path.exists():
        print("  FILE NOT FOUND")
        continue

    with Image.open(path) as image:
        print("  Dimensions:", image.size)
        print("  Mode:", image.mode)
