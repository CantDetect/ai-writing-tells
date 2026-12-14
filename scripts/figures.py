"""The figures in README.md, drawn from the published tables (SVG, text kept as text).

  figures/words.svg         share of abstracts containing each word, 2010-2026, with the pre-ChatGPT projection
  figures/excess-words.svg  excess words per year, by annotation (style, content, other)
  figures/lower-bound.svg   lower bound on the share of abstracts processed with an LLM, per year
  figures/new-tells.svg     the style words with the highest excess ratio in the last year, against 2024

usage: python figures.py <yearly-counts.csv.gz> <data dir> <figures dir> <word,word,...>
"""

import csv, sys
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from excess import LAST_BEFORE_CHATGPT, load

INK, MUTE, LINE, SIGNAL = "#0A0A0A", "#6F6F6B", "#E6E6E6", "#EB5140"
plt.rcParams.update({
    "svg.fonttype": "none",
    "svg.hashsalt": "ai-writing-tells",
    "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 9,
    "axes.edgecolor": MUTE,
    "axes.labelcolor": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.6,
    "xtick.color": MUTE,
    "ytick.color": MUTE,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "text.color": INK,
    "figure.dpi": 100,
})


def projection_line(f, years, target):
    col = {y: i for i, y in enumerate(years)}
    base = LAST_BEFORE_CHATGPT
    slope = max(0.0, f[col[base]] - f[col[base - 1]])
    xs = list(range(base, target + 1))
    return xs, [f[col[base]] + slope * (x - base) for x in xs]


def words_figure(years, words, freqs, chosen, path):
    row = {w: i for i, w in enumerate(words)}
    chosen = [w for w in chosen if w in row]
    cols = 4
    rows = (len(chosen) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(7.2, 1.75 * rows), sharex=True, layout="constrained")
    for ax, word in zip(np.ravel(axes), chosen):
        f = freqs[row[word]] * 100
        xs, ys = projection_line(f, years, years[-1])
        ax.fill_between(xs, ys, f[years.index(xs[0]):], where=np.array(f[years.index(xs[0]):]) > np.array(ys),
                        color=SIGNAL, alpha=0.16, linewidth=0, interpolate=True)
        ax.plot(xs, ys, color=MUTE, linewidth=0.9, linestyle=(0, (3, 2)))
        ax.plot(years, f, color=INK, linewidth=1.3, marker="o", markersize=2.2)
        ax.set_title(word, loc="left", fontsize=9.5, fontweight="medium", pad=3)
        ax.set_ylim(bottom=0)
        ax.set_xticks([2010, 2018, 2026])
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}%"))
        ax.tick_params(labelsize=7.5, length=2.5)
    for ax in np.ravel(axes)[len(chosen):]:
        ax.set_visible(False)
    fig.savefig(path)
    plt.close(fig)


def excess_figure(summary, path):
    years = [int(r["year"]) for r in summary]
    style = np.array([int(r["style"]) for r in summary])
    content = np.array([int(r["content"]) for r in summary])
    other = np.array([int(r["other"]) + int(r["unannotated"]) for r in summary])
    fig, ax = plt.subplots(figsize=(7.2, 2.6), layout="constrained")
    ax.bar(years, content, color=MUTE, width=0.72, label="content words")
    ax.bar(years, style, bottom=content, color=SIGNAL, width=0.72, label="style words")
    ax.bar(years, other, bottom=content + style, color=LINE, width=0.72, label="mixed or other")
    for x, total in zip(years, content + style + other):
        ax.text(x, total + 6, str(total), ha="center", va="bottom", fontsize=7.5, color=INK)
    ax.set_xticks(years)
    ax.tick_params(axis="x", labelsize=7.5, length=0)
    ax.set_ylabel("excess words")
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def bound_figure(bounds, path):
    fixed = sorted((int(r["year"]), float(r["gap"])) for r in bounds if r["set"] == "bound_2024_sets")
    own = sorted((int(r["year"]), float(r["gap"])) for r in bounds if r["set"].startswith("bound_own_"))
    fig, ax = plt.subplots(figsize=(7.2, 2.4), layout="constrained")
    ax.plot([x for x, _ in fixed], [y * 100 for _, y in fixed], color=INK, marker="o", markersize=4, linewidth=1.4,
            label="Kobak et al.'s 2024 word sets, applied to every year")
    for x, y in fixed:
        ax.text(x, y * 100 + 0.8, f"{y * 100:.1f}%", ha="center", fontsize=8)
    if own:
        ax.plot([x for x, _ in own], [y * 100 for _, y in own], color=SIGNAL, marker="o", markersize=4, linewidth=1.2,
                linestyle="--", label="that year's own excess style words (the set fills up after 2024; METHODOLOGY.md §3)")
        near = dict(fixed)
        for x, y in own:  # where the two lines nearly meet, the text gives both figures; labelling both would overlap
            if x not in near or abs(near[x] - y) > 0.02:
                ax.text(x, y * 100 - 0.9, f"{y * 100:.1f}%", ha="center", va="top", fontsize=8, color=SIGNAL)
    ax.set_xticks(sorted({x for x, _ in fixed + own}))
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}%"))
    ax.set_ylabel("lower bound")
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def new_tells_figure(data, last, path, n=24):
    with open(data / "excess" / f"excess-{last}.csv", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r["type"] == "style"]
    with open(data / "excess" / "excess-2024.csv", encoding="utf-8") as handle:
        before = {r["word"] for r in csv.DictReader(handle)}
    rows = sorted(rows, key=lambda r: -float(r["ratio"]))[:n][::-1]
    fig, ax = plt.subplots(figsize=(7.2, 0.19 * n + 0.6), layout="constrained")
    for i, r in enumerate(rows):
        new = r["word"] not in before
        ax.plot([1, float(r["ratio"])], [i, i], color=LINE, linewidth=1)
        ax.plot(float(r["ratio"]), i, "o", color=SIGNAL if new else INK, markersize=4)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r["word"] for r in rows], fontsize=8)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}×"))
    ax.set_xlabel(f"{last}: observed frequency ÷ the 2021–2022 projection (coral: not an excess word in 2024)")
    ax.tick_params(axis="y", length=0)
    fig.savefig(path)
    plt.close(fig)


def main():
    counts_path, data, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    chosen = sys.argv[4].split(",")
    out.mkdir(parents=True, exist_ok=True)
    years, words, counts, totals = load(counts_path)
    freqs = (counts + 1) / (totals + 1)
    words_figure(years, list(words), freqs, chosen, out / "words.svg")
    with open(data / "excess-summary.csv", encoding="utf-8") as handle:
        excess_figure(list(csv.DictReader(handle)), out / "excess-words.svg")
    bounds_path = data / "lower-bound.csv"
    if bounds_path.exists():
        with open(bounds_path, encoding="utf-8") as handle:
            bound_figure(list(csv.DictReader(handle)), out / "lower-bound.svg")
    new_tells_figure(data, years[-1], out / "new-tells.svg")
    print("figures in", out)


if __name__ == "__main__":
    main()
