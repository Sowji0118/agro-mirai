"""Vision client for the leaf-scan pipeline: OpenRouter primary, Groq fallback.

Tries active free-tier vision models on OpenRouter, then falls back to
Groq's vision model, returning ``None`` on total exhaustion so callers can
degrade to secondary analyzers (Kindwise / ONNX CNN) instead of raising.
"""
import base64
import json as json_module
import logging
import re

import requests

from agro_mirai.api.key_pool import KeyPool

logger = logging.getLogger(__name__)

_TIMEOUT_S = 15
_OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
_OPENROUTER_MODELS = (
    "nvidia/nemotron-3.5-super-vl:free",
    "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-31b-it:free",
)
_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
_GROQ_MODEL = "qwen/qwen3.8-27b"

_openrouter_pool = KeyPool("openrouter_vision", "OPENROUTER_VISION_API_KEY", max_keys=5)
_groq_pool = KeyPool("groq_vision", "GROQ_VISION_API_KEY", max_keys=5)

_RETRYABLE_STATUSES = {404, 429, 500, 502, 503, 504}


def _chat_completion(url: str, model: str, api_key: str, prompt: str, image_bytes: bytes) -> dict | None:
    b64 = base64.b64encode(image_bytes).decode("ascii")
    payload: dict = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }
        ],
        "max_tokens": 500,
    }
    if model.startswith("nvidia/nemotron"):
        payload["reasoning"] = {"effort": "none"}
    try:
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=_TIMEOUT_S,
        )
    except requests.RequestException as exc:
        logger.warning("Vision cascade (%s %s): network error: %s", url, model, exc)
        return None
    if resp.status_code != 200:
        logger.warning("Vision cascade (%s %s): HTTP %s", url, model, resp.status_code)
        return {"__retryable__": resp.status_code in _RETRYABLE_STATUSES, "__status__": resp.status_code}
    try:
        return resp.json()
    except ValueError:
        logger.warning("Vision cascade (%s %s): 200 but body was not JSON", url, model)
        return None


def _extract_text(body: dict) -> str | None:
    try:
        return str(body["choices"][0]["message"]["content"]).strip() or None
    except (KeyError, IndexError, TypeError):
        return None


