"""Analyse the StyleLoop user study.

Usage: python analysis/analyze_results.py [analysis/responses.csv]
Needs: pandas, scipy, matplotlib.
Expects the Google Form CSV export (see docs/STUDY.md). The columns are found by keyword,
so small wording changes in the form are fine. Writes figures and a summary to analysis/out/.
"""

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import wilcoxon

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
FACTORS = {  # factor -> keyword in the question text
    "Exploration": "explore many", "Enjoyment": "enjoyed", "Expressiveness": "very creative",
    "Immersion": "absorbed", "Worth effort": "worth the effort", "Ownership": "feels like", "Control": "in control",
}


def factor_columns(df, factor, keyword):
    cols = [c for c in df.columns if re.search(keyword, c, re.I)]
    # Google Forms keeps question order: first match = AI section, second = solo section.
    return (cols[0], cols[1]) if len(cols) >= 2 else (None, None)


def parse_code(code):
    tasks = {}
    for part in str(code).split("|"):
        fields = part.strip().split(":")
        if len(fields) < 10:
            continue
        cond, scene, secs, chat, manual, shuffle, locks, saves, rate = fields[:9]
        tasks[cond] = {"scene": scene, "secs": int(secs.rstrip("s")), "chat": int(chat[1:]), "manual": int(manual[1:]),
                       "shuffle": int(shuffle[1:]), "locks": int(locks[1:]), "saves": int(saves[2:]), "rate": int(rate[1:])}
        # study v2 (?study=2) codes start with "v2 |" and add ai<n>:fb<n> (LLM-parsed turns, keyword fallbacks)
        for extra in fields[10:]:
            if extra[:2] in ("ai", "fb") and extra[2:].isdigit():
                tasks[cond][extra[:2]] = int(extra[2:])
    return tasks


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "responses.csv"
    df = pd.read_csv(path)
    OUT.mkdir(exist_ok=True)
    lines = [f"n = {len(df)}"]

    rows = []
    for factor, kw in FACTORS.items():
        ai_col, solo_col = factor_columns(df, factor, kw)
        if not ai_col:
            continue
        num = lambda s: s.astype(str).str.extract(r"(\d+)")[0].astype(float)
        ai, solo = num(df[ai_col]), num(df[solo_col])
        try:
            p = wilcoxon(ai, solo).pvalue
        except ValueError:
            p = float("nan")
        rows.append((factor, ai.mean(), ai.std(), solo.mean(), solo.std(), p))
        lines.append(f"{factor:14s} AI {ai.mean():.2f}±{ai.std():.2f}  solo {solo.mean():.2f}±{solo.std():.2f}  Wilcoxon p={p:.3f}")
    res = pd.DataFrame(rows, columns=["factor", "ai_mean", "ai_sd", "solo_mean", "solo_sd", "p"])
    res.to_csv(OUT / "csi_summary.csv", index=False)

    if len(res):
        x = range(len(res))
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.bar([i - 0.2 for i in x], res.ai_mean, 0.4, yerr=res.ai_sd, label="With AI stylist", color="#d4829e", capsize=3)
        ax.bar([i + 0.2 for i in x], res.solo_mean, 0.4, yerr=res.solo_sd, label="On your own", color="#625c6d", capsize=3)
        ax.set_xticks(list(x), res.factor, rotation=20)
        ax.set_ylim(1, 7.5)
        ax.set_ylabel("Agreement (1–7)")
        ax.legend()
        ax.set_title(f"Creativity support, within-subjects (n={len(df)})")
        fig.tight_layout()
        fig.savefig(OUT / "csi_bars.png", dpi=200)

    code_col = next((c for c in df.columns if "code" in c.lower()), None)
    if code_col:
        logs = [parse_code(c) for c in df[code_col]]
        for cond in ("ai", "solo"):
            t = pd.DataFrame([l[cond] for l in logs if cond in l])
            if len(t):
                lines.append(f"log {cond}: " + ", ".join(f"{k} {t[k].mean():.1f}" for k in ("secs", "chat", "manual", "shuffle", "locks", "rate")))

    pref_col = next((c for c in df.columns if "prefer" in c.lower()), None)
    if pref_col:
        lines.append("preference: " + df[pref_col].value_counts().to_dict().__repr__())

    (OUT / "summary.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
