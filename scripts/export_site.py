"""Write the compact copy of data/words.json that cantdetect.com's AI Word Checker loads (src/lib/tells/data.json there).

usage: python export_site.py <data/words.json> <sources/literature.json> <out data.json>
"""
import json, re, sys

RARE = 0.02  # Kobak et al.'s cut between rare and common style words

sys.stdout.reconfigure(encoding="utf-8")

words, lit, out = sys.argv[1:4]
data = json.load(open(words, encoding="utf-8"))
lit = json.load(open(lit, encoding="utf-8"))


def label(cite: str) -> str:
    """'Kobak et al. 2025' / 'Juzek & Ward 2025' from an APA-style citation"""
    authors, year = cite.split(" (", 1)[0], re.search(r"\((\d{4})\)", cite).group(1)
    names = [part.strip() for part in re.split(r",\s*(?:&\s*)?|\s*&\s*", authors) if part.strip() and not re.fullmatch(r"(?:[A-Z]\.\s*-?)+[A-Z]?\.?|et al\.", part.strip())]
    if len(names) == 1:
        return f"{names[0]} {year}"
    if len(names) == 2 and "&" in authors and authors.count(",") <= 3:
        return f"{names[0]} & {names[1]} {year}"
    return f"{names[0]} et al. {year}"


# the studies a word or a matched pattern cites; the site has no use for the others
cited = {s for e in data["words"] for s in e["studies"]} | {s for p in lit["patterns"].values() if p.get("matcher") for s in p["studies"]}
studies = {key: {"label": label(s["cite"]), "url": s["url"]} for key, s in data["studies"].items() if key in cited}
lemmas, forms = [], {}
for entry in data["words"]:
    index = len(lemmas)
    lemmas.append({"lemma": entry["lemma"], "tier": entry["tier"], "studies": entry["studies"]})
    for f in entry["forms"]:
        if f["frequency"] is None:
            continue
        peak_year = max(f["ratio"], key=lambda y: f["ratio"][y]) if f["ratio"] else 0
        # a single-source word goes to the site only if it at least doubled at its peak and stayed a rare word there (under
        # 2% of abstracts, Kobak et al.'s line between their rare and common style words): the excess-word search also
        # picks very common words ("across", "findings", "remain"), and marking those would mark every sentence
        if entry["tier"] == "B":
            share = f["frequency"][data["corpus"]["years"].index(int(peak_year))] if peak_year else 1
            if (f["peak_ratio"] or 0) < 2 or share >= RARE:
                continue
        forms[f["form"]] = [index, 1 if f["marked"] else 0, f["peak_ratio"] or 0, int(peak_year), [round(v * 1e6) for v in f["frequency"]]]
used = sorted({v[0] for v in forms.values()})
renumber = {old: new for new, old in enumerate(used)}
lemmas = [lemmas[i] for i in used]
forms = {k: [renumber[v[0]], *v[1:]] for k, v in forms.items()}
site = {
    "version": data.get("version", data["built"]),
    "years": data["corpus"]["years"],
    "baseline": data["corpus"]["baseline_years"][-1],
    "studies": studies,
    "lemmas": lemmas,
    "forms": forms,
    # only the patterns the matcher finds (src/match.ts); the rest are described in data/patterns.json
    "patterns": {key: {"tier": p["tier"], "studies": p["studies"], "ratio": p["ratio"]} for key, p in lit["patterns"].items() if p.get("matcher")},
}
with open(out, "w", encoding="utf-8") as handle:
    json.dump(site, handle, ensure_ascii=False, separators=(",", ":"))
print(f"{len(lemmas)} lemmas, {len(forms)} forms -> {out}")
print({k: v["label"] for k, v in studies.items()})
