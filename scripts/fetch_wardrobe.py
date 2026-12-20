"""Download the curated StyleLoop wardrobe from the Polyvore dataset on Hugging Face.

Run once:  python scripts/fetch_wardrobe.py
Writes app/img/<key>.jpg and app/wardrobe.json.

Each item gets hand-written style metadata (formality 1-5, warmth 1-3, colour family).
The extra tags (style, material, pattern, weatherproof, boldness) live only in wardrobe.json and are carried over.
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
EXTRA_TAGS = ("style", "material", "pattern", "weatherproof", "boldness")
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
    # added Dec 5
    ("outer", "bomber-jacket", "Navy cotton bomber jacket", 51281, 2, 2, "navy"),
    ("outer", "trench-coat", "Khaki trench coat", 80657, 4, 2, "brown"),
    ("top", "white-linen-shirt", "White linen shirt", 85295, 2, 1, "white"),
    ("top", "navy-cardigan", "Navy shawl-collar cardigan", 58135, 3, 3, "navy"),
    ("top", "navy-casual-shirt", "Navy button-down shirt", 57449, 2, 1, "navy"),
    ("bottom", "black-cargo", "Black cargo trousers", 84359, 2, 2, "black"),
    ("bottom", "white-trousers", "White chino trousers", 73932, 3, 2, "white"),
    ("bottom", "khaki-chinos", "Khaki pleated chinos", 66909, 2, 2, "brown"),
    ("shoes", "navy-loafers", "Navy suede penny loafers", 68148, 3, 1, "navy"),
    ("shoes", "navy-running", "Navy running sneakers", 80108, 1, 1, "navy"),
    ("extra", "black-backpack", "Black canvas backpack", 80547, 1, 1, "black"),
    ("extra", "bucket-hat", "Khaki bucket hat", 65052, 1, 1, "green"),
]


# Women's wardrobe, same format (keys prefixed "w-").
WOMEN = [
    ("outer", "w-trench-coat", "Beige trench coat", 14511, 4, 2, "brown"),
    ("outer", "w-camel-coat", "Camel wool coat", 76138, 4, 3, "brown"),
    ("outer", "w-black-coat", "Black belted wool coat", 14610, 5, 3, "black"),
    ("outer", "w-rain-jacket", "Black waterproof rain jacket", 53467, 1, 2, "black"),
    ("outer", "w-leather-jacket", "Black leather biker jacket", 69509, 3, 2, "black"),
    ("outer", "w-denim-jacket", "Light denim jacket", 80090, 2, 2, "blue"),
    ("outer", "w-navy-blazer", "Navy blazer", 6446, 4, 1, "navy"),
    ("outer", "w-black-blazer", "Black blazer", 629, 4, 1, "black"),
    ("outer", "w-grey-cardigan", "Grey cardigan", 9738, 2, 2, "grey"),
    ("top", "w-white-blouse", "White blouse", 30368, 4, 1, "white"),
    ("top", "w-olive-blouse", "Olive silk blouse", 81395, 3, 1, "green"),
    ("top", "w-navy-tee", "Navy v-neck tee", 73243, 1, 1, "navy"),
    ("top", "w-striped-tee", "Black striped tee", 13119, 2, 1, "black"),
    ("top", "w-denim-shirt", "Denim shirt", 23869, 2, 1, "blue"),
    ("top", "w-black-turtleneck", "Black fine-knit turtleneck", 75782, 4, 2, "black"),
    ("top", "w-grey-cable-knit", "Grey cable-knit turtleneck", 70561, 2, 3, "grey"),
    ("top", "w-red-jumper", "Red knit jumper", 67256, 2, 3, "red"),
    ("top", "w-beige-turtleneck", "Beige turtleneck", 59779, 3, 2, "brown"),
    ("bottom", "w-dark-jeans", "Dark skinny jeans", 33430, 2, 2, "navy"),
    ("bottom", "w-light-jeans", "Light blue skinny jeans", 59337, 1, 2, "blue"),
    ("bottom", "w-white-jeans", "White jeans", 92977, 2, 1, "white"),
    ("bottom", "w-black-trousers", "Black tailored trousers", 12901, 4, 2, "black"),
    ("bottom", "w-brown-pants", "Tan skinny trousers", 28576, 3, 2, "brown"),
    ("bottom", "w-navy-pleated-skirt", "Navy pleated midi skirt", 80112, 4, 1, "navy"),
    ("bottom", "w-white-skirt", "White full skirt", 38429, 3, 1, "white"),
    ("bottom", "w-burgundy-skirt", "Burgundy midi skirt", 68217, 3, 2, "red"),
    ("bottom", "w-navy-shorts", "Navy chino shorts", 72951, 2, 1, "navy"),
    ("bottom", "w-olive-shorts", "Olive cuffed shorts", 80459, 1, 1, "green"),
    ("shoes", "w-white-canvas", "White canvas sneakers", 8298, 1, 1, "white"),
    ("shoes", "w-white-leather-sneakers", "White leather sneakers", 76993, 2, 1, "white"),
    ("shoes", "w-black-pumps", "Black suede pumps", 57378, 4, 1, "black"),
    ("shoes", "w-black-flats", "Black ankle-tie flats", 51934, 3, 1, "black"),
    ("shoes", "w-red-loafers", "Red penny loafers", 21672, 3, 1, "red"),
    ("shoes", "w-black-sandals", "Black block-heel sandals", 56242, 3, 1, "black"),
    ("shoes", "w-tan-sandals", "Tan strappy sandals", 42161, 1, 1, "brown"),
    ("shoes", "w-ankle-boots", "Black leather ankle boots", 32223, 3, 2, "black"),
    ("shoes", "w-knee-boots", "Brown leather knee boots", 33072, 3, 3, "brown"),
    ("shoes", "w-green-wellies", "Green rain boots", 63083, 1, 3, "green"),
    ("extra", "w-navy-handbag", "Navy structured handbag", 55382, 4, 1, "navy"),
    ("extra", "w-white-tote", "White tote bag", 51749, 2, 1, "white"),
    ("extra", "w-brown-backpack", "Brown buckle backpack", 20594, 2, 1, "brown"),
    ("extra", "w-straw-hat", "Straw fedora hat", 23929, 1, 1, "brown"),
    ("extra", "w-camel-scarf", "Camel wool scarf", 68571, 2, 3, "brown"),
    ("extra", "w-navy-scarf", "Navy windowpane scarf", 74990, 2, 3, "navy"),
    ("extra", "w-burgundy-scarf", "Burgundy knit scarf", 92034, 2, 3, "red"),
    ("extra", "w-sunglasses", "Black round sunglasses", 10956, 2, 1, "black"),
    ("extra", "w-watch", "Gold and black leather watch", 20182, 4, 1, "brown"),
    ("extra", "w-gold-necklace", "Gold layered necklace", 56479, 3, 1, "brown"),
]


def row(index, tries=5):
    for attempt in range(tries):
        try:
            return _row(index)
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(15 * (attempt + 1))


def _row(index):
    query = urlencode({"dataset": DATASET, "config": "default", "split": "data", "offset": index, "length": 1})
    with urlopen(f"https://datasets-server.huggingface.co/rows?{query}", timeout=30) as response:
        return json.load(response)["rows"][0]["row"]


def main():
    (APP / "img").mkdir(parents=True, exist_ok=True)
    old = APP / "wardrobe.json"
    known = {i["key"]: i for i in json.loads(old.read_text(encoding="utf-8"))["items"]} if old.exists() else {}
    items = []
    for gender, (slot, key, name, index, formality, warmth, colour) in [("men", i) for i in ITEMS] + [("women", i) for i in WOMEN]:
        target = APP / "img" / f"{key}.jpg"
        if key in known and target.exists():  # already downloaded: skip the API (it rate-limits)
            data = {"item_ID": known[key]["polyvore_id"], "text": known[key]["polyvore_text"]}
        else:
            data = row(index)
        if not target.exists():
            with urlopen(data["image"]["src"], timeout=30) as response:
                image = Image.open(BytesIO(response.read())).convert("RGB")
            image.thumbnail((420, 420))
            image.save(target, quality=85)
        items.append({
            "key": key, "gender": gender, "slot": slot, "name": name, "formality": formality, "warmth": warmth, "colour": colour,
            # style/material/pattern/weatherproof/boldness were added to wardrobe.json by hand later: keep them on a rebuild
            **{t: known[key][t] for t in EXTRA_TAGS if t in known.get(key, {})},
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