def _parse_json_reply(text: str) -> dict | None:
    """Extracts a JSON object even when a model wraps it in markdown fences."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE).strip()
    try:
        parsed = json_module.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json_module.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            return None
        try:
            parsed = json_module.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json_module.JSONDecodeError:
            return None


def ask_vision(prompt: str, image_bytes: bytes) -> str | None:
    """Tries OpenRouter free vision models across pooled keys, then Groq.

    Returns plain text on success, or ``None`` when every provider fails.
    """
    for key in _openrouter_pool.candidate_keys():
        all_429 = True
        for model in _OPENROUTER_MODELS:
            result = _chat_completion(_OPENROUTER_URL, model, key, prompt, image_bytes)
            if result is None:
                all_429 = False
                continue
            if "__retryable__" in result:
                if result["__status__"] != 429:
                    all_429 = False
                continue
            _openrouter_pool.mark_success(key)
            text = _extract_text(result)
            if text is not None:
                return text
        if all_429:
            _openrouter_pool.mark_rate_limited(key)

    for key in _groq_pool.candidate_keys():
        result = _chat_completion(_GROQ_URL, _GROQ_MODEL, key, prompt, image_bytes)
        if result is None:
            continue
        if "__retryable__" in result:
            if result["__status__"] == 429:
                _groq_pool.mark_rate_limited(key)
            continue
        _groq_pool.mark_success(key)
        text = _extract_text(result)
        if text is not None:
            return text

    logger.warning("Vision cascade: exhausted OpenRouter and Groq, every attempt failed")
    return None


_IS_PLANT_PROMPT = (
    "Look at this image. Decide ONLY: is this a close-up photo of a real "
    "plant/crop leaf -- visible leaf shape, veins, edges, natural texture?\n\n"
    "REJECT (is_plant: false) for: plain/solid/uniform colored surface or "
    "background (including green), blurry/unrecognizable, non-plant object, "
    "person, screen, document, multiple unrelated items, or anything without "
    "clear leaf structure.\n\n"
    "Only accept (is_plant: true) if you can clearly see an actual single "
    "leaf's shape and surface detail.\n\n"
    'Respond with ONLY this JSON, nothing else: {"is_plant": true} or '
    '{"is_plant": false}'
)


def vision_is_plant_precheck(image_bytes: bytes) -> bool | None:
    """Returns True/False on a clear verdict, or None when unreachable."""
    text = ask_vision(_IS_PLANT_PROMPT, image_bytes)
    if text is None:
        return None
    data = _parse_json_reply(text)
    if data is None:
        return None
    verdict = data.get("is_plant")
    return bool(verdict) if isinstance(verdict, bool) else None


_ANALYZE_LEAF_PROMPT = (
    "This image passed a leaf-detection check. Analyze it as a plant "
    "pathologist.\n\n"
    "Respond with ONLY this JSON, nothing else:\n"
    '{"plant_name": "<your best guess at the plant/crop species, even if '
    'uncertain -- never say unknown, always name your closest guess>", '
    '"has_disease": true|false, "disease_name": "<name if has_disease else '
    '\\"healthy\\">", "confidence": <0.0-1.0>, "description": "<one short '
    'sentence on what you see>", "recommended_action": "<one short '
    'actionable sentence>"}'
)


def vision_analyze_leaf(image_bytes: bytes) -> dict | None:
    """Analyzes a confirmed leaf image and returns structured diagnosis fields."""
    text = ask_vision(_ANALYZE_LEAF_PROMPT, image_bytes)
    if text is None:
        return None
    data = _parse_json_reply(text)
    if data is None:
        return None
    try:
        return {
            "plant_name": str(data["plant_name"]),
            "has_disease": bool(data["has_disease"]),
            "disease_name": str(data["disease_name"]),
            "confidence": float(data["confidence"]),
            "description": str(data.get("description") or ""),
            "recommended_action": str(data.get("recommended_action") or ""),
        }
    except (KeyError, TypeError, ValueError):
        return None


_INSPECT_LEAF_PROMPT = (
    "Inspect this image as a plant pathologist.\n"
    "First decide if it shows an actual plant or crop leaf with visible leaf "
    "structure (shape, veins, foliage surface). Reject screens, walls, cloth, "
    "people, documents, or unrecognizable blurs.\n\n"
    "If NOT a plant leaf, respond with ONLY:\n"
    '{"is_plant": false}\n\n'
    "If it IS a plant leaf, respond with ONLY:\n"
    '{"is_plant": true, "plant_name": "<crop species, closest guess>", '
    '"has_disease": true|false, "disease_name": "<disease name or healthy>", '
    '"confidence": <0.0-1.0>, "description": "<one short sentence>", '
    '"recommended_action": "<one short actionable sentence>"}'
)


def vision_inspect_leaf(image_bytes: bytes) -> dict | None:
    """Single-call plant check and leaf disease diagnosis.

    Returns ``{"is_plant": False}``, a full diagnosis dict with
    ``"is_plant": True``, or ``None`` if all vision providers failed.
    """
    text = ask_vision(_INSPECT_LEAF_PROMPT, image_bytes)
    if text is None:
        return None
    data = _parse_json_reply(text)
    if data is None or not isinstance(data.get("is_plant"), bool):
        return None
    if not data["is_plant"]:
        return {"is_plant": False}
    try:
        return {
            "is_plant": True,
            "plant_name": str(data["plant_name"]),
            "has_disease": bool(data["has_disease"]),
            "disease_name": str(data["disease_name"]),
            "confidence": float(data["confidence"]),
            "description": str(data.get("description") or ""),
            "recommended_action": str(data.get("recommended_action") or ""),
        }
    except (KeyError, TypeError, ValueError):
        return None
