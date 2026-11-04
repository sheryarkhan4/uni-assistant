import json
import re

IN_FILE = "data/processed/handbook_pages.json"
OUT_FILE = "data/processed/chunks.json"

SOURCE = "Student Handbook 2026"
START_PAGE = 9        # PDF page where "Code of Conduct" begins
MAX_CHARS = 1000      # target chunk size
OVERLAP_LINES = 2     # lines repeated between chunks

NOISE_LINES = {
    "student handbook 2026",
    "national university of computer and emerging sciences",
}
HEADING = re.compile(r"^(CODE OF CONDUCT|[IVX]+\s*[-–.]\s*\S.*)$")
CAMPUS = re.compile(r"^[\w\- ]+ Campus$")


def clean_line(line):
    line = re.sub(r"Error! Bookmark not defined\.?", "", line)
    return line.strip()


def is_noise(line):
    return (not line) or line.lower() in NOISE_LINES or line.isdigit()


with open(IN_FILE, encoding="utf-8") as f:
    pages = json.load(f)

# 1) Collect (page, line) for every useful line, grouped by section
section = "Code of Conduct"
base = section          # last real heading, used to build campus sub-sections
sections = {}           # section name -> list of (page, line)
order = []

for p in pages:
    if p["page"] < START_PAGE:
        continue
    for raw in p["text"].split("\n"):
        line = clean_line(raw)
        if is_noise(line):
            continue
        if HEADING.match(line) and len(line) < 80:
            section = line
            base = line
            continue
        # inside the societies section, start a new sub-section per campus
        if base.startswith("IX") and CAMPUS.match(line) and len(line) < 40:
            section = f"{base} - {line}"
            continue
        if section not in sections:
            sections[section] = []
            order.append(section)
        sections[section].append((p["page"], line))

# 2) Cut each section into chunks
chunks = []
for name in order:
    lines = sections[name]
    current = []
    size = 0
    for page, line in lines:
        current.append((page, line))
        size += len(line) + 1
        if size >= MAX_CHARS:
            chunks.append((name, current))
            current = current[-OVERLAP_LINES:]
            size = sum(len(l) + 1 for _, l in current)
    if len(current) > OVERLAP_LINES or not chunks or chunks[-1][0] != name:
        chunks.append((name, current))

# 3) Save with metadata
out = []
for i, (name, items) in enumerate(chunks):
    out.append({
        "id": f"chunk_{i:03d}",
        "source": SOURCE,
        "section": name,
        "page_start": items[0][0],
        "page_end": items[-1][0],
        "text": " ".join(l for _, l in items),
    })

with open(OUT_FILE, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

print(f"Saved {len(out)} chunks to {OUT_FILE}")
for c in out[:3]:
    print(f"\n[{c['id']}] {c['section']} (pages {c['page_start']}-{c['page_end']})")
    print(c["text"][:300], "...")