"""Thin Gemini wrapper: disk cache by input hash, exponential backoff on 429, token counting."""
from __future__ import annotations

import hashlib
import os
import pathlib
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv(pathlib.Path(__file__).resolve().parent.parent / ".env")
CACHE = pathlib.Path(__file__).resolve().parent.parent / ".cache" / "gemini"
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
_client = None


def client():
    global _client
    if _client is None:
        _client = genai.Client(http_options=types.HttpOptions(timeout=int(os.environ.get('GEMINI_TIMEOUT_MS', '60000'))))
    return _client


def generate(contents, config: types.GenerateContentConfig, tries: int = 4):
    """-> (response, usage{'in','out','cached'}). Same input -> cached response, 0 tokens."""
    key = hashlib.sha256((MODEL + repr(contents) + repr(config)).encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        r = types.GenerateContentResponse.model_validate_json(f.read_text())
        u = r.usage_metadata  # tokens the original call used (a cache hit costs nothing now, but the incident did need them)
        return r, {"in": (u.prompt_token_count or 0) if u else 0, "out": (u.candidates_token_count or 0) if u else 0, "cached": True}
    for i in range(tries):
        try:
            r = client().models.generate_content(model=MODEL, contents=contents, config=config)
            CACHE.mkdir(parents=True, exist_ok=True)
            f.write_text(r.model_dump_json())
            u = r.usage_metadata
            return r, {"in": u.prompt_token_count or 0, "out": u.candidates_token_count or 0, "cached": False}
        except errors.APIError as e:
            daily = "per day" in str(e).lower()  # free-tier daily quota: waiting seconds will not help
            if getattr(e, "code", None) in (429, 503) and i < tries - 1 and not daily:
                time.sleep(2 ** (i + 1))
                continue
            raise
