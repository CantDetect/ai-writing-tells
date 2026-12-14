"""From the yearly counts to the published tables: excess words of every year, and the lower bound on the share of
abstracts processed with an LLM.

Excess words (data/excess/excess-YYYY.csv): Kobak et al.'s criterion for each year from 2013, see excess.py. Each word
carries its style/content annotation: Kobak et al.'s own (sources/kobak2025/excess_words.csv, years up to 2024), or ours for
words that first became excess words in 2025 or 2026 (annotations/2025-2026.csv), following their guidelines.

Lower bound (data/lower-bound.csv): for a set of words, the share of a year's abstracts that contain at least one of them,
against the same projection as for a single word. Kobak et al. use two sets fixed on 2024: ten common style words chosen by
hand, and the 291 style words of 2024 with a frequency under 0.02; the bound is the mean of the two gaps (13.5% for 2024).
We apply the same two sets to every year from 2023, so the years are comparable; group-counts files from the `groups` step
add, for 2025 and 2026, the same construction from that year's own excess style words.

Placebo (data/placebo.csv, data/placebo/, data/lower-bound-placebo.csv): 2025 and 2026 are projected from 2022 over three and
four years, where the paper's years use two. The same criterion over windows of the same length that end before ChatGPT
shows how many excess words, and how many style words, the longer horizon flags with no LLM involved; the same projection of
the bound's word sets shows how far they drift.

usage: python analyze.py <yearly-counts.csv.gz> <group-counts.csv> <out dir> [more group-counts.csv ...]
"""

import csv, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from excess import LAST_BEFORE_CHATGPT, excess, load

ROOT = Path(__file__).resolve().parent.parent
KOBAK_NOTES = ROOT / "sources" / "kobak2025" / "excess_words.csv"
OUR_NOTES = ROOT / "annotations" / "2025-2026.csv"
PLACEBO_NOTES = ROOT / "annotations" / "placebo.csv"
# horizon (years from the trend's last year to the target) -> trend end years wholly before ChatGPT
PLACEBO = {3: range(2012, 2017), 4: range(2012, 2016)}


def notes():
    table = {}
    for path, source in [(KOBAK_NOTES, "kobak2025"), (OUR_NOTES, "this work"), (PLACEBO_NOTES, "this work")]:
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row.get("type") and row["word"] not in table:
                    table[row["word"]] = (row["type"], row.get("part_of_speech", ""), source)
    return table


def projection(f, years, target):
    col = {y: i for i, y in enumerate(years)}
    base = target - 2 if target <= 2024 else LAST_BEFORE_CHATGPT
    return f[col[base]] + max(0.0, f[col[base]] - f[col[base - 1]]) * (target - base)


