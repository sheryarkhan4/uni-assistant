import os
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.8-flash"   # change if AI Studio lists a newer free model

db = chromadb.PersistentClient(path="chroma_db")
collection = db.get_collection("handbook")

PROMPT = """You are a university assistant for FAST-NUCES students.
Answer ONLY using the context below. If the answer is not in the context,
say exactly: "I couldn't find this in the official documents."
Keep the answer short and clear.

Context:
{context}

Question: {question}
"""


def call_llm(prompt, retries=4):
    for attempt in range(retries):
        try:
            reply = client.models.generate_content(model=MODEL, contents=prompt)
            return reply.text
        except Exception as e:
            msg = str(e)
            busy = "503" in msg or "429" in msg
            if busy and attempt < retries - 1:
                wait = 5 * (attempt + 1)
                print(f"  (server busy, retrying in {wait}s...)")
                time.sleep(wait)
            else:
                return f"Sorry, the AI service is unavailable right now. ({msg[:80]})"


def ask(question, k=5):
    res = collection.query(query_texts=[question], n_results=k)
    docs, metas = res["documents"][0], res["metadatas"][0]

    context = "\n\n".join(
        f"[{m['section']}, pages {m['page_start']}-{m['page_end']}]\n{d}"
        for d, m in zip(docs, metas)
    )
    answer = call_llm(PROMPT.format(context=context, question=question))
    sources = sorted({f"{m['source']}, {m['section']}, PDF pages {m['page_start']}-{m['page_end']}"
                      for m in metas})
    return answer, sources


if __name__ == "__main__":
    while True:
        q = input("\nAsk a question (or 'quit'): ").strip()
        if q.lower() == "quit":
            break
        answer, sources = ask(q)
        print("\nAnswer:", answer)
        if "couldn't find" not in answer.lower() and "unavailable" not in answer.lower():
            print("\nSources:")
            for s in sources:
                print(" -", s)