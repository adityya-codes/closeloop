import logging
import math
import re
from openai import OpenAI
from app.config import BROCHURE_PATH, GEMINI_API_KEY

logger = logging.getLogger(__name__)

gemini_client = OpenAI(
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    api_key=GEMINI_API_KEY,
    timeout=15.0,
)

CHUNKS = [
    c.strip()
    for c in BROCHURE_PATH.read_text(encoding="utf-8").split("\n\n")
    if c.strip()
]
_CHUNK_VECTORS: list[list[float]] | None = None


def get_vector(text: str) -> list[float]:
    res = gemini_client.embeddings.create(model="gemini-embedding-2", input=text)
    return res.data[0].embedding


def similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    len_a = math.sqrt(sum(a * a for a in vec_a))
    len_b = math.sqrt(sum(b * b for b in vec_b))
    if len_a == 0.0 or len_b == 0.0:
        return 0.0
    return dot / (len_a * len_b)


def _keyword_score(query: str, chunk: str) -> float:
    query_words = set(re.findall(r"[a-z0-9]+", query.lower()))
    chunk_words = set(re.findall(r"[a-z0-9]+", chunk.lower()))
    if not query_words or not chunk_words:
        return 0.0
    return len(query_words & chunk_words) / len(query_words)


def _get_chunk_vectors() -> list[list[float]] | None:
    global _CHUNK_VECTORS
    if _CHUNK_VECTORS is not None:
        return _CHUNK_VECTORS
    try:
        _CHUNK_VECTORS = [get_vector(chunk) for chunk in CHUNKS]
        return _CHUNK_VECTORS
    except Exception as exc:
        logger.warning("Failed to embed brochure chunks, falling back to keyword search: %s", exc)
        return None


def search_brochure(query: str, top_k: int = 4) -> str:
    chunk_vectors = _get_chunk_vectors()

    if chunk_vectors is not None:
        try:
            query_vec = get_vector(query)
            scored = [
                (0.75 * similarity(query_vec, vec) + 0.25 * _keyword_score(query, chunk), chunk)
                for chunk, vec in zip(CHUNKS, chunk_vectors)
            ]
            scored.sort(key=lambda x: x[0], reverse=True)
            top = [chunk for score, chunk in scored[:top_k] if score > 0.28]
            return "\n\n".join(top) if top else "NO RELEVANT INFO FOUND."
        except Exception as exc:
            logger.warning("Embedding query failed, falling back to keyword search: %s", exc)

    # Fallback: keyword overlap search if Gemini API is unavailable or rate-limited
    kw_scored = [(_keyword_score(query, chunk), chunk) for chunk in CHUNKS]
    kw_scored.sort(key=lambda x: x[0], reverse=True)
    top = [chunk for score, chunk in kw_scored[:top_k] if score > 0.0]
    return "\n\n".join(top) if top else "NO RELEVANT INFO FOUND."
