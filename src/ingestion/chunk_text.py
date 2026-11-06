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
# 3b) Hand-written chunks for tables that extract badly from the PDF
MANUAL_CHUNKS = [
    {
        "section": "VII - LIBRARY SERVICES AND RULES - Loan limits table",
        "page_start": 33,
        "page_end": 33,
        "text": (
            "Library loan rules by patron group. "
            "Undergraduate students can borrow 4 items, renew up to 2 times, "
            "with a loan period of 2 weeks. "
            "Graduate students can borrow 5 items, renew up to 2 times, "
            "with a loan period of 1 month. "
            "PhD students can borrow 7 items, renew up to 2 times, "
            "with a loan period of 1 month. "
            "For all groups the fine is PKR 10 per item per day, "
            "with a maximum fine (ceiling) of PKR 5,000."
        ),
    },
    {
        "section": "XI. Policy on Retake Examination - Cases considered",
        "page_start": 46,
        "page_end": 46,
        "text": (
            "A retake examination application may be considered in these cases. "
            "Marriage of self or sibling: wedding card and marriage certificate required. "
            "Severe illness (hospitalization of self or an immediate family member): "
            "hospitalization certificate and hospital bill required. "
            "Death of an immediate family member: certificate required. "
            "High fever, diarrhea or asthma (self): medical certificate required. "
            "Severe injury that disrupts the ability to appear in the exam: "
            "supporting documents and medical reports required. "
            "ISSB examination or Iqama renewal: dates must collide with the exam date, "
            "documentary proof required. "
            "Religious festival with fixed dates such as Hajj: travel documents required."
        ),
    },
    {
        "section": "XI. Policy on Retake Examination - Cases not considered and notes",
        "page_start": 46,
        "page_end": 47,
        "text": (
            "A retake examination application will NOT be considered for: "
            "habitual applicants with more than 5 retake requests in their academic career; "
            "applications with incomplete documents; coughs and colds; "
            "religious events with flexible dates such as Umrah or Aitekaf; "
            "minor injuries; marriage of cousins; and any other case not covered in the table. "
            "Notes: all applications with supporting documents must be submitted within the "
            "specified timeframe on Flex. A student travelling during exams for a valid reason "
            "may take the same exam at a remote campus on the same day and time. "
            "Immediate family member means sibling, parent and grandparents. "
            "If in doubt, contact the office before the exam; extra time may be allowed for a "
            "student with a medical condition. These are guidelines only: the final decision "
            "rests with the Campus Committee and the Campus Director."
        ),
    },
]

for j, m in enumerate(MANUAL_CHUNKS):
    out.append({
        "id": f"manual_{j:02d}",
        "source": SOURCE,
        "section": m["section"],
        "page_start": m["page_start"],
        "page_end": m["page_end"],
        "text": m["text"],
    })
with open(OUT_FILE, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

print(f"Saved {len(out)} chunks to {OUT_FILE}")
for c in out[:3]:
    print(f"\n[{c['id']}] {c['section']} (pages {c['page_start']}-{c['page_end']})")
    print(c["text"][:300], "...")