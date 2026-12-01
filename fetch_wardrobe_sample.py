"""Fetch six demo garment photos by row, without downloading a dataset shard."""

import ast
from io import BytesIO
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from PIL import Image


DATASET = "wargoninnovation/clothingdatasetsecondhand"
VIEWER = "https://datasets-server.huggingface.co"
SOURCE = f"https://huggingface.co/datasets/{DATASET}"
OUTPUT = Path(__file__).resolve().parent / "wardrobe-sample"

# These type IDs are ClassLabel values from the processed dataset's card.
SAMPLES = [
    ("casual-night-out", "top", 3, "T-shirt", ("Blue", "White", "Black")),
    ("casual-night-out", "bottom", 8, "Jeans", ("Blue",)),
    ("smart-casual-dinner", "top", 12, "Shirt", ("Green", "White", "Blue")),
    ("smart-casual-dinner", "bottom", 14, "Trousers", ("Black", "Grey")),
    ("surprise-me", "top", 2, "Sweater", ("Orange", "Brown", "Red")),
    ("surprise-me", "bottom", 14, "Trousers", ("Beige", "Brown")),
]


def get(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def candidate_rows():
    # Fetch a bounded slice of metadata. Image entries contain URLs, not photo bytes.
    for offset in range(0, 400, 100):
        params = urlencode({
            "dataset": DATASET, "config": "default", "split": "train",
            "offset": offset, "length": 100,
        })
        yield from json.loads(get(f"{VIEWER}/rows?{params}"))["rows"]


def colors_of(row):
    try:
        colors = ast.literal_eval(row.get("colors") or "[]")
    except (ValueError, SyntaxError):
        return []
    return colors if isinstance(colors, list) else []


def color_rank(row, wanted):
    colors = colors_of(row)
    return min((wanted.index(color) for color in colors if color in wanted), default=len(wanted))


def main():
    OUTPUT.mkdir(exist_ok=True)
    used = set()
    candidates = [
        entry for entry in candidate_rows()
        if entry["row"].get("image_type") == "front" and (entry["row"].get("image") or {}).get("src")
    ]
    manifest = []
    for scene, slot, type_id, garment_type, wanted in SAMPLES:
        entry = min(
            (entry for entry in candidates if entry["row_idx"] not in used and entry["row"].get("type") == type_id),
            key=lambda entry: color_rank(entry["row"], wanted), default=None,
        )
        if entry is None:
            raise RuntimeError(f"No sample available for {scene} / {slot}")
        row = entry["row"]
        row_index = entry["row_idx"]
        filename = f"{scene}-{slot}.png"
        with Image.open(BytesIO(get(row["image"]["src"]))) as image:
            rgba = image.convert("RGBA")
            alpha_min, alpha_max = rgba.getchannel("A").getextrema()
            rgba.save(OUTPUT / filename)
        used.add(row_index)
        manifest.append({
            "scene": scene,
            "slot": slot,
            "type": garment_type,
            "colors": colors_of(row),
            "file": filename,
            "transparent_background": alpha_min == 0 and alpha_max > 0,
            "row": row_index,
            "original_filename": row.get("filename"),
        })
        print(f"Saved {filename}", flush=True)
    (OUTPUT / "wardrobe.json").write_text(json.dumps({
        "source": SOURCE,
        "original_dataset": "https://doi.org/10.5281/zenodo.13788681",
        "credit": "Farrukh Nauman, RISE, Wargön Innovation, and Myrorna",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "items": manifest,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
