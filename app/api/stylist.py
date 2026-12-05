"""POST /api/stylist — gives the stylist a voice with a free LLM on OpenRouter.

Division of labour:
- the page's rule-based system decides the FACTS (which garments changed, the score) and writes them as plain text;
- the LLM writes one short in-character reaction to what the user said (the "life");
- a rule-based critic rejects any reaction that mentions garments or scores, so the LLM can never contradict the board.
Reply = reaction + facts. If the LLM fails, is slow or is rejected twice, the page uses its scripted line.
Works as a Vercel Python function and from dev_server.py.
"""

import json
import os
import re
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

MODELS = [m.strip() for m in os.environ.get(
    "OPENROUTER_MODELS",
    "nvidia/nemotron-3.5-lightning:free,nvidia/nemotron-3.5-super-vl:free,google/gemma-4-31b-it:free"
).split(",") if m.strip()][:3]  # OpenRouter accepts at most 3 fallbacks

SYSTEM = (
    "You are the stylist inside StyleLoop, an outfit-building app: a warm, witty friend with good taste. "
    "Write ONE short sentence (max 18 words) that you say right before the FACTS, reacting to what the user just "
    "said and to their occasion. You may build on the HINT. The FACTS come right after your sentence and already "
    "describe every change, so: never name any garment, colour, brand or score, and never suggest a change. "
    "Plain text, no emojis, no quotes. Reply with the sentence only."
)

GARMENTS = r"blazer|jacket|overcoat|coat|parka|shirt|oxford|tee|t-shirt|sweater|knit|jumper|hoodie|polo|jeans|" \
           r"denim|trousers|chinos|shorts|shoes|derbies|boots|chukkas|high-tops|low-tops|sneakers|trainers|beanie|" \
           r"cap|scarf|watch|sunglasses|hat|leather|suede|wool|skirt|dress|blouse|cardigan|heels|pumps|flats|sandals|loafers|" \
           r"bag|tote|clutch|purse|earrings|necklace|trench|beret|leggings|tights"
COLOURS = r"black|white|navy|grey|gray|blue|red|green|brown|camel|olive|rust|burgundy|maroon|khaki|tan|pink|beige|cream"


def acceptable(line):
    """Rule-based critic: the reaction may set the tone, never state facts."""
    if not line or len(line.split()) > 26:
        return False
    return not re.search(rf"\b({GARMENTS}|{COLOURS})s?\b|\d", line.lower())


def stylist_reply(payload):
    # Several free keys (one per teammate) can be given comma-separated; on a rate limit we move to the next.
    keys = [k.strip() for k in os.environ.get("OPENROUTER_API_KEY", "").split(",") if k.strip()]
    facts = str(payload.get("facts", ""))[:600]
    if not keys or not facts:
        return None
    context = (
        f"Occasion: {str(payload.get('occasion', ''))[:240]}\n"
        f"User just said: {str(payload.get('user', ''))[:200]}\n"
        f"HINT: {str(payload.get('hint', ''))[:200]}\n"
        f"FACTS (not yours to repeat): {facts}"
    )
    body = json.dumps({
        "models": MODELS,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": context}],
        "max_tokens": 120,
        "reasoning": {"enabled": False},  # free models are often reasoning models; we only want the line
        "temperature": 0.9,
    }).encode()
    tries = 0
    for key in keys:
        request = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "X-Title": "StyleLoop"},
        )
        while tries < 2:  # one retry if the critic rejects the line
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    data = json.load(response)
                line = (data["choices"][0]["message"]["content"] or "").strip().strip('"').split("\n")[0]
            except urllib.error.HTTPError as error:
                if error.code in (401, 429):
                    break  # key invalid or out of free requests: try the next one
                return None
            except Exception:
                return None
            tries += 1
            if acceptable(line):
                return {"text": f"{line} {facts}", "reaction": line, "model": data.get("model")}
    return None


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError:
            payload = {}
        out = json.dumps(stylist_reply(payload) or {"text": None}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)
