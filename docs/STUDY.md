# StyleLoop user study: research question, protocol, questionnaire

Framing from the proposal slides (Oct): *"AI suggests; you decide"*, *"Not autopilot. A creative partner"*, ideate → explore → refine, *"Less buying. More trying."*

## Research question
**Can an AI stylist that suggests while the user stays in control (locks, steering, final choice) help non-expert users explore their wardrobe more creatively than mixing and matching on their own, without taking away their sense of ownership of the outfit?**

Sub-questions:
- **RQ1 – Exploration (ideate/explore):** do users try more, and more varied, combinations with the AI? (log data: chat turns, changes, shuffles; CSI exploration)
- **RQ2 – Creativity support:** does the AI condition score higher on the Creativity Support Index factors (exploration, enjoyment, expressiveness, immersion, results worth effort)?
- **RQ3 – Control & ownership ("you decide"):** do users still feel in control, and feel the outfit is *theirs*, when the AI suggests changes?

### Proposal vs. what was built (for slides and report)
| Proposal | Built | Why |
|---|---|---|
| User's own wardrobe photos + inspiration uploads | Study 1 used a fixed Polyvore wardrobe. The current wardrobe is 109 items (61 men's, 48 women's). A text box, "A look you like", feeds the intent parser. You can also photograph or upload a garment, set its slot, colour, formality and warmth yourself, then search My clothes, wear it, correct those labels, or delete it. Study 1 hides upload, so those testers still get the same wardrobe. Study 2 includes upload, My clothes, undo, and the inspiration box. Automatic tagging of those photos is still future work (`docs/FUTURE_WORK.md`) | Same wardrobe for every tester, so results are comparable |
| FashionCLIP / VLM tags | Hand-labelled formality, warmth, colour | Labels have to be reliable for the study. **Validated:** FashionCLIP zero-shot agrees well with the hand labels: slot 98%, colour 76%, formality ρ=0.80, warmth ρ=0.76 (`analysis/fashionclip/summary.md`). So FashionCLIP could tag a user's own uploaded wardrobe automatically |
| Qwen LLM generates + revises looks | Free OpenRouter LLM writes the stylist's reaction, turns free text into constraints, and names a saved look. Rules still choose every garment. If the user names a piece that is in the wardrobe, the page puts that piece on | Free small models hallucinated garments and scores when generating whole replies (3/8 faithful). Reaction + facts + critic gave 8/8 |
| Python rules + ranking, locks respected | Rule-based scoring/ranking (in the page) + Python critic on LLM output; locks respected | ✓ |
| Interactive builder: swap, steer, compare, save | ✓ plus style meter and rating | ✓ |
| (after the study, Dec) LLM understands free text | LLM → validated JSON intent → rules pick garments; study v2 (`?study=2`) | See "AI intent parsing" below |

### AI intent parsing (added after study 1)
**Problem.** In study 1, free text was keyword-matched to a handful of rule operations. Anything outside the keywords got "I didn't quite catch that", and some requests were simply wrong: "make it colder" matched `cold` and made the outfit *warmer*, and "warmer colours" was read as temperature.

**Assessment.** Letting the LLM pick garments was already ruled out (3/8 faithful). Letting it *expand the request into constraints* keeps the same guarantee. The LLM returns JSON: shifts on formality, warmth and boldness; preferred or avoided colours, colour temperature, styles, materials and patterns; weatherproof; which slots; and how many changes. Python drops anything outside the tag vocabulary, clamps the numbers, and removes contradictions (the same word preferred and avoided). The page's rules then rank real garments with those constraints, respecting locks. If the LLM is off, slow or invalid, the keyword matcher takes over, now with "colder" fixed. The facts line shows the expanded constraints (e.g. "Going more casual, retro, rugged and edgy: …"), so users can see how their words were interpreted. The cost is one extra LLM call per typed message.

**Tags added for it** (hand-labelled for all 109 items): `style` (classic, minimal, tailored, edgy, sporty, streetwear, preppy, romantic, boho, rugged, retro), `material`, `pattern`, `weatherproof`, `boldness` (0–2). Colour temperature is derived from the colour family.

