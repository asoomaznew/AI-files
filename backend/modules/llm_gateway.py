# ─────────────────────────────────────────────────────────────────────────────
# modules/llm_gateway.py
# AI Provider Gateway: Ollama (Local) → Gemini (Cloud Fallback)
# يحاول أولاً Ollama المحلي (مجاني وسريع)، وإذا مش متاح يروح لـ Gemini
# ─────────────────────────────────────────────────────────────────────────────

import os
import json
import httpx
import logging

logger = logging.getLogger(__name__)

# ── Config ──────────────────────────────────────────────────────────────────

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


async def ping_ollama() -> bool:
    """Check if Ollama is running locally."""
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            return resp.status_code == 200
    except Exception:
        return False


async def call_ollama(prompt: str) -> str:
    """Call Ollama local model."""
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are an expert financial accountant AI. "
                            "Return ONLY valid JSON — no markdown, no explanation."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                "options": {"temperature": 0.1, "num_ctx": 4096, "num_predict": 2048},
                "stream": False,
                "format": "json",
            },
        )
        resp.raise_for_status()
        data = resp.json()
        raw = data.get("message", {}).get("content", "")
        return _clean_json(raw)


async def call_gemini(prompt: str) -> str:
    """Call Google Gemini API."""
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set.")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}"
        f":generateContent?key={GEMINI_API_KEY}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 2048,
            "responseMimeType": "application/json",
        },
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()

        # Parse Gemini response structure
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned no candidates.")
        
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            raise RuntimeError("Gemini returned empty parts.")
        
        raw = parts[0].get("text", "")
        return _clean_json(raw)


async def ask_llm(prompt: str) -> str:
    """
    Smart gateway: tries Ollama first (free, local, fast),
    falls back to Gemini if Ollama is unavailable.
    Returns the raw JSON string from the LLM.
    """
    # 1. Try Ollama first
    if await ping_ollama():
        try:
            logger.info(f"🦙 Using Ollama ({OLLAMA_MODEL}) for AI categorization...")
            result = await call_ollama(prompt)
            logger.info("✅ Ollama responded successfully.")
            return result
        except Exception as e:
            logger.warning(f"⚠️ Ollama failed: {e}. Falling back to Gemini...")

    # 2. Fallback to Gemini
    if GEMINI_API_KEY:
        try:
            logger.info(f"☁️ Using Gemini ({GEMINI_MODEL}) for AI categorization...")
            result = await call_gemini(prompt)
            logger.info("✅ Gemini responded successfully.")
            return result
        except Exception as e:
            logger.error(f"❌ Gemini also failed: {e}")
            raise

    raise RuntimeError(
        "No AI provider available. "
        "Either start Ollama locally or set GEMINI_API_KEY in .env"
    )


def _clean_json(raw: str) -> str:
    """Strip markdown fences and extract JSON."""
    import re
    # Remove ```json ... ``` fences
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw)
    if match:
        return match.group(1).strip()
    # Try to find raw JSON object
    first = raw.find("{")
    last = raw.rfind("}")
    if first != -1 and last > first:
        return raw[first : last + 1].strip()
    return raw.strip()
