import os
import time
from pathlib import Path

t = time.time()
def log(msg):
    print(f"[{time.time() - t:5.1f}s] {msg}", flush=True)

log("start")
import chromadb
log("chromadb imported")

from dotenv import load_dotenv
from google import genai
from google.genai import types
log("google-genai imported")

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
key = os.getenv("GEMINI_API_KEY")
log(f"API key loaded: {key is not None}")

db = chromadb.PersistentClient(path="chroma_db")
collection = db.get_collection("handbook")
log(f"database opened, {collection.count()} chunks")

res = collection.query(query_texts=["is smoking allowed?"], n_results=3)
log("search finished")

client = genai.Client(
    api_key=key,
    http_options=types.HttpOptions(timeout=30000),   # 30 seconds
)
log("calling Gemini...")
reply = client.models.generate_content(model="gemini-3.8-flash", contents="Say hello in one word.")
log(f"Gemini replied: {reply.text}")