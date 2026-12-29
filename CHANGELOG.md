# Changelog

## 1.1.0 (2026-12-29)

Archived on Zenodo as [10.5281/zenodo.25765806](https://doi.org/10.5281/zenodo.25765806).

- Lists of three: one preprint has now counted them (Bakhshi 2026, arXiv:2604.19768, under review). Four models averaged
  7.13 per English argumentative essay against 3.73 from expert writers and 4.87 from non-experts, counted by a language
  model. The entry stays under *not supported*, graded weak; it said "no published study has measured it".
- "It's not X, it's Y": Antislop's human baseline is added from its figure 7 (0.17 per 1,000 characters in creative
  writing, against 1.10 from Qwen3 4B and 0.10 from o3). The entry no longer says the baseline is not stated.
- `check.mjs` marks the list's words in a text file from the command line.
- The word counts, the excess words, the lower bound and the word list are unchanged from 1.0.0.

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
