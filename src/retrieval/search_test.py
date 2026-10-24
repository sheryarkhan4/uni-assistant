import chromadb

client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_collection("handbook")

questions = [
    "Until when can I add or drop a course?",
    "Is smoking allowed on campus?",
    "What is the minimum punishment for cheating in an exam?",
    "How many books can an undergraduate borrow?",
    "Which campuses have hostels?",
]

for q in questions:
    results = collection.query(query_texts=[q], n_results=3)
    print(f"\nQ: {q}")
    for doc, meta, dist in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        print(f"  [{meta['section']}] pages {meta['page_start']}-{meta['page_end']}"
              f"  (distance {dist:.2f})")
        print(f"    {doc[:120]}...")