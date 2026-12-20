"""POST /api/stylist — the LLM side of StyleLoop (a free LLM on OpenRouter).

Three modes, picked by payload["mode"]:
- "reaction" (default): one short in-character line said before the FACTS the page's rules decided.
  A rule-based critic rejects any line that names garments, colours or scores, so the LLM can never contradict the board.
- "intent": turns the user's free text into a small JSON of constraints (shift formality/warmth/boldness,
  prefer/avoid colours, styles, materials, patterns, which slots to touch). Python validates it against the tag
  vocabulary; the page's rule system then picks the actual garments. The LLM never chooses a garment itself.
- "describe": a title + short description for a saved look, from the chat history and the final outfit.
  The critic rejects any garment or colour word that is not in the final outfit.
If the LLM fails, is slow or is rejected twice, the reply is empty and the page falls back to its own rules/text.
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

# ---- tag vocabulary (mirrors TAGS in index.html and the fields in wardrobe.json) ----------------------------
SLOTS = ["outer", "top", "bottom", "shoes", "extra"]
COLOUR_FAMILIES = ["black", "white", "grey", "navy", "blue", "brown", "red", "green"]
COLOUR_ALIASES = {"gray": "grey", "charcoal": "grey", "beige": "brown", "tan": "brown", "camel": "brown", "khaki": "brown",
                  "cream": "white", "ivory": "white", "burgundy": "red", "maroon": "red", "rust": "red", "olive": "green"}
STYLES = ["classic", "minimal", "tailored", "edgy", "sporty", "streetwear", "preppy", "romantic", "boho", "rugged", "retro"]
MATERIALS = ["cotton", "denim", "leather", "suede", "wool", "knit", "linen", "silk", "canvas", "synthetic", "metal", "straw"]
PATTERNS = ["solid", "striped", "check", "camo", "print"]
COLOUR_TEMP = {"red": "warm", "brown": "warm", "navy": "cool", "blue": "cool", "green": "cool", "grey": "cool",
               "black": "neutral", "white": "neutral"}  # same as COLOUR_TEMP in index.html
OPS = ["steer", "remove", "rate", "surprise", "none"]
DIMS = ["formality", "warmth", "boldness"]

GARMENTS = r"blazer|jacket|overcoat|coat|parka|shirt|oxford|tee|t-shirt|sweater|knit|jumper|hoodie|polo|jeans|" \
           r"denim|trousers|chinos|shorts|shoes|derbies|boots|chukkas|high-tops|low-tops|sneakers|trainers|beanie|" \
           r"cap|scarf|watch|sunglasses|hat|leather|suede|wool|skirt|dress|blouse|cardigan|heels|pumps|flats|sandals|loafers|" \
           r"bag|tote|clutch|purse|earrings|necklace|trench|beret|leggings|tights|turtleneck|handbag|backpack"
COLOURS = r"black|white|navy|grey|gray|blue|red|green|brown|camel|olive|rust|burgundy|maroon|khaki|tan|pink|beige|cream"

REACTION_SYSTEM = (
    "You are the stylist inside StyleLoop, an outfit-building app: a warm, witty friend with good taste. "
    "Write ONE short sentence (max 18 words) that you say right before the FACTS, reacting to what the user just "
    "said and to their occasion. You may build on the HINT. The FACTS come right after your sentence and already "
    "describe every change, so: never name any garment, colour, brand or score, and never suggest a change. "
    "Your sentence must agree with the FACTS (if they say nothing changed, do not claim a change). "
    "Plain text, no emojis, no quotes. Reply with the sentence only."
)

INTENT_SYSTEM = f"""You translate a user's request in an outfit-building app into a JSON command. You never pick garments: a rule system does that from your constraints.

Garment scales: formality 1 (very casual) to 5 (formal); warmth 1 (summer) to 3 (winter); boldness 0 (plain basic) to 2 (statement piece).
Vocabulary (use ONLY these words):
- slots: {", ".join(SLOTS)}  (outer = jacket/coat/blazer layer, extra = accessory such as hat, scarf, watch, bag, jewellery, sunglasses)
- colours: {", ".join(COLOUR_FAMILIES)}; colour_temp: warm (reds, browns) or cool (blues, greens, greys)
- style: {", ".join(STYLES)}
- material: {", ".join(MATERIALS)}
- pattern: {", ".join(PATTERNS)}

