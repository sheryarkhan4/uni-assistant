import json
import chromadb

CHUNKS_FILE = "data/processed/chunks.json"

with open(CHUNKS_FILE, encoding="utf-8") as f:
    chunks = json.load(f)

client = chromadb.PersistentClient(path="chroma_db")

# start fresh each run so you never get duplicates
try:
    client.delete_collection("handbook")
except Exception:
    pass

collection = client.create_collection(
    name="handbook",
    metadata={"hnsw:space": "cosine"},
)

collection.add(
    ids=[c["id"] for c in chunks],
    # the section name is embedded together with the text
    documents=[f"{c['section']}\n{c['text']}" for c in chunks],
    metadatas=[
        {
            "source": c["source"],
            "section": c["section"],
            "page_start": c["page_start"],
            "page_end": c["page_end"],
        }
        for c in chunks
    ],
)

print(f"Indexed {collection.count()} chunks.")