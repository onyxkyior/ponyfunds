"""Calls Google Gemini (free tier) for the AI features. Standard library only.

generate() returns the model's text, or raises LLMError (Refused when the model declines).
If the main model is busy or over the free limit, it tries a lighter one before giving up.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from . import config

log = logging.getLogger(__name__)
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
BACKUP_MODEL = "gemini-flash-lite-latest"


class LLMError(Exception):
    pass


class Refused(LLMError):
    pass


FAST_MODEL = "gemini-flash-lite-latest"  # tried first, with thinking turned down: answers in seconds


def _attempts(s):
    """(model, fast settings?) pairs. The last one is the plain request that worked before,
    so a problem with the fast settings can only cost time, never break an answer."""
    other = s["model"] if str(s["model"]).startswith("gemini") else "gemini-flash-latest"
    return [(FAST_MODEL, True), (other, False)] + ([(BACKUP_MODEL, False)] if other != BACKUP_MODEL else [])


def _models(s):
    first = s["model"] if str(s["model"]).startswith("gemini") else "gemini-flash-latest"
    return [first] + ([BACKUP_MODEL] if first != BACKUP_MODEL else [])


def _post(url, body, key, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def generate(system, user, max_tokens=2048, schema=None, timeout=45.0):
    s = config.llm_settings()
    if not s["api_key"]:
        raise LLMError("no key")
    gen = {"maxOutputTokens": max(max_tokens, 2048), "temperature": 0.2}
    if schema is not None:
        gen.update(responseMimeType="application/json", responseJsonSchema=schema)
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": gen}
    last = []
    for model, fast in _attempts(s):
        req = body
        if fast:
            req = dict(body, generationConfig=dict(gen, thinkingConfig={"thinkingLevel": "minimal"}))
        try:
            data = _post(API.format(model=model), req, s["api_key"], min(timeout, 20.0) if fast else timeout)
        except urllib.error.HTTPError as e:
            last.append(f"{model} HTTP {e.code}")
            if e.code in (401, 403):
                break  # the key was refused: another model would be refused too
            continue
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            last.append(f"{model} {type(e).__name__}")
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
        last.append(f"{model} empty ({cand.get('finishReason')})")
    log.warning("Gemini unavailable: %s", "; ".join(last))
    raise LLMError("; ".join(last) or "unavailable")
