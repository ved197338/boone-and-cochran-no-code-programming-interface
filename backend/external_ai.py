"""
External AI API Client for Boone and Cochran No-Code Programming Interface.
Supports any OpenAI-compatible endpoint (OpenAI, OpenRouter, Groq, DeepSeek,
Mistral, Ollama, LM Studio, vLLM, etc.), Anthropic Messages API, and Google Gemini API.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, Generator, List, Optional

from backend.qwen_engine import get_system_prompt_for_board


def _normalize_base_url(base_url: str, api_format: str) -> str:
    url = (base_url or "").strip().rstrip("/")
    if not url:
        if api_format == "anthropic":
            return "https://api.anthropic.com/v1"
        if api_format == "gemini":
            return "https://generativelanguage.googleapis.com/v1beta"
        return "https://api.openai.com/v1"
    return url


def _build_messages(
    messages: List[Dict[str, str]],
    board_id: Optional[str],
    build_mode: bool,
) -> List[Dict[str, str]]:
    sys_prompt = get_system_prompt_for_board(board_id, build_mode=build_mode)
    cleaned: List[Dict[str, str]] = [{"role": "system", "content": sys_prompt}]
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if role in ("user", "assistant") and content:
            cleaned.append({"role": role, "content": content})
    return cleaned


def stream_external_chat(
    messages: List[Dict[str, str]],
    config: Dict[str, Any],
    board_id: Optional[str] = "stm32_l476rg",
    build_mode: bool = False,
    temperature: float = 0.2,
    max_tokens: int = 1024,
    top_p: float = 0.95,
) -> Generator[str, None, None]:
    """Streams tokens from a user-configured external AI API."""
    api_format = (config.get("format") or "openai").strip().lower()
    base_url = _normalize_base_url(config.get("base_url", ""), api_format)
    api_key = (config.get("api_key") or "").strip()
    model = (config.get("model") or "").strip()

    if not model:
        raise ValueError("External AI model name is required in Settings.")

    full_messages = _build_messages(messages, board_id, build_mode)

    if api_format == "anthropic":
        yield from _stream_anthropic(base_url, api_key, model, full_messages, temperature, max_tokens)
    elif api_format == "gemini":
        yield from _stream_gemini(base_url, api_key, model, full_messages, temperature, max_tokens, top_p)
    else:
        yield from _stream_openai(base_url, api_key, model, full_messages, temperature, max_tokens, top_p)


def _stream_openai(
    base_url: str,
    api_key: str,
    model: str,
    messages: List[Dict[str, str]],
    temperature: float,
    max_tokens: int,
    top_p: float,
) -> Generator[str, None, None]:
    endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "User-Agent": "Boone-Cochran-Interface/2.2",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "top_p": top_p,
        "stream": True,
    }).encode("utf-8")

    req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "text/event-stream" not in ctype:
                raw = json.loads(resp.read().decode("utf-8"))
                content = raw["choices"][0]["message"]["content"]
                if content:
                    yield content
                return

            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    text = delta.get("content")
                    if text:
                        yield text
                except Exception:
                    continue
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"External API HTTP {exc.code}: {detail[:300]}") from exc


def _stream_anthropic(
    base_url: str,
    api_key: str,
    model: str,
    messages: List[Dict[str, str]],
    temperature: float,
    max_tokens: int,
) -> Generator[str, None, None]:
    endpoint = base_url if base_url.endswith("/messages") else f"{base_url}/messages"
    sys_text = ""
    chat_msgs = []
    for m in messages:
        if m["role"] == "system":
            sys_text = m["content"]
        else:
            chat_msgs.append(m)

    headers = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
    }
    payload = json.dumps({
        "model": model,
        "system": sys_text,
        "messages": chat_msgs,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }).encode("utf-8")

    req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                try:
                    ev = json.loads(data_str)
                    if ev.get("type") == "content_block_delta":
                        txt = ev.get("delta", {}).get("text")
                        if txt:
                            yield txt
                except Exception:
                    continue
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Anthropic API HTTP {exc.code}: {detail[:300]}") from exc


def _stream_gemini(
    base_url: str,
    api_key: str,
    model: str,
    messages: List[Dict[str, str]],
    temperature: float,
    max_tokens: int,
    top_p: float,
) -> Generator[str, None, None]:
    sys_text = ""
    contents = []
    for m in messages:
        if m["role"] == "system":
            sys_text = m["content"]
        else:
            role = "model" if m["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m["content"]}]})

    if ":generateContent" in base_url:
        endpoint = base_url
    else:
        endpoint = f"{base_url}/models/{model}:generateContent"
    if api_key and "key=" not in endpoint:
        sep = "&" if "?" in endpoint else "?"
        endpoint = f"{endpoint}{sep}key={api_key}"

    body: Dict[str, Any] = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
            "topP": top_p,
        },
    }
    if sys_text:
        body["systemInstruction"] = {"parts": [{"text": sys_text}]}

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
            parts = raw.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            for p in parts:
                if p.get("text"):
                    yield p["text"]
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Gemini API HTTP {exc.code}: {detail[:300]}") from exc


def test_external_connection(config: Dict[str, Any]) -> Dict[str, Any]:
    """Performs a lightweight verification request against the configured external API."""
    try:
        chunks = list(
            stream_external_chat(
                messages=[{"role": "user", "content": "Reply with OK only."}],
                config=config,
                board_id="stm32_l476rg",
                build_mode=False,
                temperature=0.0,
                max_tokens=16,
            )
        )
        preview = "".join(chunks).strip()[:80]
        return {"ok": True, "message": f"Connected ({preview or 'OK'})"}
    except Exception as exc:
        return {"ok": False, "message": str(exc)}

