"""Build data/words.json: every word with its evidence tier, the studies that name it, and its PubMed trend.

Tiers (METHODOLOGY.md):
  A  the word (any of its forms) is named by at least two independent studies: Kobak et al. 2025 (its 2024 excess words),
     Liang et al. 2024, Juzek & Ward 2025, Yakura et al. 2024.
  B  one source only: one of Kobak et al.'s 2024 excess style words (as published), or a style word that this repository's
     own counts find in excess (source "thiswork": Kobak et al.'s method on 2023-2026; not an independent study, so it
     never counts toward tier A).

A form is marked by default when its lemma is tier A and, at its peak (2023 onward), the form appeared in PubMed abstracts at
least twice as often as the pre-ChatGPT trend predicted (excess ratio >= 2). Everything else is marked only on request.

usage: python build.py <yearly-counts.csv.gz> <kobak annotations.csv> <literature.json> <out dir> [new annotations.csv]
"""

import csv, json, sys
from datetime import date
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from excess import LAST_BEFORE_CHATGPT, excess, load

DEFAULT_RATIO = 2.0
GROUPS = Path(__file__).resolve().parent / "groups.json"
REPO = "https://github.com/CantDetect/ai-writing-tells"
THIS_WORK = {
    "cite": "CantDetect (2026). AI writing tells: an evidence-graded list, and PubMed excess vocabulary 2010-2026 "
            "[Data set]. " + REPO,
    "url": REPO,
    "corpus": "PubMed 2026 baseline and update files to 13 December 2026: 18.1 million English abstracts, 2010-2026",
    "method": "Kobak et al.'s excess-vocabulary method, re-run; 2025 and 2026 against the 2021-2022 trend",
    "independent_of": [],
    "note": "a re-run of Kobak et al.'s method, not an independent study; it never counts toward tier A",
}


