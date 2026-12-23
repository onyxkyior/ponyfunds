"""Calls Google Gemini (free tier) for the AI features. Standard library only.

generate() returns the model's text, or raises LLMError (Refused when the model declines).
If the main model is busy or over the free limit, it tries a lighter one before giving up.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from . import config

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
FAST_MODEL = "gemini-flash-lite-latest"  # tried first: answers in seconds
TRY_SECONDS = 20.0  # give up on one model after this and try the next


class LLMError(Exception):
    pass


class Refused(LLMError):
    pass


def _models(s):
    """Fast model first, then the configured (stronger, slower) model as the backup."""
    other = s["model"] if str(s["model"]).startswith("gemini") else "gemini-flash-latest"
    return [FAST_MODEL] + ([other] if other != FAST_MODEL else [])


def _post(url, body, key, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def generate(system, user, max_tokens=2048, schema=None, timeout=45.0):
    s = config.llm_settings()
    if not s["api_key"]:
        raise LLMError("no key")
    gen = {"maxOutputTokens": max(max_tokens, 2048), "temperature": 0.2,
           "thinkingConfig": {"thinkingLevel": "minimal"}}  # thinking is what made answers slow
    if schema is not None:
        gen.update(responseMimeType="application/json", responseJsonSchema=schema)
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": gen}
    last = "unavailable"
    for model in _models(s):
        try:
            try:
                data = _post(API.format(model=model), body, s["api_key"], min(timeout, TRY_SECONDS))
            except urllib.error.HTTPError as e:
                if e.code != 400 or "thinkingConfig" not in body["generationConfig"]:
                    raise
                # This model doesn't take the thinking setting: ask again without it.
                plain = dict(body, generationConfig={k: v for k, v in body["generationConfig"].items()
                                                     if k != "thinkingConfig"})
                data = _post(API.format(model=model), plain, s["api_key"], min(timeout, TRY_SECONDS))
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (400, 401, 403):
                break  # bad key or bad request: the backup model would fail the same way
            continue
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            last = type(e).__name__
            continue
        if (data.get("promptFeedback") or {}).get("blockReason"):
            raise Refused("blocked")
        cand = (data.get("candidates") or [{}])[0]
        if cand.get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "RECITATION"):
            raise Refused(cand["finishReason"])
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        if text:
            return text
        last = f"empty ({cand.get('finishReason')})"
    raise LLMError(last)
