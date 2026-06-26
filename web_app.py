import json
import mimetypes
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import agent
from agent import ToolError


ROOT = Path(__file__).parent.resolve()
WEB_DIR = ROOT / "web"
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8765"))
PUBLIC_URL = os.getenv("PUBLIC_URL", f"http://127.0.0.1:{PORT}")
PHOENIX_WEB_TOKEN = os.getenv("PHOENIX_WEB_TOKEN", "").strip()
OPEN_BROWSER = os.getenv("OPEN_BROWSER", "true").strip().lower() in {"1", "true", "yes", "on"}


class PhoenixHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = unquote(self.path.split("?", 1)[0])
        if path == "/":
            self.send_file(WEB_DIR / "index.html")
            return

        target = (WEB_DIR / path.lstrip("/")).resolve()
        if WEB_DIR not in target.parents and target != WEB_DIR:
            self.send_error(403)
            return
        self.send_file(target)

    def do_POST(self) -> None:
        if not self.authorized():
            self.send_json({"error": "Unauthorized."}, status=401)
            return

        if self.path == "/api/chat":
            self.handle_chat()
            return
        if self.path == "/api/reset":
            agent.save_memory([])
            self.send_json({"ok": True})
            return
        self.send_error(404)

    def handle_chat(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        try:
            payload = json.loads(body.decode("utf-8"))
            message = str(payload.get("message", "")).strip()
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json({"error": "Invalid JSON."}, status=400)
            return

        if not message:
            self.send_json({"error": "Message was empty."}, status=400)
            return

        if message.lower() in {"reset", "clear memory", "reset memory"}:
            agent.save_memory([])
            self.send_json({"answer": "Agent reset.", "reset": True})
            return

        memory = agent.load_memory()
        try:
            answer = agent.run_agent(message, memory)
        except ToolError as exc:
            self.send_json({"error": str(exc)}, status=500)
            return

        memory.extend(
            [
                {"role": "user", "content": message},
                {"role": "assistant", "content": answer},
            ]
        )
        agent.save_memory(memory)
        self.send_json({"answer": answer})

    def send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return

        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, payload: dict, status: int = 200) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def authorized(self) -> bool:
        if not PHOENIX_WEB_TOKEN:
            return True
        header = self.headers.get("Authorization", "")
        return header == f"Bearer {PHOENIX_WEB_TOKEN}"

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), PhoenixHandler)
    print(f"Phoenix browser app running at {PUBLIC_URL}")
    if OPEN_BROWSER:
        webbrowser.open(PUBLIC_URL)
    server.serve_forever()


if __name__ == "__main__":
    main()
