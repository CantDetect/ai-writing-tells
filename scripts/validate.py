"""Check our counts against Kobak et al.'s published ones (2010-2024), and print the comparison for METHODOLOGY.md.

Their counts come from the PubMed 2025 baseline alone; ours from the 2026 baseline plus a year of update files, so later
years hold more records in ours (late indexing), and some records were revised or deleted in between. Frequencies, the
2024 excess words and the 2024 lower bound should still agree closely; this script measures how closely.

usage: python validate.py <our yearly-counts.csv.gz> <our group-counts.csv> <out json>
"""

import csv, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import projection, read_groups
from excess import excess, load

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
THEIRS = ROOT / "sources" / "kobak2025" / "yearly-counts.csv.gz"
PAPER = {"excess_2024": 454, "style_2024": 379, "gap_common_2024": 0.134, "gap_rare_2024": 0.136, "bound_2024": 0.135}


def main():
    ours_path, groups_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    ty, tw, tc, tt = load(THEIRS)
    oy, ow, oc, ot = load(ours_path)
    shared_years = [y for y in ty if y in oy]
    report = {"years": shared_years}

    # abstracts per year
    report["abstracts"] = {str(y): {"kobak": int(tt[ty.index(y)]), "ours": int(ot[oy.index(y)])} for y in shared_years}

    # word frequencies in 2024, for words at least one abstract in a thousand contains
    tf = (tc + 1) / (tt + 1)
    of = (oc + 1) / (ot + 1)
    oi = {w: i for i, w in enumerate(ow)}
    rows = []
    for i, w in enumerate(tw):
        j = oi.get(w)
        if j is not None:
            rows.append((tf[i, ty.index(2024)], of[j, oy.index(2024)], tf[i, ty.index(2022)], of[j, oy.index(2022)]))
    arr = np.array(rows)
    for col, year in [(0, 2024), (2, 2022)]:
        common = arr[:, col] >= 1e-3
        rel = np.abs(arr[common, col + 1] / arr[common, col] - 1)
        report[f"frequency_{year}"] = {
            "words_compared": int(common.sum()),
            "pearson_log": round(float(np.corrcoef(np.log(arr[common, col]), np.log(arr[common, col + 1]))[0, 1]), 5),
            "median_relative_difference": round(float(np.median(rel)), 4),
            "p95_relative_difference": round(float(np.percentile(rel, 95)), 4),
        }

    # the 2024 excess words
    notes = {}
    with open(ROOT / "sources" / "kobak2025" / "excess_words.csv", encoding="utf-8") as handle:
        for r in csv.DictReader(handle):
            notes[r["word"]] = r["type"]
    w1, p1, q1, r1, d1, c1 = excess(ty, tw, tf, 2024)
    w2, p2, q2, r2, d2, c2 = excess(oy, ow, of, 2024)
    theirs, ours = set(w1[c1]), set(w2[c2])
    report["excess_2024"] = {
        "kobak_recomputed": len(theirs), "ours": len(ours), "both": len(theirs & ours),
        "only_kobak": sorted(theirs - ours), "only_ours": sorted(ours - theirs),
        "style_ours_among_kobak_style": sum(1 for w in ours if notes.get(w) == "style"),
        "paper": PAPER["excess_2024"],
    }
    ratio1 = dict(zip(w1, r1))
    ratio2 = dict(zip(w2, r2))
    report["ratio_2024"] = {w: {"kobak": round(float(ratio1[w]), 2), "ours": round(float(ratio2.get(w, float("nan"))), 2)}
                            for w in ["delves", "underscores", "showcasing", "meticulously", "intricate", "notably", "crucial"]
                            if w in ratio1}

    # the 2024 lower bound
    gyears, groups = read_groups(groups_path)
    total = groups["total"]
    gaps = {}
    for name in ("kobak_common", "kobak_rare"):
        f = (groups[name] + 1) / (total + 1)
        gaps[name] = float(f[gyears.index(2024)] - projection(f, gyears, 2024))
    report["bound_2024"] = {"common": round(gaps["kobak_common"], 4), "rare": round(gaps["kobak_rare"], 4),
                            "mean": round((gaps["kobak_common"] + gaps["kobak_rare"]) / 2, 4),
                            "paper": {"common": PAPER["gap_common_2024"], "rare": PAPER["gap_rare_2024"], "mean": PAPER["bound_2024"]}}

    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("abstracts",)}, ensure_ascii=False, indent=1)[:4000])
    print("abstracts:", ", ".join(f"{y} {v['kobak']:,}/{v['ours']:,}" for y, v in report["abstracts"].items()))


if __name__ == "__main__":
    main()
