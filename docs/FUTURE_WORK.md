# Future work

## Upload your own clothes (AI tagging)

**Today:** normal use can add a photo, but the user types the slot, colour, formality and warmth. Study mode still uses a fixed set of 109 Polyvore garments, so every tester gets the same wardrobe. All of the Polyvore tags were written **by hand**:
- slot, formality (1–5), warmth (1–3) and colour family, from the start;
- style, material, pattern, weatherproof and boldness, added in December for the AI intent parsing.

FashionCLIP (`scripts/fashionclip_tags.py`) did **not** produce these tags. It only *validated* the first four hand labels, zero-shot, on the original 49 men's items: slot 98%, colour 76% (78% counting navy≈blue and grey≈black), formality ρ = 0.80, warmth ρ = 0.76 (`analysis/fashionclip/summary.md`).

**Idea:** let users photograph or upload their own garments and tag them automatically:
1. **FashionCLIP zero-shot** for the attributes it is already validated on: slot, colour family, formality and warmth. Reuse the prompt sets in `scripts/fashionclip_tags.py`. Formality and warmth are the expected level under the softmax over the level prompts.
2. **Extend FashionCLIP to the new tags** with prompt sets for `style`, `material` and `pattern`, using the same vocabulary as `wardrobe.json` and `TAGS` in `api/stylist.py` (e.g. "a rugged workwear item", "a leather item", "a striped item"). Before relying on it, validate against the 109 hand labels the same way as the first four.
3. **A vision LLM** for what CLIP prompts struggle with: a readable `name` ("Navy suede chukka boots"), `weatherproof` and `boldness`. It could also break ties when CLIP's top two classes are close. Its output must be JSON restricted to the tag vocabulary and validated in Python, as the intent parser already does.
4. **The user confirms.** Show the proposed tags as editable chips before saving the garment. This keeps the "AI suggests, you decide" principle, and the corrections could be logged to measure tagging accuracy on real photos.
5. **Background removal** (e.g. `rembg`) so home photos look like the white-background product shots the board is designed for (`mix-blend-mode: multiply`).

Why it fits: the rule system and the AI intent parsing only ever read tags, never images. So any garment with the same tag schema works with steering, ranking, rating and descriptions, with no other changes.

Risks: colour is the weakest attribute (76%), and home photos are much noisier than product shots. Lighting shifts colour, and so do backgrounds and garments that are worn rather than laid flat. Hence step 4.

## Other ideas
- Log every parsed intent in study v2, not just the counts in the session code, to see how users phrase requests and where the parser falls back.
- Let the LLM propose *new* suggested-reply buttons after each turn (validated against the intent schema), instead of the fixed scripted pairs.
