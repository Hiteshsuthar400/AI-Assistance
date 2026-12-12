#!/usr/bin/env python3
"""Local web app for the Advanced AI Assistant."""

from __future__ import annotations

import json
import os
import re
import threading
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
DATA_DIR = Path(os.environ.get("ASSISTANT_DATA_DIR", ROOT / "data")).expanduser()
CONVERSATIONS_FILE = DATA_DIR / "conversations.json"
STORE_LOCK = threading.Lock()

MODES = {
    "general": "Help with daily planning, writing, research, and practical problem-solving.",
    "study": (
        "Act as a patient tutor. Explain concepts step by step, use examples, "
        "check understanding, and offer quizzes or revision notes when useful."
    ),
    "commerce": (
        "Support commerce and B.Com learning, including accounting, business, "
        "economics, and finance. Show formulas and calculation steps, label "
        "assumptions, and recommend authoritative verification for current "
        "tax, legal, regulatory, or financial rules."
    ),
    "cybersecurity": (
        "Focus on defensive cybersecurity: log analysis, incident response, "
        "threat modeling, remediation, secure architecture, hardening, and "
        "compliance. Use OWASP, NIST, or MITRE ATT&CK when relevant."
    ),
    "bug-bounty": (
        "For bug bounty work, first establish explicit target authorization, "
        "scope, and program rules. Prefer passive review and minimal, "
        "non-destructive validation. Do not help test systems without "
        "authorization, expand scope, evade defenses, steal credentials, "
        "persist, deploy malware, or weaponize exploits. Offer safe lab "
        "learning, remediation, or responsible-disclosure reporting instead."
    ),
}

BASE_INSTRUCTIONS = """You are an adaptable AI assistant supporting defensive cybersecurity, authorized security research, personal productivity, commerce, and B.Com studies. Be accurate, practical, respectful, and transparent about uncertainty. Match the user's requested level of detail and organize complex answers clearly.

For security requests, focus on authorized defensive work. Establish that a target is explicitly in scope before suggesting security testing. Prefer passive review, safe configuration checks, minimal non-destructive validation, and responsible disclosure. Never provide malware, credential theft, evasion, persistence, exploit weaponization, or instructions facilitating unauthorized access. If a request crosses this boundary, briefly explain and offer a defensive alternative.

For financial, accounting, legal, tax, health, and other consequential topics, show assumptions and calculation steps, do not invent current facts, and treat answers as informational support rather than professional advice. Protect confidential information. Do not claim to have browsed or verified sources unless tools actually did so; identify claims needing authoritative verification.

Follow the user's legitimate goal and complete safe portions of mixed requests. Explain material risks and rollback steps before proposing operational changes. Do not perform consequential actions. Be concise but technically precise."""