**Observed failure modes of the free model**, handled in code: it picks a suggested reply almost every time (now only accepted if the user's words overlap with it); it over-fills the JSON (contradictions removed); it answers "lose the watch" with a swap (rewritten to remove); and it reads "how do I look" as a style change (rating questions skip the LLM).

**Study 2** (`?study=2`) keeps the same two tasks as study 1, and adds the later tools: LLM intent parsing, named garments, undo, wardrobe search, text inspiration, and photo upload with My clothes. Text in "A look you like" always goes to the LLM; a garment named there is worn too, and the LLM steers the rest. In the chat, a named garment still skips the LLM and counts as `fb`. Study 1 stays frozen.

## Systems combined
1. **Generative AI:** a free LLM via OpenRouter (Nemotron 3.5 Lightning, falling back to Gemma 4). In study 1 it only wrote the stylist's reaction, placed before the facts. A rule-based critic rejects any reaction that names garments, colours or scores; one retry, then the scripted line. (Report finding: when it rewrote whole replies, only 3/8 were faithful; with reaction + facts, 8/8.) After study 1 it also parses free text into validated constraints and writes a title and description for a saved look. It still never picks a garment.
2. **Rule-based styling system:** every garment has hand-labelled formality (1–5), warmth (1–3), colour family, and, since the intent parser, style, material, pattern, weatherproof and boldness. It scores outfits against the occasion, executes the parsed constraints, picks garments for "more formal / casual / warmer / cooler / swap X / surprise me", wears a garment the user names, and rates outfits out of 10. The style meter shows formality, warmth and palette. The user can lock pieces, undo a change, and search the wardrobe. In normal use and in study 2, an uploaded piece uses the labels the user typed; the rules then treat it like any other garment. Study 1 hides undo and upload.
3. **Dialogue manager:** 5 scripted occasions, each with 5 turns of 2 suggested replies. In study 1, free text is keyword-matched, so conversations are reproducible. In study 2 and in normal use, free text goes through the LLM intent parser first, then the same keyword matcher if the model is off or invalid (see above).
4. **Dataset:** 109 garments curated from Polyvore Outfits (61 men's, 48 women's; product photos on a white background). The user picks one wardrobe at the start. Study 1 began on the earlier men's set and, from 5 Dec, also offered the women's set. Session codes with no gender prefix are from before that picker; later codes start with `men` or `women`. Normal use and study 2 can add the user's own photos on top of that set; those photos stay in the browser. Study 1 does not load them.

## Protocol (within-subjects, ~12 min per person)
1. Send the tester the link `https://<deployment>/?study=1` (or `?study=2` for the intent-parsing version). Desktop or laptop is preferred.
2. The app runs **2 tasks**:
   - Condition **ai**: chat with the stylist plus the wardrobe.
   - Condition **solo**: wardrobe and shuffle only. This is the **baseline**: a classic outfit-builder or digital-closet app, like Stylebook or Whering.
   - The condition order is randomised, and so is the pairing of occasion to condition (dinner date / cold campus day). This counterbalances learning effects.
3. At the end the app shows a **session code** with log data: condition, occasion, time, chat turns, manual changes, shuffles, locks, saves, rule-based rating and final outfit. The tester pastes it into the form.
4. The tester fills in the Google Form below.

Target **≥ 12 testers** (minimum 8). Ask friends, classmates and family, ideally with a mix of fashion interest.

## Questionnaire (build this as a Google Form)
**Section 1 – About you**
1. Age range: <18 / 18–24 / 25–34 / 35+
2. How interested are you in fashion? (1 not at all – 5 very)
3. How often do you struggle to decide what to wear? (1 never – 5 every day)
4. How often do you use AI chatbots (ChatGPT etc.)? (never / monthly / weekly / daily)
5. **Paste your session code** (short answer, required)

**Section 2 – Task WITH the AI stylist** (1 strongly disagree – 7 strongly agree). Items are adapted from the Creativity Support Index (Cherry & Latulipe 2014).
1. It was easy for me to explore many different outfit ideas. *(Exploration)*
2. I enjoyed using the tool and would use it again. *(Enjoyment)*
3. I was able to be very creative while doing the task. *(Expressiveness)*
4. I became absorbed in the activity and forgot about the tool. *(Immersion)*
5. I was satisfied with what I got out of the tool, it was worth the effort. *(Results worth effort)*
6. The final outfit feels like *my* outfit, not the tool's. *(Ownership)*
7. I felt in control of the outfit at all times. *(Control)*
8. The stylist suggested combinations I would not have thought of myself. *(Novelty)*
9. The stylist's replies felt natural and helpful. *(LLM quality)*

**Section 3 – Task ON YOUR OWN**: questions 1–7 again, same scale.

**Section 4 – Comparison & open questions**
1. Which way did you prefer? With the stylist / On my own / No preference
2. What did the stylist do that helped you most? (paragraph)
3. What annoyed you or felt wrong? (paragraph)
4. Did the style meter (formality / warmth / palette) influence your choices? (1–5)
5. Anything else? (paragraph)

Export the responses: Google Form → Responses → Sheets → File → Download CSV → `analysis/responses.csv`, then run `python analysis/analyze_results.py`.

## Slides for results (due Tue 8 Dec 23:59)
- n, demographics
- Bar chart: CSI factors, AI vs solo (mean ± SD), plus a Wilcoxon signed-rank p-value per factor (small n, so report it as exploratory)
- Log data: chat turns, manual changes and time per condition
- Preference split
- 3–4 quotes from the open questions
- Limitations of study 1 (n=9): small sample, fixed Polyvore wardrobe rather than the tester's own clothes, keyword-matched dialogue, and an LLM that only rewrote the stylist's line. Do not describe the current app with that last sentence: intent parsing, saved-look descriptions, named garments, text inspiration, undo, wardrobe search, and photo upload came after those tests. Study 1 hides upload. Study 2 includes it. The user types the labels; FashionCLIP does not tag the photo. No study 2 responses are in `analysis/responses.csv`.
