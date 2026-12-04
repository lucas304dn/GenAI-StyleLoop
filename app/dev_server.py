"""Run StyleLoop: python app/dev_server.py  ->  http://localhost:8000  (also the server on Hugging Face Spaces)

Reads OPENROUTER_API_KEY from the environment or from a .env file next to this script.
Without a key the stylist uses its scripted lines.
"""

import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
env = HERE / ".env"
if env.exists():
    for line in env.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            name, value = line.split("=", 1)
            os.environ.setdefault(name.strip(), value.strip())

from api.stylist import stylist_reply  # noqa: E402  (needs the env first)


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/stylist":
            self.send_error(404)
            return
        payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        out = json.dumps(stylist_reply(payload) or {"text": None}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))  # Hugging Face Spaces uses 7860
    print(f"StyleLoop on http://localhost:{port}  (LLM:", "on" if os.environ.get("OPENROUTER_API_KEY") else "off - scripted", ")", flush=True)
    ThreadingHTTPServer(("", port), partial(Handler, directory=str(HERE))).serve_forever()
