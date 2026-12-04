"""Download the curated StyleLoop wardrobe from the Polyvore dataset on Hugging Face.

Run once:  python scripts/fetch_wardrobe.py
Writes app/img/<key>.jpg and app/wardrobe.json.

Each item gets hand-written style metadata (formality 1-5, warmth 1-3, colour family).
That metadata is the rule-based system the stylist uses next to the LLM.
"""

import json
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from PIL import Image

DATASET = "Marqo/polyvore"
APP = Path(__file__).resolve().parent.parent / "app"

# slot, key, name, polyvore row, formality, warmth, colour
ITEMS = [
    ("outer", "leather-jacket", "Black leather jacket", 37253, 3, 2, "black"),
    ("outer", "denim-jacket", "Hooded denim jacket", 25386, 2, 2, "blue"),
    ("outer", "suede-varsity", "Tan suede varsity jacket", 37318, 2, 2, "brown"),
    ("outer", "camo-jacket", "Khaki camo field jacket", 7639, 1, 2, "green"),
    ("outer", "parka", "Olive parka with fur hood", 37533, 1, 3, "green"),
    ("outer", "navy-blazer", "Navy blazer", 45560, 4, 1, "navy"),
    ("outer", "check-blazer", "Houndstooth blazer", 52479, 4, 1, "grey"),
    ("outer", "grey-overcoat", "Grey wool overcoat", 40014, 5, 3, "grey"),
    ("outer", "duffle-coat", "Navy shearling duffle coat", 59214, 3, 3, "navy"),
    ("top", "navy-tee", "Navy tee", 12778, 1, 1, "navy"),
    ("top", "striped-tee", "Breton striped tee", 37426, 2, 1, "black"),
    ("top", "oxford-shirt", "White oxford shirt", 38077, 3, 1, "white"),
    ("top", "flannel", "Red check flannel shirt", 21515, 2, 2, "red"),
    ("top", "denim-shirt", "Denim shirt", 37110, 2, 1, "blue"),
    ("top", "dress-shirt", "Crisp white dress shirt", 10615, 5, 1, "white"),
    ("top", "burgundy-shirt", "Burgundy slim shirt", 37846, 4, 1, "red"),
    ("top", "camel-knit", "Camel crew knit", 39823, 3, 3, "brown"),
    ("top", "navy-sweater", "Navy V-neck sweater", 55501, 3, 2, "navy"),
    ("top", "black-hoodie", "Black zip hoodie", 90388, 1, 2, "black"),
    ("top", "green-polo", "Green polo", 51571, 2, 1, "green"),
    ("bottom", "dark-jeans", "Dark straight jeans", 867, 2, 2, "blue"),
    ("bottom", "light-jeans", "Light-wash skinny jeans", 5930, 1, 2, "blue"),
    ("bottom", "black-jeans", "Black jeans", 5931, 2, 2, "black"),
    ("bottom", "olive-chinos", "Olive utility chinos", 38854, 2, 2, "green"),
    ("bottom", "rust-chinos", "Rust chinos", 37782, 2, 2, "red"),
    ("bottom", "check-trousers", "Charcoal check trousers", 39000, 4, 2, "grey"),
    ("bottom", "navy-trousers", "Navy pleated wool trousers", 40779, 5, 2, "navy"),
    ("bottom", "black-trousers", "Black slim trousers", 2910, 4, 2, "black"),
    ("bottom", "chino-shorts", "Khaki chino shorts", 51573, 1, 1, "brown"),
    ("bottom", "denim-shorts", "Frayed denim shorts", 49084, 1, 1, "blue"),
    ("shoes", "white-lowtops", "White canvas low-tops", 6388, 1, 1, "white"),
    ("shoes", "old-skool", "Black skate shoes", 15184, 1, 1, "black"),
    ("shoes", "black-hightops", "Black canvas high-tops", 18668, 1, 1, "black"),
    ("shoes", "maroon-hightops", "Maroon suede high-tops", 12602, 2, 1, "red"),
    ("shoes", "camel-derbies", "Camel suede derbies", 15069, 3, 1, "brown"),
    ("shoes", "black-derbies", "Black leather derbies", 8178, 5, 1, "black"),
    ("shoes", "brown-derbies", "Brown dress shoes", 39004, 4, 1, "brown"),
    ("shoes", "work-boots", "Brown lace-up boots", 5932, 2, 3, "brown"),
    ("shoes", "suede-boots", "Navy suede chukka boots", 37319, 3, 2, "navy"),
    ("shoes", "chelsea-boots", "Black Chelsea boots", 37690, 3, 2, "black"),
    ("extra", "black-beanie", "Black slouchy beanie", 5456, 1, 3, "black"),
    ("extra", "olive-beanie", "Olive knit beanie", 6483, 1, 3, "green"),
    ("extra", "cap", "Pinstripe snapback", 13811, 1, 1, "white"),
    ("extra", "wayfarers", "Black sunglasses", 1528, 2, 1, "black"),
    ("extra", "tortoise-shades", "Tortoiseshell sunglasses", 6722, 3, 1, "brown"),
    ("extra", "burgundy-watch", "Burgundy leather watch", 30065, 4, 1, "red"),
    ("extra", "steel-watch", "Minimal steel watch", 37741, 4, 1, "grey"),
    ("extra", "stripe-scarf", "Striped wool scarf", 38093, 3, 3, "green"),
    ("extra", "black-scarf", "Black ribbed scarf", 37743, 4, 3, "black"),
]


def row(index, tries=5):
    for attempt in range(tries):
        try:
            return _row(index)
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def _row(index):
    query = urlencode({"dataset": DATASET, "config": "default", "split": "data", "offset": index, "length": 1})
    with urlopen(f"https://datasets-server.huggingface.co/rows?{query}", timeout=30) as response:
        return json.load(response)["rows"][0]["row"]


def main():
    (APP / "img").mkdir(parents=True, exist_ok=True)
    items = []
    for slot, key, name, index, formality, warmth, colour in ITEMS:
        data = row(index)
        target = APP / "img" / f"{key}.jpg"
        if not target.exists():
            with urlopen(data["image"]["src"], timeout=30) as response:
                image = Image.open(BytesIO(response.read())).convert("RGB")
            image.thumbnail((420, 420))
            image.save(target, quality=85)
        items.append({
            "key": key, "slot": slot, "name": name, "formality": formality, "warmth": warmth, "colour": colour,
            "img": f"img/{key}.jpg", "polyvore_id": data["item_ID"], "polyvore_text": data["text"],
        })
        print("saved", key, flush=True)
    (APP / "wardrobe.json").write_text(json.dumps({
        "source": "https://huggingface.co/datasets/Marqo/polyvore",
        "credit": "Polyvore Outfits (Vasileva et al. 2018; Han et al. 2017), via Marqo on Hugging Face. Research use.",
        "items": items,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