def read_groups(path):
    with open(path, encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    years = [int(y) for y in rows[0][1:]]
    table = {row[0]: np.array([float(v) for v in row[1:]]) for row in rows[1:]}
    return years, table


def main():
    counts_path, groups_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    extra_groups = [Path(p) for p in sys.argv[4:]]
    years, words, counts, totals = load(counts_path)
    freqs = (counts + 1) / (totals + 1)
    note = notes()

    # excess words, every year
    (out / "excess").mkdir(parents=True, exist_ok=True)
    summary = []
    for target in [y for y in years if y >= 2013]:
        w, p, q, r, d, chosen = excess(years, words, freqs, target)
        order = np.argsort(-r[chosen])
        kinds = {"style": 0, "content": 0, "other": 0, "unannotated": 0}
        with open(out / "excess" / f"excess-{target}.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["word", "frequency", "expected", "ratio", "gap", "type", "part_of_speech", "annotated_by"])
            for i in order:
                word = str(w[chosen][i])
                kind, pos, source = note.get(word, ("", "", ""))
                # mixed annotations (content/style, style/content) count as other, as in the paper's 379 style words
                kinds[kind if kind in ("style", "content") else "other" if kind else "unannotated"] += 1
                writer.writerow([word, f"{p[chosen][i]:.6f}", f"{q[chosen][i]:.6f}", f"{r[chosen][i]:.2f}",
                                 f"{d[chosen][i]:.6f}", kind, pos, source])
        summary.append({"year": target, "abstracts": int(totals[years.index(target)]), "excess_words": int(chosen.sum()), **kinds})
    with open(out / "excess-summary.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    for row in summary:
        print(f"{row['year']}: {row['excess_words']:4} excess words, {row['style']:4} style, {row['content']:4} content, "
              f"{row['unannotated']:4} unannotated   ({row['abstracts']:,} abstracts)")

    # placebo: 2025 is read against 2022 over three years and 2026 over four, where the paper's years use two. The same
    # criterion over three- and four-year windows that end before ChatGPT shows how many words, and how many style
    # words, a longer horizon flags with no LLM involved.
    (out / "placebo").mkdir(parents=True, exist_ok=True)
    placebo = []
    for horizon, bases in PLACEBO.items():
        for base in list(bases) + [LAST_BEFORE_CHATGPT]:
            target = base + horizon
            if target not in years:
                continue
            w, p, q, r, d, chosen = excess(years, words, freqs, target, base=base)
            kinds = {"style": 0, "content": 0, "other": 0, "unannotated": 0}
            listed = [str(x) for x in w[chosen]]
            for word in listed:
                kind = note.get(word, ("",))[0]
                kinds[kind if kind in ("style", "content") else "other" if kind else "unannotated"] += 1
            if base < LAST_BEFORE_CHATGPT:
                with open(out / "placebo" / f"excess-{base}-{target}.csv", "w", encoding="utf-8", newline="") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(["word", "frequency", "expected", "ratio", "gap", "type", "part_of_speech", "annotated_by"])
                    for i in np.argsort(-r[chosen]):
                        word = str(w[chosen][i])
                        kind, pos, source = note.get(word, ("", "", ""))
                        writer.writerow([word, f"{p[chosen][i]:.6f}", f"{q[chosen][i]:.6f}", f"{r[chosen][i]:.2f}",
                                         f"{d[chosen][i]:.6f}", kind, pos, source])
            placebo.append({"horizon": horizon, "trend_until": base, "year": target,
                            "window": "before ChatGPT" if target <= LAST_BEFORE_CHATGPT else "after ChatGPT",
                            "excess_words": int(chosen.sum()), **kinds})
    with open(out / "placebo.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(placebo[0]))
        writer.writeheader()
        writer.writerows(placebo)
    for row in placebo:
        print(f"placebo h{row['horizon']} {row['trend_until']}->{row['year']}: {row['excess_words']:4} excess, "
              f"{row['style']:4} style, {row['unannotated']:4} unannotated ({row['window']})")

    # lower bound
    rows = []
    for path in [groups_path] + extra_groups:
        gyears, groups = read_groups(path)
        total = groups.pop("total")
        for name, values in groups.items():
            f = (values + 1) / (total + 1)
            for target in [y for y in gyears if y >= 2023]:
                if target - 2 not in gyears or LAST_BEFORE_CHATGPT - 1 not in gyears:
                    continue
                q = projection(f, gyears, target)
                rows.append({"year": target, "set": name, "abstracts": int(total[gyears.index(target)]),
                             "observed": round(float(f[gyears.index(target)]), 5), "expected": round(float(q), 5),
                             "gap": round(float(f[gyears.index(target)] - q), 5)})
    by = {(r["year"], r["set"]): r["gap"] for r in rows}
    for target in sorted({r["year"] for r in rows}):
        if (target, "kobak_common") in by and (target, "kobak_rare") in by:
            gap = (by[(target, "kobak_common")] + by[(target, "kobak_rare")]) / 2
            rows.append({"year": target, "set": "bound_2024_sets", "abstracts": "", "observed": "", "expected": "", "gap": round(gap, 5)})
        if (target, f"rare_{target}") in by:
            rows.append({"year": target, "set": f"bound_own_{target}", "abstracts": "", "observed": "", "expected": "",
                         "gap": round(by[(target, f"rare_{target}")], 5)})
    with open(out / "lower-bound.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["year", "set", "abstracts", "observed", "expected", "gap"])
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        if r["set"].startswith("bound") or r["set"] in ("kobak_common", "kobak_rare"):
            print(f"{r['year']} {r['set']:18} gap {r['gap']:.4f}")

    # placebo for the bound: the same projection of the same word sets over two to four years, for years before ChatGPT.
    # Its misses show how far the sets drift with no LLM involved
    gyears, groups = read_groups(groups_path)
    total = groups.pop("total")
    col = {y: i for i, y in enumerate(gyears)}
    placebo_rows = []
    for name in ("kobak_common", "kobak_rare", "tier_a"):
        f = (groups[name] + 1) / (total + 1)
        for horizon in (2, 3, 4):
            for target in range(gyears[0] + 1 + horizon, LAST_BEFORE_CHATGPT + 1):
                base = target - horizon
                q = f[col[base]] + max(0.0, f[col[base]] - f[col[base - 1]]) * horizon
                placebo_rows.append({"set": name, "horizon": horizon, "trend_until": base, "year": target,
                                     "observed": round(float(f[col[target]]), 5), "expected": round(float(q), 5),
                                     "gap": round(float(f[col[target]] - q), 5)})
    with open(out / "lower-bound-placebo.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(placebo_rows[0]))
        writer.writeheader()
        writer.writerows(placebo_rows)
    worst = max(abs(r["gap"]) for r in placebo_rows)
    print(f"placebo for the bound: largest miss before ChatGPT {worst:.4f} over {len(placebo_rows)} set-years")


if __name__ == "__main__":
    main()