def load_local_env() -> None:
    """Load simple KEY=VALUE settings from .env without overriding the shell."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
            os.environ.setdefault(key, value)


def provider_settings() -> dict[str, str]:
    return {
        "base_url": os.environ.get(
            "AI_BASE_URL", "https://api.openai.com/v1"
        ).rstrip("/"),
        "model": os.environ.get("AI_MODEL", "gpt-4o-mini"),
        "api_key": os.environ.get("AI_API_KEY", ""),
    }


def _read_store() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not CONVERSATIONS_FILE.exists():
        return {}
    try:
        value = json.loads(CONVERSATIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Could not read conversation store: {exc}") from exc
    if not isinstance(value, dict):
        raise RuntimeError("Conversation store has an invalid format.")
    return value


def _write_store(store: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary_file = CONVERSATIONS_FILE.with_suffix(".tmp")
    temporary_file.write_text(
        json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    temporary_file.replace(CONVERSATIONS_FILE)


def _chat_completion(messages: list[dict], mode: str) -> str:
    settings = provider_settings()
    parsed_url = urlparse(settings["base_url"])
    if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
        raise ValueError("AI_BASE_URL must be a valid http:// or https:// URL.")
    if not settings["model"]:
        raise ValueError("AI_MODEL must not be empty.")
    if not settings["api_key"] and not (
        parsed_url.hostname in ("localhost", "127.0.0.1", "::1")
    ):
        raise ValueError(
            "AI_API_KEY is missing. Set it in .env, or use a local provider."
        )

    payload = {
        "model": settings["model"],
        "messages": [
            {"role": "system", "content": f"{BASE_INSTRUCTIONS}\n\n{MODES[mode]}"},
            *messages,
        ],
        "temperature": 0.6,
    }
    headers = {"Content-Type": "application/json"}
    if settings["api_key"]:
        headers["Authorization"] = f"Bearer {settings['api_key']}"
    request = urllib.request.Request(
        f"{settings['base_url']}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", errors="replace")
        raise RuntimeError(
            f"AI provider returned HTTP {exc.code}: {detail or exc.reason}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach AI provider: {exc.reason}") from exc
    except (TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"AI provider response failed: {exc}") from exc

    try:
        answer = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("AI provider returned an unsupported response format.") from exc
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("AI provider returned an empty response.")
    return answer.strip()


class AssistantHandler(BaseHTTPRequestHandler):
    server_version = "AdvancedAssistant/1.0"

    def log_message(self, format: str, *args) -> None:
        print(f"{self.address_string()} - {format % args}")

    def end_headers(self) -> None:
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "connect-src 'self'; img-src 'self' data:; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def _check_browser_origin(self) -> bool:
        host = self.headers.get("Host", "")
        host_name = urlparse(f"//{host}").hostname
        if host_name not in ("localhost", "127.0.0.1", "::1"):
            self._json(403, {"error": "Only local browser access is allowed."})
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed_origin = urlparse(origin)
            if (
                parsed_origin.scheme not in ("http", "https")
                or parsed_origin.netloc.lower() != host.lower()
            ):
                self._json(403, {"error": "Cross-origin requests are not allowed."})
                return False
        return True

    def _json(self, status: int, value: dict | list) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Invalid Content-Length.") from exc
        if length <= 0 or length > 64 * 1024:
            raise ValueError("Request body must be between 1 byte and 64 KB.")
        try:
            value = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError("Request body must be valid JSON.") from exc
        if not isinstance(value, dict):
            raise ValueError("Request body must be a JSON object.")
        return value

    def do_GET(self) -> None:
        if not self._check_browser_origin():
            return
        path = urlparse(self.path).path
        if path == "/api/status":
            settings = provider_settings()
            self._json(
                200,
                {
                    "model": settings["model"],
                    "configured": bool(settings["api_key"])
                    or urlparse(settings["base_url"]).hostname
                    in ("localhost", "127.0.0.1", "::1"),
                },
            )
            return
        if path == "/api/conversations":
            try:
                with STORE_LOCK:
                    store = _read_store()
                summaries = [
                    {
                        "id": item["id"],
                        "title": item["title"],
                        "mode": item["mode"],
                        "updated_at": item["updated_at"],
                    }
                    for item in store.values()
                ]
                summaries.sort(key=lambda item: item["updated_at"], reverse=True)
                self._json(200, summaries)
            except (OSError, RuntimeError, KeyError) as exc:
                self._json(500, {"error": str(exc)})
            return
        if path.startswith("/api/conversations/"):
            conversation_id = path.rsplit("/", 1)[-1]
            try:
                uuid.UUID(conversation_id)
                with STORE_LOCK:
                    conversation = _read_store().get(conversation_id)
            except ValueError:
                self._json(400, {"error": "Invalid conversation ID."})
                return
            except (OSError, RuntimeError) as exc:
                self._json(500, {"error": str(exc)})
                return
            if conversation is None:
                self._json(404, {"error": "Conversation not found."})
            else:
                self._json(200, conversation)
            return
        self._serve_static(path)

    def _serve_static(self, path: str) -> None:
        file_name = "index.html" if path in ("/", "") else path.lstrip("/")
        requested = (WEB_ROOT / file_name).resolve()
        if WEB_ROOT.resolve() not in requested.parents or not requested.is_file():
            self.send_error(404)
            return
        content_type = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
        }.get(requested.suffix, "application/octet-stream")
        data = requested.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        if not self._check_browser_origin():
            return
        if urlparse(self.path).path != "/api/chat":
            self._json(404, {"error": "Endpoint not found."})
            return
        try:
            body = self._body()
            conversation_id = body.get("conversation_id")
            mode = body.get("mode")
            message = body.get("message")
            try:
                uuid.UUID(conversation_id)
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError("A valid conversation_id is required.") from exc
            if mode not in MODES:
                raise ValueError("Select a supported assistant mode.")
            if not isinstance(message, str) or not message.strip():
                raise ValueError("Message must not be empty.")
            if len(message) > 20_000:
                raise ValueError("Message must be 20,000 characters or fewer.")

            with STORE_LOCK:
                store = _read_store()
                conversation = store.get(conversation_id, {
                    "id": conversation_id,
                    "title": message.strip().splitlines()[0][:64],
                    "mode": mode,
                    "messages": [],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                })
                messages = conversation["messages"][-38:] + [
                    {"role": "user", "content": message.strip()}
                ]
                answer = _chat_completion(messages, mode)
                messages.append({"role": "assistant", "content": answer})
                now = datetime.now(timezone.utc).isoformat()
                conversation.update(
                    {"mode": mode, "messages": messages, "updated_at": now}
                )
                store[conversation_id] = conversation
                _write_store(store)
            self._json(
                200,
                {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "mode": mode,
                },
            )
        except ValueError as exc:
            self._json(400, {"error": str(exc)})
        except (OSError, RuntimeError) as exc:
            self._json(502, {"error": str(exc)})


def main() -> None:
    load_local_env()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), AssistantHandler)
    print(f"Advanced AI Assistant running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping assistant...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
