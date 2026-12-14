"""Write scripts/groups.json: the word sets counted per abstract by count_pubmed.py, all taken from published work.

- kobak_style: Kobak et al.'s 2024 excess words labelled "style", from their own published counts and labels
  (sources/kobak2025/): 379 words, as in the paper.
- kobak_rare: those of them with a 2024 frequency under 0.02: 291 words, as in the paper.
- kobak_common: the paper's ten common words, chosen by hand by its authors.
- tier_a: every form of the lemmas that at least two published studies name (sources/literature.json; Kobak et al.
  counts when a form is in kobak_style).

usage: python kobak_sets.py <sources/literature.json> <out groups.json>
"""

import csv, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from excess import excess, load

KOBAK = Path(__file__).resolve().parent.parent / "sources" / "kobak2025"
COMMON = ["across", "additionally", "comprehensive", "crucial", "enhancing", "exhibited", "insights", "notably",
          "particularly", "within"]


def kobak_style_2024():
    years, words, counts, totals = load(KOBAK / "yearly-counts.csv.gz")
    freqs = (counts + 1) / (totals + 1)
    labels = {r["word"]: r["type"] for r in csv.DictReader(open(KOBAK / "excess_words.csv", encoding="utf-8"))}
    w, p, q, r, d, chosen = excess(years, words, freqs, 2024)
    style = {str(word): float(pv) for word, pv in zip(w[chosen], p[chosen]) if labels.get(str(word)) == "style"}
    return style


def tier_a(lit, style):
    forms = []
    for lemma, members in lit["lemmas"].items():
        studies = {s for s, named in lit["named"].items() if set(named) & set(members)}
        if style.keys() & set(members):
            studies.add("kobak2025")
        if len(studies) >= 2:
            forms.extend(members)
    return sorted(set(forms))


def main():
    lit = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = Path(sys.argv[2])
    style = kobak_style_2024()
    groups = {
        "kobak_common": COMMON,
        "kobak_rare": sorted(w for w, p in style.items() if p < 0.02),
        "kobak_style": sorted(style),
        "tier_a": tier_a(lit, style),
    }
    out.write_text(json.dumps(groups, indent=1) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in groups.items()})


if __name__ == "__main__":
    main()
