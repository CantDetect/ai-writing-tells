"""Excess word frequencies, by Kobak et al.'s formula (Science Advances 2025), from a yearly count file.

For a target year Y and a word with frequency p (share of that year's abstracts containing it, with +1 smoothing as in the
paper), the expected frequency q extrapolates the word's trend before ChatGPT:

    q = f(B) + max(0, f(B) - f(B - 1)) * (Y - B)

The paper uses B = Y - 2 (so for 2024 the base is 2021-2022). For years after 2024 we keep B = 2022, the last year before
ChatGPT was released (30 November 2022), so 2025 and 2026 are compared with the same uncontaminated trend; for 2024 this is
exactly the paper's formula. Excess ratio r = p / q, excess gap delta = p - q.

A word counts as an excess word in year Y, as in the paper, if it is 4+ lowercase letters a-z, its frequency is at least 1e-4
in Y and in Y - 1, and

    log10(r) > log10(2) - (log10(p) + 4) * log10(2) / 4      or      delta > 0.01

usage: python excess.py <yearly-counts.csv.gz> <out dir> [annotations.csv]
"""

import csv, gzip, math, sys
from pathlib import Path

import numpy as np

LAST_BEFORE_CHATGPT = 2022


def load(path):
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    years = [int(y) for y in rows[0][1:]]
    words = np.array([row[0] for row in rows[1:-1]])
    counts = np.array([[int(v) for v in row[1:]] for row in rows[1:-1]], dtype=np.float64)
    totals = np.array([int(v) for v in rows[-1][1:]], dtype=np.float64)
    return years, words, counts, totals


def excess(years, words, freqs, target, cutoff=1e-4, base=None):
    """base: the last year of the trend; by default the paper's Y - 2, and 2022 for later years"""
    col = {y: i for i, y in enumerate(years)}
    if base is None:
        base = target - 2 if target <= 2024 else LAST_BEFORE_CHATGPT
    allowed = np.array([w.isascii() and w.isalpha() and w.islower() and len(w) >= 4 for w in words])
    subset = allowed & (freqs[:, col[target]] >= cutoff) & (freqs[:, col[target - 1]] >= cutoff)
    p = freqs[subset, col[target]]
    q = freqs[subset, col[base]] + np.maximum(0, freqs[subset, col[base]] - freqs[subset, col[base - 1]]) * (target - base)
    r = p / q
    d = p - q
    chosen = (np.log10(r) > math.log10(2) - (np.log10(p) + 4) * (math.log10(2) / 4)) | (d > 0.01)
    return words[subset], p, q, r, d, chosen


def main():
    counts_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    notes = {}
    if len(sys.argv) > 3:
        with open(sys.argv[3], encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                notes[row["word"]] = (row.get("type", ""), row.get("part_of_speech", ""))
    years, words, counts, totals = load(counts_path)
    freqs = (counts + 1) / (totals + 1)
    out.mkdir(parents=True, exist_ok=True)
    for target in [y for y in years if y >= 2013]:
        w, p, q, r, d, chosen = excess(years, words, freqs, target)
        order = np.argsort(-r[chosen])
        rows = [(w[chosen][i], p[chosen][i], q[chosen][i], r[chosen][i], d[chosen][i]) for i in order]
        style = sum(1 for row in rows if notes.get(row[0], ("",))[0] == "style")
        print(f"{target}: {len(rows):4} excess words ({style} annotated as style)")
        with open(out / f"excess-{target}.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["word", "frequency", "expected", "ratio", "gap", "type", "part_of_speech"])
            for word, pv, qv, rv, dv in rows:
                kind, pos = notes.get(word, ("", ""))
                writer.writerow([word, f"{pv:.6f}", f"{qv:.6f}", f"{rv:.2f}", f"{dv:.6f}", kind, pos])


if __name__ == "__main__":
    main()