Reply with ONE JSON object and nothing else:
{{"reply_index": null, "op": "steer", "shift": {{"formality": 0, "warmth": 0, "boldness": 0}},
 "prefer": {{"colours": [], "colour_temp": null, "style": [], "material": [], "pattern": [], "weatherproof": null}},
 "avoid": {{"colours": [], "style": [], "material": [], "pattern": []}},
 "slots": [], "max_changes": 2, "why": ""}}

Rules:
- reply_index: null in almost every case. Only 0 or 1 if the user basically repeats that SUGGESTED REPLY in other words.
- op: "steer" = change garments towards the constraints; "remove" = take off the garments in "slots" (only outer or extra);
  "rate" = the user asks for a score or opinion ("how do I look?", "is this good?", "would this work?"); "surprise" = random new look; "none" = not about the outfit.
- shift: -2..2 per scale. "colder weather / it's cold" = warmth +1; "colder / cooler / lighter / it's hot" = warmth -1;
  "dress up" = formality +1; "more relaxed" = formality -1; "louder / more colour" = boldness +1; "toned down" = boldness -1.
- "warmer colours" is colour_temp "warm", NOT warmth. Rain or mud = prefer weatherproof true and warmth +1.
- Translate vibes into styles: e.g. grunge = rugged + edgy, 90s = retro + streetwear, office = tailored, beach = boho, gym = sporty.
- slots: only the slots the user names or clearly implies; [] means the rule system may choose.
- max_changes: 1..3, how many garments may change (1 for a single swap, 3 for "all black" / head-to-toe requests).
- why: max 8 words describing the direction, e.g. "lighter and cooler for the heat". No garment names.
- Fill ONLY what the user asked for or clearly implied; leave everything else empty, 0 or null. Most requests need 1 to 3 fields.
  Never put the same word in both prefer and avoid.

Examples (fields left out = empty/0/null):
- "make it colder" -> {{"op": "steer", "shift": {{"warmth": -1}}, "why": "lighter for warmer weather"}}
- "all black please" -> {{"op": "steer", "prefer": {{"colours": ["black"]}}, "max_changes": 3, "why": "darker head to toe"}}
- "more 90s grunge" -> {{"op": "steer", "shift": {{"formality": -1}}, "prefer": {{"style": ["retro", "rugged", "edgy"]}}, "why": "grungier and more laid-back"}}
- "swap the shoes for something comfier" -> {{"op": "steer", "shift": {{"formality": -1}}, "slots": ["shoes"], "max_changes": 1, "why": "comfier on the feet"}}
- "lose the hat" -> {{"op": "remove", "slots": ["extra"]}}
"""

DESCRIBE_SYSTEM = (
    "You name saved outfits in StyleLoop, an outfit-building app. From the occasion, the chat and the FINAL OUTFIT, "
    'reply with ONE JSON object and nothing else: {"title": "...", "description": "..."}. '
    "title: 2 to 6 words, catchy, no quotes or emojis. description: 1 or 2 sentences, max 35 words, saying what the look "
    "is for and its vibe, reflecting where the conversation ended up (not where it started). Only mention garments and "
    "colours that appear in the FINAL OUTFIT list, and never mention ones that were swapped out."
)


# ---- LLM call ---------------------------------------------------------------------------------------------
def _call(messages, max_tokens=120, temperature=0.9):
    """One chat completion. Several free keys (one per teammate) can be given comma-separated;
    on a rate limit or invalid key we move to the next one. Returns (content, model) or None."""
    keys = [k.strip() for k in os.environ.get("OPENROUTER_API_KEY", "").split(",") if k.strip()]
    body = json.dumps({
        "models": MODELS,
        "messages": messages,
        "max_tokens": max_tokens,
        "reasoning": {"enabled": False},  # free models are often reasoning models; we only want the answer
        "temperature": temperature,
    }).encode()
    for key in keys:
        request = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "X-Title": "StyleLoop"},
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                data = json.load(response)
            return (data["choices"][0]["message"]["content"] or "").strip(), data.get("model")
        except urllib.error.HTTPError as error:
            if error.code in (401, 429):
                continue  # key invalid or out of free requests: try the next one
            return None
        except Exception:
            return None
    return None


def parse_json(text):
    """First {...} block in the model's output (models like to wrap JSON in prose or code fences)."""
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        return None
    try:
        obj = json.loads(match.group(0))
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


# ---- mode: reaction ---------------------------------------------------------------------------------------
def acceptable(line):
    """Rule-based critic: the reaction may set the tone, never state facts."""
    if not line or len(line.split()) > 26:
        return False
    return not re.search(rf"\b({GARMENTS}|{COLOURS})s?\b|\d", line.lower())


