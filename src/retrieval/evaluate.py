import csv
import re
import chromadb

QUESTIONS_FILE = "evals/questions.csv"
RESULTS_FILE = "evals/retrieval_results.csv"
K = 5

db = chromadb.PersistentClient(path="chroma_db")
collection = db.get_collection("handbook")


def parse_pages(text):
    return {int(n) for n in re.findall(r"\d+", text or "")}


rows = []
with open(QUESTIONS_FILE, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
        if r.get("Question"):
            rows.append(r)

results = []
for n, r in enumerate(rows, start=1):
    expected = parse_pages(r.get("Page") or r.get("page"))
    res = collection.query(query_texts=[r["Question"]], n_results=K)
    metas = res["metadatas"][0]

    rank = None
    for i, m in enumerate(metas, start=1):
        if any(m["page_start"] <= p <= m["page_end"] for p in expected):
            rank = i
            break

    results.append({
        "ID": r.get("ID") or n,
        "Question": r["Question"],
        "Expected pages": ",".join(map(str, sorted(expected))),
        "Answerable": bool(expected),
        "Rank of correct chunk": rank or "",
        "Retrieved pages": " | ".join(f"{m['page_start']}-{m['page_end']}" for m in metas),
    })

# Per-question report
for x in results:
    if not x["Answerable"]:
        status = "skip (no expected page)"
    elif x["Rank of correct chunk"]:
        status = f"HIT at rank {x['Rank of correct chunk']}"
    else:
        status = "MISS"
    print(f"[{x['ID']}] {status:<26} {x['Question'][:60]}")

# Summary
scored = [x for x in results if x["Answerable"]]
total = len(scored)
if total:
    def recall(k):
        return sum(1 for x in scored if x["Rank of correct chunk"] and x["Rank of correct chunk"] <= k) / total

    mrr = sum(1 / x["Rank of correct chunk"] for x in scored if x["Rank of correct chunk"]) / total
    print(f"\nQuestions scored: {total}")
    print(f"Recall@1: {recall(1):.2f}")
    print(f"Recall@3: {recall(3):.2f}")
    print(f"Recall@5: {recall(5):.2f}")
    print(f"MRR:      {mrr:.2f}")

with open(RESULTS_FILE, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    w.writeheader()
    w.writerows(results)
print(f"\nDetails saved to {RESULTS_FILE}")