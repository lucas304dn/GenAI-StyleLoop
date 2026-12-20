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
| User's own wardrobe photos + inspiration uploads | Fixed 49-item wardrobe (Polyvore) | Same wardrobe for every tester, so results are comparable. Uploads are future work (`docs/FUTURE_WORK.md`) |
| FashionCLIP / VLM tags | Hand-labelled formality, warmth, colour | Labels have to be reliable for the study. **Validated:** FashionCLIP zero-shot agrees well with the hand labels: slot 98%, colour 76%, formality ρ=0.80, warmth ρ=0.76 (`analysis/fashionclip/summary.md`). So FashionCLIP could tag a user's own uploaded wardrobe automatically |
| Qwen LLM generates + revises looks | Free OpenRouter LLM writes the stylist's reactions; rules choose garments | Free small models hallucinated garments and scores when generating whole replies (3/8 faithful). Reaction + facts + critic gave 8/8 |
| Python rules + ranking, locks respected | Rule-based scoring/ranking (in the page) + Python critic on LLM output; locks respected | ✓ |
| Interactive builder: swap, steer, compare, save | ✓ plus style meter and rating | ✓ |
| (after the study, Dec) LLM understands free text | LLM → validated JSON intent → rules pick garments; study v2 (`?study=2`) | See "AI intent parsing" below |

### AI intent parsing (added after study 1)
**Problem.** In study 1, free text was keyword-matched to a handful of rule operations. Anything outside the keywords got "I didn't quite catch that", and some requests were simply wrong: "make it colder" matched `cold` and made the outfit *warmer*, and "warmer colours" was read as temperature.

**Assessment.** Letting the LLM pick garments was already ruled out (3/8 faithful). Letting it *expand the request into constraints* keeps the same guarantee. The LLM returns JSON: shifts on formality, warmth and boldness; preferred or avoided colours, colour temperature, styles, materials and patterns; weatherproof; which slots; and how many changes. Python drops anything outside the tag vocabulary, clamps the numbers, and removes contradictions (the same word preferred and avoided). The page's rules then rank real garments with those constraints, respecting locks. If the LLM is off, slow or invalid, the keyword matcher takes over, now with "colder" fixed. The facts line shows the expanded constraints (e.g. "Going more casual, retro, rugged and edgy: …"), so users can see how their words were interpreted. The cost is one extra LLM call per typed message.

**Tags added for it** (hand-labelled for all 109 items): `style` (classic, minimal, tailored, edgy, sporty, streetwear, preppy, romantic, boho, rugged, retro), `material`, `pattern`, `weatherproof`, `boldness` (0–2). Colour temperature is derived from the colour family.

**Observed failure modes of the free model**, handled in code: it picks a suggested reply almost every time (now only accepted if the user's words overlap with it); it over-fills the JSON (contradictions removed); it answers "lose the watch" with a swap (rewritten to remove); and it reads "how do I look" as a style change (rating questions skip the LLM).

**Study 2** (`?study=2`) is a clone of study 1 with intent parsing on. It allows a before/after comparison of the AI condition.

## Systems combined
1. **Generative AI:** a free LLM via OpenRouter (Nemotron 3.5 Lightning, falling back to Gemma 4) gives the stylist its voice. It writes a reaction to the user's message, followed by the facts from the rule system. A rule-based critic filters out hallucinated garments and scores; one retry, then the scripted line. (Report finding: when it rewrote whole replies, only 3/8 were faithful; with reaction + facts, 8/8.)
2. **Rule-based styling system:** every garment has hand-labelled formality (1–5), warmth (1–3) and colour family. It scores outfits against the occasion's target, picks garments for "more formal / casual / warmer / swap X / surprise me", and rates outfits out of 10. The style meter under the board shows these scores.
3. **Deterministic dialogue manager:** 5 scripted occasions, each with 5 turns of 2 suggested replies. In study 1, free text is keyword-matched to a reply or a rule operation, so conversations are reproducible and every tester gets the same garment logic. In study 2, free text goes through the LLM intent parser first (see above).
4. **Dataset:** 49 garments curated from Polyvore Outfits (product photos on a white background).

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
- Limitations: small sample, menswear-only wardrobe of 49 items, scripted dialogue, the LLM only rewrites replies