def reaction_reply(payload):
    facts = str(payload.get("facts", ""))[:600]
    if not facts:
        return None
    context = (
        f"Occasion: {str(payload.get('occasion', ''))[:240]}\n"
        f"User just said: {str(payload.get('user', ''))[:200]}\n"
        f"HINT: {str(payload.get('hint', ''))[:200]}\n"
        f"FACTS (not yours to repeat): {facts}"
    )
    messages = [{"role": "system", "content": REACTION_SYSTEM}, {"role": "user", "content": context}]
    for _ in range(2):  # one retry if the critic rejects the line
        out = _call(messages)
        if out is None:
            return None
        line = out[0].strip('"').split("\n")[0]
        if acceptable(line):
            return {"text": f"{line} {facts}", "reaction": line, "model": out[1]}
    return None


# ---- mode: intent -----------------------------------------------------------------------------------------
def _num(value, lo, hi, default=0):
    try:
        return max(lo, min(hi, int(round(float(value)))))
    except (TypeError, ValueError):
        return default


def _words(value, vocab, aliases=None):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    out = []
    for v in value:
        v = str(v).strip().lower()
        v = (aliases or {}).get(v, v)
        if v in vocab and v not in out:
            out.append(v)
    return out


STOP = {"make", "more", "less", "with", "that", "this", "some", "something", "want", "please", "could", "would", "about",
        "instead", "really", "little", "outfit", "look", "maybe", "give", "keep", "different", "other", "change"}


REMOVE_WORDS = re.compile(r"\b(lose|drop|remove|ditch|take (it |that |the \w+ )?off|without|get rid|no more)\b")


def _stems(text):
    return {w[:5] for w in re.findall(r"[a-z']+", str(text).lower()) if len(w) >= 4 and w not in STOP}


def clean_intent(obj, replies=(), user=""):
    """Validate the LLM's JSON against the schema and vocabulary; anything unknown is dropped."""
    if not isinstance(obj, dict):
        return None
    op = obj.get("op") if obj.get("op") in OPS else "steer"
    ri = obj.get("reply_index")
    ri = ri if isinstance(ri, int) and not isinstance(ri, bool) and 0 <= ri < len(replies) else None
    # Free models over-pick reply 0, so a scripted reply is only taken if the user's words overlap with it.
    if ri is not None and not (_stems(user) & _stems(replies[ri])):
        ri = None
    shift = obj.get("shift") if isinstance(obj.get("shift"), dict) else {}
    prefer = obj.get("prefer") if isinstance(obj.get("prefer"), dict) else {}
    avoid = obj.get("avoid") if isinstance(obj.get("avoid"), dict) else {}
    temp = str(prefer.get("colour_temp") or prefer.get("color_temp") or "").lower()
    wp = prefer.get("weatherproof")
    intent = {
        "reply_index": ri,
        "op": op,
        "shift": {d: _num(shift.get(d), -2, 2) for d in DIMS},
        "prefer": {
            "colours": _words(prefer.get("colours", prefer.get("colors")), COLOUR_FAMILIES, COLOUR_ALIASES),
            "colour_temp": temp if temp in ("warm", "cool") else None,
            "style": _words(prefer.get("style"), STYLES),
            "material": _words(prefer.get("material"), MATERIALS),
            "pattern": _words(prefer.get("pattern"), PATTERNS),
            "weatherproof": wp if isinstance(wp, bool) else None,
        },
        "avoid": {
            "colours": _words(avoid.get("colours", avoid.get("colors")), COLOUR_FAMILIES, COLOUR_ALIASES),
            "style": _words(avoid.get("style"), STYLES),
            "material": _words(avoid.get("material"), MATERIALS),
            "pattern": _words(avoid.get("pattern"), PATTERNS),
        },
        "slots": _words(obj.get("slots"), SLOTS),
        "max_changes": _num(obj.get("max_changes"), 1, 3, 2),
        "why": " ".join(str(obj.get("why") or "").split()[:10])[:80],
    }
    # Free models over-fill the JSON; remove contradictions so only the user's actual request steers the rules.
    for group in ("colours", "style", "material", "pattern"):
        both = set(intent["prefer"][group]) & set(intent["avoid"][group])
        intent["prefer"][group] = [w for w in intent["prefer"][group] if w not in both]
        intent["avoid"][group] = [w for w in intent["avoid"][group] if w not in both]
    temp = intent["prefer"]["colour_temp"]
    if temp:
        # "warmer colours" + [red, green] -> drop green; "all black" + warm -> the named colour wins, drop the temperature
        opposite = "cool" if temp == "warm" else "warm"
        intent["prefer"]["colours"] = [c for c in intent["prefer"]["colours"] if COLOUR_TEMP[c] != opposite]
        if any(COLOUR_TEMP[c] != temp for c in intent["prefer"]["colours"]):
            intent["prefer"]["colour_temp"] = None
    if intent["why"] and not acceptable(intent["why"]):
        intent["why"] = ""  # same critic as the reaction: no garment names or colours in the "why"
    # Free models often answer "lose the watch" with a steer; taking off a named optional piece is a remove.
    if op == "steer" and intent["slots"] and set(intent["slots"]) <= {"outer", "extra"} and REMOVE_WORDS.search(user.lower()):
        op = intent["op"] = "remove"
    if op == "remove":
        intent["slots"] = [s for s in intent["slots"] if s in ("outer", "extra")]
        if not intent["slots"]:
            return None
    return intent


