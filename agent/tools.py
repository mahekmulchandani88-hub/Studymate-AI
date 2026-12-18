from dotenv import load_dotenv
load_dotenv()
import os, re, json, time
from openai import OpenAI
from PyPDF2 import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from youtube_transcript_api import YouTubeTranscriptApi

MODEL = "openrouter/auto"
_client = None

def _get_client():
    global _client
    if _client is None:
        _client = OpenAI(base_url="https://openrouter.ai/api/v1",
                         api_key=os.environ["OPENROUTER_API_KEY"])
    return _client

def llm(prompt: str, retries: int = 3) -> str:
    for attempt in range(retries):
        try:
            r = _get_client().chat.completions.create(
                model=MODEL, messages=[{"role": "user", "content": prompt}])
            return r.choices[0].message.content
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)

def llm_json(prompt: str):
    for attempt in range(2):
        raw = llm(prompt + "\n\nReturn ONLY valid JSON, no markdown, no explanation.")
        raw = re.sub(r"```(?:json)?", "", raw).strip()
        starts = [i for i in (raw.find("{"), raw.find("[")) if i != -1]
        if not starts:
            continue
        try:
            return json.JSONDecoder().raw_decode(raw[min(starts):])[0]
        except json.JSONDecodeError:
            continue
    raise ValueError("LLM did not return valid JSON")

# ---------- PDF + retrieval ----------
def load_pdf_text(file) -> str:
    reader = PdfReader(file)
    return "\n".join((p.extract_text() or "") for p in reader.pages)

def chunk_text(text: str, size: int = 800, overlap: int = 100) -> list:
    chunks, i = [], 0
    while i < len(text):
        chunks.append(text[i:i + size])
        i += size - overlap
    return [c for c in chunks if c.strip()]

def build_index(chunks: list) -> dict:
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(chunks)
    return {"chunks": chunks, "vec": vec, "matrix": matrix}

def retrieve_from_pdf(index: dict, query: str, k: int = 3) -> str:
    q = index["vec"].transform([query])
    sims = cosine_similarity(q, index["matrix"])[0]
    top = sims.argsort()[::-1][:k]
    return "\n---\n".join(index["chunks"][i] for i in top)

# ---------- Generation tools ----------
def generate_quiz(topic: str, context: str, n: int = 2, avoid=None) -> list:
    avoid_text = ""
    if avoid:
        avoid_text = ("\nDo NOT repeat or rephrase any of these questions already asked:\n- "
                      + "\n- ".join(avoid[:12]))
    qs = llm_json(f"""Create {n} multiple choice questions specifically about "{topic}" using ONLY this context.
Each question must test a different specific fact.{avoid_text}
Return a JSON array of objects shaped like:
{{"question": "...", "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}}, "correct": "A"}}

Context:
{context}""")
    for q in qs:
        q["topic"] = topic
    return qs
def web_search(query: str, n: int = 2) -> list:
    try:
        from ddgs import DDGS
        results = DDGS().text(query, max_results=n)
        return [{"title": r["title"], "url": r["href"]} for r in results]
    except Exception:
        return []

def summarize_video(url: str) -> str:
    if "v=" in url:
        vid = url.split("v=")[1].split("&")[0]
    elif "youtu.be/" in url:
        vid = url.split("youtu.be/")[1].split("?")[0]
    else:
        raise ValueError("Invalid YouTube URL")
    transcript = YouTubeTranscriptApi().fetch(vid)
    text = " ".join(item.text for item in transcript)
    return llm(f"Summarize for a student in 5 bullets:\n\n{text[:4000]}")