import os
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=30000),  # 30 seconds
)

# Tried in order. Replace or add names that AI Studio currently lists.
MODELS = ["gemini-3.8-flash", "gemini-3.5-flash"]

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


def call_llm(prompt, rounds=2):
    last_error = ""
    for round_no in range(rounds):
        for model in MODELS:
            try:
                print(f"Calling {model}...", flush=True)
                reply = client.models.generate_content(model=model, contents=prompt)
                return reply.text
            except Exception as e:
                last_error = str(e)
                print(f"  {model} failed: {last_error[:120]}", flush=True)
        if round_no < rounds - 1:
            print("  All models busy, waiting 10s...", flush=True)
            time.sleep(10)
    return f"Sorry, the AI service is unavailable right now. ({last_error[:80]})"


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