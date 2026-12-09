
import pytesseract
from PIL import Image
from pathlib import Path

image_path = Path("debug_ocr/page_3_table_crop.png")
image = Image.open(image_path)

modes = [6, 11, 12]

for mode in modes:
    print(f"\n{'=' * 20} PSM {mode} {'=' * 20}")

    data = pytesseract.image_to_data(
        image,
        lang="eng",
        config=f"--oem 3 --psm {mode}",
        output_type=pytesseract.Output.DICT,
        timeout=180,
    )

    words = [
        data["text"][i].strip()
        for i in range(len(data["text"]))
        if data["text"][i].strip()
    ]

    print("Words detected:", len(words))
    print("First 100 words:")
    print(" ".join(words[:100]))

    output_path = Path(f"debug_ocr/psm_{mode}_text.txt")
    output_path.write_text(" ".join(words), encoding="utf-8")
    print("Saved:", output_path.resolve())
