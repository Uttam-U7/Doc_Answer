from functools import lru_cache
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

try:
    import httpx2 as httpx  # Default in google-genai v3+
except ImportError:
    import httpx

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY is missing")

# Force IPv4 via local_address="0.0.0.0" and enforce a strict 10s socket timeout
client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(
        timeout=10000,
        retry_options=types.HttpRetryOptions(attempts=1),
        client_args={
            "transport": httpx.HTTPTransport(local_address="0.0.0.0"),
            "timeout": httpx.Timeout(10.0, connect=5.0),
        },
        async_client_args={
            "transport": httpx.AsyncHTTPTransport(local_address="0.0.0.0"),
            "timeout": httpx.Timeout(10.0, connect=5.0),
        },
    ),
)

EMBEDDING_MODEL = "gemini-embedding-001"




def generate_embeddings(texts: list[str], batch_size: int = 100) -> list[list[float]]:
    if not texts:
        return []

    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("All inputs must contain non-empty text")

    embeddings = []

    # Send chunks in batches instead of one HTTP request per chunk
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=batch,  # Pass the entire batch list directly
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=768
            )
        )
        embeddings.extend([emb.values for emb in response.embeddings])

    return embeddings


@lru_cache(maxsize=1024)
def generate_query_embedding(query: str) -> tuple[float, ...]:
    if not query.strip():
        raise ValueError("Query cannot be empty")

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=query,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=768,
        ),
    )

    # Returning a tuple makes the result hashable for @lru_cache
    return tuple(response.embeddings[0].values)