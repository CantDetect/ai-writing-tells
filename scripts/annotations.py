"""Compile the hand labels in annotations/ into the label tables.

- labels-0*.txt -> 2025-2026.csv: every excess word of 2024, 2025 and 2026 (data/excess/) that Kobak et al. did not label.
- labels-placebo.txt -> placebo.csv: every excess word of the placebo windows before ChatGPT (data/placebo/) that has no
  label from Kobak et al. or from 2025-2026.csv.

Each of those words gets exactly one label. The label files list words by label and part of speech, one group per line:

    s/v: reframes redefines ...        style verb
    m/n: workflow ...                  content/style noun (a word used both ways)
    c/a: agentic ...                   content adjective
    o: methodsthis ...                 other (formatting tokens, non-English words)
    ! word: comment                    why a call was made, where it is not obvious

A word listed nowhere is a content noun: names, abbreviations, drugs, diseases, genes, methods and other technical
terms, which are most of the list. Every word was read; the default only saves writing the most common label out.

usage: python annotations.py <data dir> <annotations dir>
"""

import csv, sys
from pathlib import Path

TYPES = {"s": "style", "c": "content", "m": "content/style", "o": "other"}
POS = {"v": "verb", "a": "adjective", "r": "adverb", "n": "noun", "p": "preposition", "": ""}
FUNCTION = {"although": "conjunction", "though": "conjunction", "whether": "conjunction", "while": "conjunction",
            "such": "determiner"}


def words_in(paths, skip):
    words = set()
    for path in paths:
        for row in csv.DictReader(open(path, encoding="utf-8")):
            if row["word"] not in skip:
                words.add(row["word"])
    return words


def compile_labels(files, wanted, out):
    labels, comments, problems = {}, {}, []
    for path in files:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("!"):
                word, _, text = line[1:].partition(":")
                comments[word.strip()] = text.strip()
                continue
            head, _, rest = line.partition(":")
            kind, _, pos = head.strip().partition("/")
            if kind not in TYPES or pos not in POS:
                problems.append(f"{path.name}: unknown label {head!r}")
                continue
            for word in rest.split():
                label = (TYPES[kind], FUNCTION.get(word, POS[pos]))
                if word in labels and labels[word] != label:
                    problems.append(f"{word}: labelled {labels[word]} and {label}")
                labels[word] = label
    for word in sorted(set(labels) - wanted):
        problems.append(f"{word}: labelled but not in the list for {out.name}")
    for word in sorted(set(comments) - wanted):
        problems.append(f"{word}: comment for a word not in the list for {out.name}")
    if problems:
        raise SystemExit("\n".join(problems))
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["word", "type", "part_of_speech", "comment"])
        for word in sorted(wanted):
            kind, pos = labels.get(word, ("content", "noun"))
            writer.writerow([word, kind, pos, comments.get(word, "")])
    counts = {}
    for word in wanted:
        kind = labels.get(word, ("content",))[0]
        counts[kind] = counts.get(kind, 0) + 1
    print(f"{out}: {len(wanted)} words; " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))


def main():
    data, notes_dir = Path(sys.argv[1]), Path(sys.argv[2])
    kobak = Path(__file__).resolve().parent.parent / "sources" / "kobak2025" / "excess_words.csv"
    labelled = {row["word"] for row in csv.DictReader(open(kobak, encoding="utf-8"))}
    main_set = words_in([data / "excess" / f"excess-{year}.csv" for year in (2024, 2025, 2026)], labelled)
    compile_labels(sorted(notes_dir.glob("labels-0*.txt")), main_set, notes_dir / "2025-2026.csv")
    placebo_files = sorted((data / "placebo").glob("excess-*.csv"))
    if placebo_files and (notes_dir / "labels-placebo.txt").exists():
        placebo = words_in(placebo_files, labelled | main_set)
        compile_labels([notes_dir / "labels-placebo.txt"], placebo, notes_dir / "placebo.csv")


if __name__ == "__main__":
    main()
