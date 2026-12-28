#!/usr/bin/env python3
"""Static file server for the flashcards app with no-cache headers.

Also exposes POST /api/conversation-feedback so the browser never sees the
OpenRouter API key. Set OPENROUTER_API_KEY (and optionally APP_PASSCODE) in the
environment; keys are never accepted from the browser.

Usage:
    python3 serve.py [port]     # default 8000
"""
import hmac
import json
import mimetypes
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from ai_feedback import FeedbackError, grade_conversation

mimetypes.add_type("application/manifest+json", ".webmanifest")


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
        super().end_headers()

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/conversation-feedback":
            self.send_json(404, {"ok": False, "error": "not_found"})
            return

        expected = os.environ.get("APP_PASSCODE", "")
        if expected:
            provided = self.headers.get("X-App-Passcode", "")
            if not provided:
                self.send_json(401, {"ok": False, "error": "passcode_required"})
                return
            if not hmac.compare_digest(provided, expected):
                self.send_json(401, {"ok": False, "error": "invalid_passcode"})
                return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 200_000:
                raise ValueError("bad length")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("bad payload")
        except Exception:
            self.send_json(400, {"ok": False, "error": "invalid_request"})
            return

        try:
            feedback = grade_conversation(
                payload.get("transcript"),
                payload.get("scenario"),
            )
        except FeedbackError as exc:
            if exc.code in ("invalid_request", "empty_transcript"):
                status = 400
            elif exc.code == "missing_api_key":
                status = 500
            else:
                status = 502
            self.send_json(status, {"ok": False, "error": exc.code})
            return
        except Exception:
            self.send_json(500, {"ok": False, "error": "server_error"})
            return

        self.send_json(200, {"ok": True, "feedback": feedback})


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("0.0.0.0", port), NoCacheHandler)
    print(f"Serving on http://localhost:{port}/flashcards.html (no-cache)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
