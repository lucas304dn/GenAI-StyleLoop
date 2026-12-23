# StyleLoop: a creativity support tool for building outfits

StyleLoop helps people who aren't fashion experts explore outfit ideas. You say where you're going, and a stylist chat suggests and explains changes. You can also name a look you like, search the wardrobe, add your own photo with a slot, colour, formality and warmth, then search My clothes, wear a piece, correct those labels, or delete it, lock the pieces you love, undo a change, shuffle, and save looks.

It combines three computational systems:

| System | Role |
|---|---|
| **Generative AI**: a free LLM on OpenRouter (NVIDIA Nemotron 3.5, falling back to Gemma 4) | 1. **Understands free text.** It turns "make it colder", "more 90s grunge" or "something for a rainy gig" into a small JSON of constraints (shift formality/warmth/boldness, preferred or avoided colours, styles, materials, patterns, which slots to touch). Python validates the JSON against the tag vocabulary. 2. **Gives the stylist a voice.** It writes a short reaction placed before the facts the rules decided. A critic rejects any reaction that names garments, colours or scores. 3. **Names saved looks.** It writes a title and description from the chat and the final outfit. A critic rejects any garment or colour that isn't in the outfit. The LLM never picks a garment, so it can never contradict the board. |
| **Rule-based styling model** | Each garment has formality, warmth, colour, style, material, pattern, weatherproof and boldness tags. Outfits are scored against the occasion. This system executes the parsed constraints, the "more formal / casual / warmer / cooler / swap X / surprise me" operations, the shuffle, the 1–10 rating and the style meter. |
| **Dialogue manager** | 5 occasions × 5 turns with 2 suggested replies each. If the user names a garment that is in the current wardrobe, the rules put that piece on. Otherwise free text goes to the LLM intent parser; if the LLM is off or its answer is invalid, it is keyword-matched instead. |

The wardrobe has 109 garments (61 men's, 48 women's; the user picks one at the start) from the [Polyvore Outfits dataset](https://huggingface.co/datasets/Marqo/polyvore) (Han et al. 2017; Vasileva et al. 2018), used for research.

## Run locally
Requirements: Python 3.9+. The app itself needs no packages.

```bash
python app/dev_server.py        # http://localhost:8000
```

The stylist works without a key, using its scripted lines. To turn on the LLM:
1. Create a free account at https://openrouter.ai and create an API key. Free models cost nothing.
2. Put it in `app/.env`: `OPENROUTER_API_KEY=sk-or-...` (the file is git-ignored).
3. Optional: `OPENROUTER_MODELS=model-a:free,model-b:free` overrides the fallback list.

The chat header shows `live AI` or `scripted`.

To rebuild the wardrobe (needs Pillow): `python scripts/fetch_wardrobe.py`.

FashionCLIP validation of the hand labels (needs torch, transformers, scipy, pandas): `python scripts/fashionclip_tags.py` writes `analysis/fashionclip/`. Result: slot 98%, colour 76%, formality ρ=0.80, warmth ρ=0.76.

## User study mode
Two versions with the same flow, tasks and suggested-reply buttons:
- `/?study=1`: the original study (Dec 5–6), frozen. Free text is keyword-matched only. Results are in `analysis/`.
- `/?study=2`: the same two tasks, plus the later tools: LLM intent parsing, named garments, undo, wardrobe search, text inspiration, and photo upload with My clothes. The session code starts with `v2 |` and adds `ai<n>:fb<n>` per task (turns parsed by the LLM / keyword fallbacks). `analysis/analyze_results.py` reads both formats.

Open `/?study=1` or `/?study=2`. The tester does two tasks, one with the AI stylist and one alone (the baseline). Condition order and occasion are randomised. At the end they get a session code to paste into the questionnaire. Protocol and questionnaire: [docs/STUDY.md](docs/STUDY.md).

Analysis (needs pandas, scipy, matplotlib):
```bash
python analysis/analyze_results.py analysis/responses.csv   # -> analysis/out/
```

## Deploy (free, for testers)
Live: **https://styleloop-five.vercel.app** (study mode: `/?study=1`). It runs on a Vercel Hobby account, which is free.

To redeploy, copy `app/` to a folder outside git first. Vercel Hobby blocks deploys whose last git commit has another author. Then run `npx vercel link --project styleloop --scope perso-nal` and `npx vercel deploy --prod --scope perso-nal` there. `.vercelignore` keeps `.env` and `dev_server.py` out of the upload. `OPENROUTER_API_KEY` is stored as a Vercel environment variable, and `app/api/stylist.py` runs as a Python serverless function, so the key never reaches the browser.

Note: OpenRouter free models allow **50 requests a day per account** without credits (about 6 testers). Give several keys, one per teammate, comma-separated: `OPENROUTER_API_KEY=key1,key2,key3`. On a rate limit the app moves to the next key. If all are used up, it quietly falls back to the scripted lines. Each typed message uses two calls (intent + reaction), and each save after a chat uses one more (description).

## Repository layout
```
app/                 the tool (index.html, wardrobe.json, img/, api/stylist.py, dev_server.py)
scripts/             data pipeline (fetch_wardrobe.py)
analysis/            questionnaire analysis
docs/                course guidelines, study protocol + questionnaire, FUTURE_WORK.md (uploading your own clothes with AI tagging)
clothes/, wardrobe-sample/, styleloop-*.html   early prototypes (Dec 1)
```

## Milestones & task allocation
| Date | Milestone | Who |
|---|---|---|
| 26–30 Oct | Proposal slides + presentation | all |
| 29 Nov – 1 Dec | UI prototype (HTML flow, layout preview, first garment photos) | Lucas, Jaime |
| 4 Dec | Rebuilt app: Polyvore wardrobe, 5 longer scripted occasions, rule-based styling model, OpenRouter LLM stylist, study mode, questionnaire + analysis | Nicolás |
| 5–6 Dec | User testing | Nicolás |
| 8 Dec | Demo/results slides | Nicolás |
| 20–22 Dec | StyleLoop v2: LLM intent parsing, new garment tags (style, material, pattern, weatherproof, boldness), AI descriptions of saved looks, study v2 mode (`/?study=2`), undo, wardrobe search, "A look you like" inspiration box, photo upload with My clothes | Lucas, Jaime |
| 20–23 Dec | User testing, study 2 (`/?study=2`) | Lucas, Jaime |
| 23 Dec | Final report | _fill in_ |