def intent_reply(payload):
    text = str(payload.get("user", ""))[:200]
    if not text:
        return None
    outfit = payload.get("outfit") if isinstance(payload.get("outfit"), list) else []
    replies = [str(r)[:80] for r in payload.get("replies", [])][:2] if isinstance(payload.get("replies"), list) else []
    locked = _words(payload.get("locked"), SLOTS)
    context = (
        f"OCCASION: {str(payload.get('occasion', ''))[:240]}\n"
        "CURRENT OUTFIT:\n" + "\n".join(f"- {str(o)[:160]}" for o in outfit[:5]) + "\n"
        f"LOCKED SLOTS (cannot change): {', '.join(locked) or 'none'}\n"
        "SUGGESTED REPLIES:\n" + "\n".join(f"{i}: {r}" for i, r in enumerate(replies)) + "\n"
        f"USER SAYS: {text}"
    )
    messages = [{"role": "system", "content": INTENT_SYSTEM}, {"role": "user", "content": context}]
    for _ in range(2):  # one retry on unparseable output
        out = _call(messages, max_tokens=300, temperature=0.2)
        if out is None:
            return None
        intent = clean_intent(parse_json(out[0]), replies, text)
        if intent:
            return {"intent": intent, "model": out[1]}
    return None


# ---- mode: describe ---------------------------------------------------------------------------------------
SLOT_WORDS = {"shoes": "shoes", "top": "top", "bottom": "bottom", "outer": "layer", "extra": "accessory"}


def faithful(text, names, slots):
    """Critic for descriptions: every garment/colour word must occur in the final outfit's names."""
    pool = " ".join(names).lower()
    generic = {SLOT_WORDS[s] for s in slots if s in SLOT_WORDS}
    for word in re.findall(rf"\b(?:{GARMENTS}|{COLOURS})s?\b", text.lower()):
        if word in generic or word in pool or word.rstrip("s") in pool:
            continue
        return False
    return True


def describe_reply(payload):
    outfit = payload.get("outfit") if isinstance(payload.get("outfit"), list) else []
    names = [str(o.get("name", ""))[:80] for o in outfit if isinstance(o, dict)][:5]
    slots = [str(o.get("slot", "")) for o in outfit if isinstance(o, dict)]
    if not names:
        return None
    history = payload.get("history") if isinstance(payload.get("history"), list) else []
    chat = "\n".join(f"{'User' if h.get('role') == 'you' else 'Stylist'}: {str(h.get('text', ''))[:220]}"
                     for h in history[-12:] if isinstance(h, dict))
    context = (
        f"OCCASION: {str(payload.get('occasion', ''))[:240]}\n"
        f"CHAT:\n{chat or '(no chat)'}\n"
        "FINAL OUTFIT:\n" + "\n".join(f"- {n}" for n in names)
    )
    messages = [{"role": "system", "content": DESCRIBE_SYSTEM}, {"role": "user", "content": context}]
    for _ in range(2):  # one retry if the critic rejects it
        out = _call(messages, max_tokens=200, temperature=0.7)
        if out is None:
            return None
        obj = parse_json(out[0]) or {}
        title = " ".join(str(obj.get("title", "")).strip().strip('"').split())
        description = " ".join(str(obj.get("description", "")).strip().split())
        if (title and description and len(title.split()) <= 8 and len(description.split()) <= 60
                and faithful(f"{title} {description}", names, slots)):
            return {"title": title, "description": description, "model": out[1]}
    return None


def stylist_reply(payload):
    mode = payload.get("mode", "reaction")
    return {"intent": intent_reply, "describe": describe_reply}.get(mode, reaction_reply)(payload)


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        out = json.dumps(stylist_reply(payload) or {"text": None}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)
