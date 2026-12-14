"""Example sentences for a list of words, to annotate new excess words as style or content.

Kobak et al. labelled each excess word after looking at how it is used. This script gives the same view for the words that
first became excess words in 2025 or 2026: for each word, a few sentences that contain it, taken from the most recent
update files (records indexed during 2026), cleaned exactly as for counting.

usage: python contexts.py <pubmed dir> <words, comma-separated or a file with one per line> <out.md> [files=40] [per word=4]
"""

import random, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import count_pubmed as cp

SENTENCE = re.compile(r"(?<=[.?!])\s+(?=[A-Z0-9])")


def main():
    pubmed, wordarg, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    n_files = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    per_word = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    words = Path(wordarg).read_text(encoding="utf-8").split() if Path(wordarg).exists() else wordarg.split(",")
    words = [w.strip().lower() for w in words if w.strip()]
    patterns = {w: re.compile(rf"\b{re.escape(w)}\b", re.I) for w in words}
    found = {w: [] for w in words}
    cp.REPLACEMENTS = cp.load_replacements()
    _, upd = cp.files_in_order(pubmed)
    rng = random.Random(2026)
    for path in reversed(upd[-n_files:]):
        for kind, elem in cp.articles(path):
            if kind != "article":
                continue
            lang = elem.find("MedlineCitation/Article/Language")
            if lang is None or lang.text != "eng":
                continue
            text = cp.clean(cp.abstract_of(elem))
            if not text:
                continue
            lower = text.lower()
            for w, pat in patterns.items():
                if len(found[w]) >= per_word * 5 or w not in lower:
                    continue
                for sentence in SENTENCE.split(text):
                    if pat.search(sentence):
                        found[w].append((cp.pmid_of(elem), sentence.strip()))
                        break
        if all(len(v) >= per_word * 5 for v in found.values()):
            break
    lines = []
    for w in words:
        sample = rng.sample(found[w], min(per_word, len(found[w])))
        lines.append(f"## {w} ({len(found[w])} found)\n")
        for pmid, sentence in sample:
            lines.append(f"- PMID {pmid}: {sentence[:400]}")
        lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(words)} words, written to {out}")


if __name__ == "__main__":
    main()
