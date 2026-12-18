import json
import logging
import re
from config import Config

logger = logging.getLogger(__name__)

try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


def is_gemini_configured():
    """Return True if a real Gemini API key and SDK are available."""
    key = Config.GEMINI_API_KEY
    return bool(GENAI_AVAILABLE and key and not key.startswith("your_") and len(key) > 10)


def _extract_json(text):
    """Parse JSON from model output, stripping markdown fences if present."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return json.loads(cleaned)


def call_gemini_json(system_instruction, user_prompt, demo_fallback_fn):
    """
    Execute a structured JSON prompt against Google Gemini API.
    If no API key is configured or the API errors, returns demo_fallback_fn()
    with is_demo_mode=True so the app remains demonstrable without pretending
    demo outputs are real AI responses.
    """
    if not is_gemini_configured():
        result = demo_fallback_fn()
        return {
            "data": result,
            "is_demo_mode": True,
            "mode_label": "DEMO MODE (No Gemini API Key Configured)",
        }

    try:
        client = genai.Client(api_key=Config.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=Config.GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                temperature=0.3,
            ),
        )
        parsed = _extract_json(response.text)
        return {
            "data": parsed,
            "is_demo_mode": False,
            "mode_label": f"Google Gemini AI ({Config.GEMINI_MODEL})",
        }
    except Exception as exc:
        logger.warning("Gemini API call failed, falling back to DEMO MODE: %s", exc)
        result = demo_fallback_fn()
        return {
            "data": result,
            "is_demo_mode": True,
            "mode_label": f"DEMO MODE (API Fallback: {type(exc).__name__})",
        }
