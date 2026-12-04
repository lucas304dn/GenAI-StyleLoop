"""Zero-shot tag the wardrobe with FashionCLIP and compare it with the hand labels.

Run: python scripts/fashionclip_tags.py      (needs torch, transformers, pillow, scipy, pandas)
Model: patrickjohncyh/fashion-clip (Chia et al. 2022), a CLIP fine-tuned on Farfetch product data.
Writes analysis/fashionclip/tags.csv and analysis/fashionclip/summary.md.
"""

import json
from pathlib import Path

import pandas as pd
import torch
from PIL import Image
from scipy.stats import spearmanr
from transformers import CLIPModel, CLIPProcessor

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
OUT = ROOT / "analysis" / "fashionclip"
MODEL = "patrickjohncyh/fashion-clip"
LOCAL = ROOT / "models" / "fashion-clip"  # optional local copy (git-ignored), e.g. when HF downloads hit SSL issues
SOURCE = str(LOCAL) if (LOCAL / "model.safetensors").exists() else MODEL

SLOT_PROMPTS = {
    "outer": "a jacket or coat", "top": "a top, shirt, t-shirt or sweater", "bottom": "trousers, jeans or shorts",
    "shoes": "a pair of shoes", "extra": "an accessory such as a hat, scarf, watch or sunglasses",
}
COLOURS = ["black", "white", "grey", "navy", "blue", "brown", "red", "green"]
FORMALITY = {  # level -> prompt
    1: "a very casual streetwear item", 2: "a casual everyday item", 3: "a smart casual item",
    4: "a smart business item", 5: "a formal elegant item for a suit",
}
WARMTH = {1: "a light item for hot summer weather", 2: "an item for mild spring weather", 3: "a warm item for cold winter weather"}


def zero_shot(model, processor, image, prompts):
    inputs = processor(text=prompts, images=image, return_tensors="pt", padding=True)
    with torch.no_grad():
        return model(**inputs).logits_per_image.softmax(dim=-1)[0]


def main():
    items = json.loads((APP / "wardrobe.json").read_text(encoding="utf-8"))["items"]
    model, processor = CLIPModel.from_pretrained(SOURCE).eval(), CLIPProcessor.from_pretrained(SOURCE)
    rows = []
    for item in items:
        image = Image.open(APP / item["img"]).convert("RGB")
        slot_p = zero_shot(model, processor, image, list(SLOT_PROMPTS.values()))
        colour_p = zero_shot(model, processor, image, [f"a {c} piece of clothing" for c in COLOURS])
        form_p = zero_shot(model, processor, image, list(FORMALITY.values()))
        warm_p = zero_shot(model, processor, image, list(WARMTH.values()))
        rows.append({
            "key": item["key"], "name": item["name"],
            "slot": item["slot"], "clip_slot": list(SLOT_PROMPTS)[int(slot_p.argmax())],
            "colour": item["colour"], "clip_colour": COLOURS[int(colour_p.argmax())],
            "formality": item["formality"], "clip_formality": round(float(sum(l * p for l, p in zip(FORMALITY, form_p))), 2),
            "warmth": item["warmth"], "clip_warmth": round(float(sum(l * p for l, p in zip(WARMTH, warm_p))), 2),
        })
        print(rows[-1]["key"], rows[-1]["clip_colour"], rows[-1]["clip_formality"], flush=True)

    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "tags.csv", index=False)

    slot_acc = (df.slot == df.clip_slot).mean()
    colour_acc = (df.colour == df.clip_colour).mean()
    # navy vs blue and grey vs black are near-misses for a colour family; report both strict and lenient.
    near = {("navy", "blue"), ("blue", "navy"), ("grey", "black"), ("black", "grey")}
    colour_lenient = df.apply(lambda r: r.colour == r.clip_colour or (r.colour, r.clip_colour) in near, axis=1).mean()
    rho_f, p_f = spearmanr(df.formality, df.clip_formality)
    rho_w, p_w = spearmanr(df.warmth, df.clip_warmth)
    by_level = df.groupby("formality").clip_formality.mean().round(2).to_dict()
    misses = df[df.colour != df.clip_colour][["name", "colour", "clip_colour"]].to_string(index=False)

    summary = f"""# FashionCLIP zero-shot tags vs. hand labels (n = {len(df)} garments)

Model: `{MODEL}`, zero-shot, no fine-tuning. Formality and warmth = expected level under the softmax over the prompts.

| Attribute | Agreement with hand labels |
|---|---|
| Slot (5 classes) | accuracy {slot_acc:.0%} |
| Colour family (8 classes) | accuracy {colour_acc:.0%} strict, {colour_lenient:.0%} counting navy≈blue and grey≈black |
| Formality (1–5) | Spearman ρ = {rho_f:.2f} (p = {p_f:.3g}) |
| Warmth (1–3) | Spearman ρ = {rho_w:.2f} (p = {p_w:.3g}) |

Mean FashionCLIP formality per hand-labelled level: {by_level}

Colour disagreements:
```
{misses}
```
"""
    (OUT / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
