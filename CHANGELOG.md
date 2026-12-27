# Changelog

## Unreleased

- `check.mjs` marks the list's words in a text file from the command line.

## 1.0.0 (2026-12-14)

First release. Archived on Zenodo as [10.5281/zenodo.25179768](https://doi.org/10.5281/zenodo.25179768).

- PubMed excess vocabulary, 2010–2026: Kobak et al.'s pipeline re-run on the PubMed 2026 baseline and update files,
  checked against their published 2024 results (METHODOLOGY.md §8).
- Excess words for 2025 and 2026, with style/content labels for the words that are new in those years
  (`annotations/`, compiled and checked by `scripts/annotations.py`).
- Lower bound on LLM-processed abstracts for 2023–2026, with Kobak et al.'s 2024 word sets and with each year's own.
- Placebo runs on windows that end before ChatGPT, for the excess words (every placebo word labelled) and for the
  lower bound (METHODOLOGY.md §2–3).
- A check of how much of the 2024 total moves between years when abstracts are dated by issue rather than online
  publication (`scripts/year_shift.py`, `data/year-shift.csv`).
- The word list in two evidence tiers, with the studies behind each word. Words found only by this repository's
  count are marked `thiswork` and never count toward tier A.
- Patterns measured against human text, and common claims that the evidence does not support.
- `src/match.ts`, a dependency-free matcher.
