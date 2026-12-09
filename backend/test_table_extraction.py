
import json
from pathlib import Path

from app.services.table_extraction import extract_table_page

# PDF is located in the backend directory.
pdf_path = Path("MPR July 2025.pdf")

if not pdf_path.is_file():
    raise FileNotFoundError(
        f"PDF not found: {pdf_path.resolve()}"
    )

# Pass the file path, not the PDF bytes.
result = extract_table_page(
    str(pdf_path.resolve()),
    page_number=3,
)

output_path = Path("page3_table_review.json")

output_path.write_text(
    json.dumps(result, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print(f"Output saved to: {output_path.resolve()}")
print(f"Rows detected: {len(result.get('rows', []))}")
print(f"Table crop: {result.get('table_image', 'Not generated')}")

if result.get("rows"):
    print("\nFirst detected row:")
    print(json.dumps(result["rows"][0], indent=2))
else:
    print("\nNo usable rows detected.")
    print(json.dumps(result, indent=2, ensure_ascii=False))