def main():
    counts_path, notes_path, lit_path, out = map(Path, sys.argv[1:5])
    extra = Path(sys.argv[5]) if len(sys.argv) > 5 else None
    lit = json.loads(lit_path.read_text(encoding="utf-8"))
    years, words, counts, totals = load(counts_path)
    freqs = (counts + 1) / (totals + 1)
    row = {w: i for i, w in enumerate(words)}
    col = {y: i for i, y in enumerate(years)}

    notes = {}
    for path in [notes_path] + ([extra] if extra else []):
        with open(path, encoding="utf-8") as handle:
            for r in csv.DictReader(handle):
                if r.get("type"):
                    notes[r["word"]] = r["type"]

    # excess ratio of every form in every year from 2023, and the excess words of each year
    ratio = {}
    excess_style = {}
    for target in [y for y in years if y >= 2023]:
        w, p, q, r, d, chosen = excess(years, words, freqs, target)
        for word, value in zip(w, r):
            ratio.setdefault(word, {})[target] = float(value)
        excess_style[target] = {word for word in w[chosen] if notes.get(word) == "style"}
    # Kobak et al. name the 2024 excess style words of their own published counts and labels (scripts/kobak_sets.py)
    kobak_2024 = set(json.loads(GROUPS.read_text(encoding="utf-8"))["kobak_style"])

    # the listed words' own forms get a ratio even below the 1e-4 frequency cut-off of the excess-word search, as long as at
    # least 50 abstracts in the year contain them (fewer is noise)
    for lemma, forms in lit["lemmas"].items():
        for form in forms:
            i = row.get(form)
            if i is None:
                continue
            for target in [y for y in years if y >= 2023]:
                if counts[i, col[target]] < 50 or target in ratio.get(form, {}):
                    continue
                base = target - 2 if target <= 2024 else LAST_BEFORE_CHATGPT
                q = freqs[i, col[base]] + max(0.0, freqs[i, col[base]] - freqs[i, col[base - 1]]) * (target - base)
                ratio.setdefault(form, {})[target] = float(freqs[i, col[target]] / q)

    def trend(form):
        i = row.get(form)
        return None if i is None else [round(float(v), 7) for v in freqs[i]]

    def peak(form):
        values = ratio.get(form, {})
        return max(values.values()) if values else None

    named = {study: set(forms) for study, forms in lit["named"].items()}
    entries = []
    seen = set()
    for lemma, forms in lit["lemmas"].items():
        studies = [s for s, names in named.items() if names & set(forms)]
        if kobak_2024 & set(forms):
            studies.insert(0, "kobak2025")
        tier = "A" if len(studies) >= 2 else "B"
        entries.append({
            "lemma": lemma,
            "tier": tier,
            "studies": studies,
            "forms": [
                {
                    "form": form,
                    "marked": tier == "A" and (peak(form) or 0) >= DEFAULT_RATIO,
                    "peak_ratio": None if peak(form) is None else round(peak(form), 2),
                    "ratio": {str(y): round(v, 2) for y, v in sorted(ratio.get(form, {}).items())},
                    "frequency": trend(form),
                }
                for form in forms
            ],
        })
        seen |= set(forms)
    # tier B, one entry a form: Kobak et al.'s 2024 excess style words, then the style words this repository's counts find
    # in excess from 2023 on (first year in excess)
    def single(form, source, first):
        values = ratio.get(form, {})
        entries.append({
            "lemma": form,
            "tier": "B",
            "studies": [source],
            "first_excess": first,
            "forms": [{"form": form, "marked": False, "peak_ratio": None if not values else round(max(values.values()), 2),
                       "ratio": {str(y): round(v, 2) for y, v in sorted(values.items())}, "frequency": trend(form)}],
        })
        seen.add(form)

    for form in sorted(kobak_2024 - seen):
        single(form, "kobak2025", 2024)
    for target, styled in sorted(excess_style.items()):
        for form in sorted(styled - seen):
            single(form, "thiswork", target)

    out.mkdir(parents=True, exist_ok=True)
    data = {
        "name": "ai-writing-tells",
        "built": date.today().isoformat(),
        "corpus": {
            "name": "PubMed, English abstracts",
            "years": years,
            "abstracts": [int(t) for t in totals],
            "baseline_years": [LAST_BEFORE_CHATGPT - 1, LAST_BEFORE_CHATGPT],
        },
        "rule": {"default_mark": f"tier A and peak excess ratio >= {DEFAULT_RATIO}"},
        "studies": {**lit["studies"], "thiswork": THIS_WORK},
        "words": entries,
    }
    (out / "words.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # the same, flat: one row per form
    with open(out / "words.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["form", "lemma", "tier", "studies", "marked_by_default", "peak_ratio", "peak_year"]
                        + [f"share_{y}" for y in years])
        for e in entries:
            for f in e["forms"]:
                if f["frequency"] is None:
                    continue
                peak_year = max(f["ratio"], key=lambda y: f["ratio"][y]) if f["ratio"] else ""
                writer.writerow([f["form"], e["lemma"], e["tier"], " ".join(e["studies"]), int(f["marked"]),
                                 f["peak_ratio"] if f["peak_ratio"] is not None else "", peak_year]
                                + [f"{v:.7f}" for v in f["frequency"]])
    cited = {s for p in list(lit["patterns"].values()) + list(lit["not_supported"].values()) for s in p["studies"]}
    patterns = {"studies": {k: v for k, v in lit["studies"].items() if k in cited},
                "patterns": lit["patterns"], "not_supported": lit["not_supported"]}
    (out / "patterns.json").write_text(json.dumps(patterns, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    a = [e for e in entries if e["tier"] == "A"]
    marked = [f["form"] for e in a for f in e["forms"] if f["marked"]]
    print(f"tier A lemmas: {len(a)}; forms marked by default: {len(marked)}; tier B entries: {len(entries) - len(a)}")
    print("tier A:", ", ".join(f"{e['lemma']}({len(e['studies'])})" for e in a))
    print("not A:", ", ".join(e["lemma"] for e in entries if e["tier"] == "B" and "first_excess" not in e))
    print("marked:", ", ".join(marked))


if __name__ == "__main__":
    main()
