import fitz  # PyMuPDF
import json
import os

PDF_PATH = "data/raw/Student_Handbook_2026.pdf"
JSON_OUT = "data/processed/handbook_pages.json"
TXT_OUT = "data/processed/handbook_pages.txt"

os.makedirs("data/processed", exist_ok=True)

doc = fitz.open(PDF_PATH)
pages = []

for i, page in enumerate(doc, start=1):  # i = PDF viewer page number
    text = page.get_text()
    pages.append({"page": i, "text": text})
    print(f"Page {i}: {len(text)} characters")

with open(JSON_OUT, "w", encoding="utf-8") as f:
    json.dump(pages, f, ensure_ascii=False, indent=2)

with open(TXT_OUT, "w", encoding="utf-8") as f:
    for p in pages:
        f.write(f"\n===== PAGE {p['page']} =====\n{p['text']}")

print(f"\nDone. {len(pages)} pages saved.")