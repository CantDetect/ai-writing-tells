# Methodology

This file explains how every number in `data/` was produced, so that anyone can check or reproduce it. The code is in
`scripts/`, and each step below names the script and the command.

## 1. Corpus

**Source.** The PubMed 2026 annual baseline (`pubmed26n0001` to `pubmed26n1334`, released 29 January 2026) plus every
daily update file NCBI had published by 13 December 2026 (`pubmed26n1335` to `pubmed26n1765`, 431 files), from
`ftp.ncbi.nlm.nih.gov/pubmed/`. Each file is checked against NCBI's MD5 checksum (`scripts/fetch_pubmed.py`).

**Versions and deletions.** The baseline holds each record once. Update files add new records, revise old ones and delete
some. We count each PMID once, in its latest version, and drop any PMID whose latest event is a deletion
(`scripts/count_pubmed.py index`).

**Records kept.** We apply Kobak et al.'s (2025) rules exactly as their code does
([berenslab/llm-excess-vocab](https://github.com/berenslab/llm-excess-vocab), copied in `sources/kobak2025/`):

- The first `<Language>` is `eng`.
- The abstract is all `<AbstractText>` parts joined by a space. It must be longer than 250 and shorter than 4,000
  characters.
- Anything from `ABSTRACT TRUNCATED AT` onward is cut off, and the abstract must end in `.`, `?` or `!` within its last two
  characters.
- The year is the first four-digit year in the journal issue's `<PubDate>`. Records from 2010 to 2026 are kept.
- Correction, erratum, corrigendum and retraction notices (by title) count toward the year's total with an empty abstract.

**Clean-up.** Kobak et al. remove boilerplate such as copyright lines and structured-abstract headings with a list of
regular expressions. We do not copy that list by hand. `count_pubmed.py` reads it from their source file and applies it
in their order.

**Counting.** The tokenizer is scikit-learn's default `(?u)\b\w\w+\b`. Text is lower-cased, and each word is counted once
per abstract. A word is kept in the output table when at least one abstract in a million contains it, as their
`CountVectorizer(min_df=1e-6)` does (`scripts/count_pubmed.py count`).

**Result.** 18,053,129 abstracts from 2010 to 2026, from 643,800 in 2010 to 1,563,476 in 2026, and 362,029 words that at
least one abstract in a million contains (Kobak et al.: 362,441 words to 2024). `data/pubmed-yearly-counts.csv.gz` gives
one row per word, with the number of abstracts containing it in each year; its last row holds the yearly totals.

## 2. Excess vocabulary

The method is Kobak et al.'s, run by `scripts/excess.py` and `scripts/analyze.py`.

For a word in year *Y*, the frequency *p* is the share of that year's abstracts that contain it, smoothed as
(count + 1) / (total + 1). The expected frequency *q* extends the word's trend from the two years before a base year *B*:

> *q* = *f*(*B*) + max(0, *f*(*B*) − *f*(*B* − 1)) · (*Y* − *B*)

- **2013 to 2024:** *B* = *Y* − 2, as in the paper.
- **2025 and 2026:** *B* stays at 2022, the last year before ChatGPT was released (30 November 2022). Each later year is
  compared with the same trend, which those years have not touched.

The trend only ever projects upward or flat. The **excess ratio** is *r* = *p* / *q* and the **excess gap** is
*δ* = *p* − *q*. A word is an **excess word** in year *Y* if it meets all of these conditions:

- it has four or more letters, all a–z;
- *p* ≥ 10⁻⁴ in both *Y* and *Y* − 1;
- log₁₀ *r* > log₁₀ 2 − (log₁₀ *p* + 4) · log₁₀ 2 / 4, or *δ* > 0.01.

**Annotation.** Kobak et al. labelled every excess word from 2013 to 2024 by hand:

- **content:** tied to what papers are about, such as *covid*, *mpox* or *chatgpt*;
- **style:** unrelated to subject matter, such as *delves*, *showcasing* or *notably*;
- **mixed**, for words that are both.

We use their labels as published (`sources/kobak2025/excess_words.csv`). The 2,461 excess words of 2024 to 2026 that they
did not label (most of them new in 2026) were labelled one word at a time under the same guidelines, following their calls on
related words:

- **style:** verbs, adverbs, prepositions, conjunctions and adjectives that do not depend on the subject (*reframes*,
  *cautiously*, *alongside*, *underexplored*), and general academic nouns, as they label *findings*, *insights* and
  *challenges*;
- **content:** names, abbreviations, drugs, genes, diseases, methods, statistical tests, and technical adjectives and
  verbs, as they label *clinical*, *wearable* and *outperforming*;
- **content/style:** words with a technical sense in some field and a general one (*remodel*, *harmonised*,
  *interpretable*, *workflow*), as they label *landscape* and *prioritize*;
- **other:** tokens that are not English words: a section heading run into the next word (*methodsthis*,
  *importancethe*), journal tags, LaTeX markup.

The labels are written in `annotations/labels-*.txt`, grouped by label and part of speech, with a comment on every call
that is not obvious; `scripts/annotations.py` compiles them into `annotations/2025-2026.csv` and refuses to run if a word
is missing, labelled twice in different ways, or not in the list. A second pass over every word left as a content noun
found 21 verbs, adjectives and adverbs, now labelled. The result: 1,163 style, 1,162 content, 100 content/style, 36 other.
`scripts/contexts.py` prints example sentences from 2026 records for any word, which is how unclear words were checked.

These labels were made by a single annotator, an AI assistant (Anthropic's Claude), working through the words one at a
time. No person has checked every call, and there is no second annotator and no agreement statistic. The labels most open
to dispute are
the general nouns and the technical adjectives, and every one of them can be read and changed in the label files.

**Output.** `data/excess/excess-YYYY.csv` covers every year from 2013 to 2026. Each row has the word, *p*, *q*, *r*, *δ*,
its label, its part of speech and who labelled it. `data/excess-summary.csv` gives the counts per year.

**Placebo for the longer horizon.** 2025 is projected three years from 2022 and 2026 four years, where the paper's years
use two, and a longer projection lets ordinary drift pass the criterion more often. To measure that, the same criterion
runs over three- and four-year windows that end before ChatGPT (2012→2015 to 2016→2019, and 2012→2016 to 2015→2019), and
their excess words are labelled the same way (516 more words, `annotations/placebo.csv`). `data/placebo.csv` gives the
counts and `data/placebo/` the words:

| Window | Excess words | Style words |
|---|---|---|
| Three years, ending 2015–2019 (five windows) | 71–98 | 2–7 |
| Three years, 2022→2025 | 1,020 | 710 |
| Four years, ending 2016–2019 (four windows) | 176–236 | 12–18 |
| Four years, 2022→2026 | 2,710 | 1,358 |

The longer horizon adds content words (topics grow over four years), but almost no style words.

## 3. Lower bound on LLM-processed abstracts

A word set's frequency is the share of abstracts that contain at least one of its words. Its gap Δ against the same
projection is a lower bound on the share of abstracts that went through an LLM. The bound is conservative because some
processed abstracts use none of the words.

Kobak et al. use two sets, both fixed on 2024:

- **common:** ten frequent style words chosen by hand to maximise the gap (*across, additionally, comprehensive, crucial,
  enhancing, exhibited, insights, notably, particularly, within*);
- **rare:** the 291 style words of 2024 with *p* < 0.02.

Their bound is the mean of the two gaps: 13.5% for 2024.

`data/lower-bound.csv` reports two versions for each year from 2023:

1. **The 2024 sets, unchanged.** The years are directly comparable. But the bound falls if writers or models move away
   from the 2024 words, even when LLM use does not.
2. **That year's own sets.** The rare set is built from the year's own excess style words with *p* < 0.02, as Kobak et al.
   built theirs for 2024 (`count_pubmed.py groups`). It follows the vocabulary as it shifts. Choosing the words from the
   same year's data biases this version upward, and the paper's 2024 figure has the same bias.

**The own sets fill up.** If a share *L* of abstracts went through a model, and such an abstract contains a word of the set
with probability *r*, the gap is *L*(*r* − *q*), so it can never exceed *L*(1 − *q*). The bound is only informative while
*q*, the share of abstracts expected to contain a set word anyway, stays well below 1. Each year's own set is larger
than the last, and *q* climbs with it:

| Year | Words in the own rare set | Share with one of them, 2022 | Expected (*q*) | Observed | Gap | Room left, 1 − *q* |
|---|---|---|---|---|---|---|
| 2023 | 21 | 1.8% | 1.8% | 3.0% | 1.2 | 98.2 |
| 2024 | 292 | 39.7% | 41.3% | 54.8% | 13.6 | 58.7 |
| 2025 | 520 | 65.1% | 66.6% | 82.1% | 15.5 | 33.4 |
| 2026 | 1,059 | 84.4% | 85.0% | 95.8% | 10.8 | 15.0 |

So the own-set figure for 2026 is lower than 2025's because the set has run out of room, not because fewer abstracts went
through a model. Dividing the gap by 1 − *q* would undo the ceiling in principle, but it multiplies any error in the
projection and the selection bias above by 1/(1 − *q*), which is 6.7 in 2026, so this repository doesn't report it. For
2025 and 2026 the comparable figures are the ones from the 2024 sets, which the placebo below checks.

**Placebo for the bound.** The same projection of the same word sets, two to four years ahead, for every year from 2014
to 2022: it misses by at most 1.0 percentage point (`data/lower-bound-placebo.csv`, 81 set-years), against gaps of 22.7 and
24.6 points in 2025 and 2026.

Both are lower bounds on a population share. Neither says anything about any single abstract.

## 4. Evidence tiers for the word list

`data/words.json` (built by `scripts/build.py`) grades each word by how many independent published studies name it:

| Tier | Rule | Marked by the checker |
|---|---|---|
| A | Named by at least two of: Kobak et al. 2025 (its 2024 excess style words), Liang et al. 2024, Juzek & Ward 2025, Yakura et al. 2024 | Yes, if the form's peak excess ratio since 2023 is at least 2 |
| B | One source: one of Kobak et al.'s 2024 excess style words, a word one other study names, or a style word that only this repository's count finds in excess (2023–2026) | Only when the reader asks for it |

Rules we hold to:

- **A study names a word only if the word is in its text or tables.** We do not infer that a study names a word from an
  example of a similar word. The lists per study are in `sources/literature.json`, under `named`, together with the
  study's own numbers.
- **Forms are grouped by lemma for counting studies, but each form has its own trend.** *delves* and *delve* behave
  differently.
- **Disclosure of shared corpora.** Kobak et al. and Juzek & Ward both use PubMed abstracts. Five tier A lemmas rest on
  those two studies alone (*surpass, garner, emphasize, align, advancement*). Juzek & Ward add an experiment showing that
  ChatGPT over-uses each word when it writes abstracts, and that is the independent part of the evidence.
- **Why a ratio of 2.** A form is marked by default only if its use at least doubled against the pre-ChatGPT trend. This
  keeps very common words such as *notable* or *comprehensive* off the default list in the forms where their rise was
  small.
- **This repository is not a study.** Words that only our count finds carry the source `thiswork`. It is Kobak et al.'s
  method re-run, so it never counts toward tier A.
- **Kobak et al. name what their own data shows.** Their words are the 2024 excess style words of their published counts
  and labels (379, `scripts/kobak_sets.py`), not of our recount, which differs by a dozen words.
- **The checker marks only rare single-source words.** `data/tells.json`, the file the matcher reads, keeps a tier B word
  only if it at least doubled at its peak and was then in under 2% of abstracts, Kobak et al.'s line between rare and
  common style words. Words like *across* (22% of 2026 abstracts) or *findings* (30%) stay in `data/words.json` but would
  mark nearly every sentence.

## 5. Patterns beyond single words

`data/patterns.json` lists syntactic and punctuation patterns only where a published study measured them against
human-written text of the same kind. The study's own rate is given. Patterns that are widely repeated without such a
measurement, or with only a weak one, are listed under *not supported* in the README, along with what the evidence does say.

## 6. What this cannot tell you

- **Every number here is a population average.** It is about many abstracts, not one text. A text that uses *delve* was
  not thereby written by a model, and a text without any of these words was not thereby written by a person.
- **The vocabulary moves.** Words that became known as tells fell after 2024, while other model-favoured words kept rising
  (first shown on arXiv by Geng & Trotta, 2025). A list fixed in one year goes stale.
- **The corpus is biomedical abstracts in English.** Other genres and languages differ. The other studies in the list
  extend the evidence to peer reviews, essays, news and speech, but not evenly.
- **Year assignment follows the journal issue date.** Issue dates run ahead of or behind the actual writing, and 2026
  records were still being indexed when the snapshot was taken.

## 7. Reproducing

```sh
python scripts/fetch_pubmed.py sources/pubmed                         # about 75 GB, MD5-checked, restartable
python scripts/count_pubmed.py index  sources/pubmed work 10
python scripts/count_pubmed.py count  sources/pubmed work 10          # writes work/yearly-counts-2026.csv.gz
python scripts/validate.py work/yearly-counts-2026.csv.gz work/group-counts.csv data/validation-2024.json
python scripts/analyze.py work/yearly-counts-2026.csv.gz work/group-counts.csv data
python scripts/annotations.py data annotations                         # the labels; then analyze.py again
python scripts/analyze.py work/yearly-counts-2026.csv.gz work/group-counts.csv data
python scripts/own_groups.py data work/groups-own.json                # rare sets from each year's own style words
python scripts/count_pubmed.py groups sources/pubmed work work/groups-own.json 10
python scripts/analyze.py work/yearly-counts-2026.csv.gz work/group-counts.csv data work/group-counts-groups-own.csv
python scripts/build.py work/yearly-counts-2026.csv.gz sources/kobak2025/excess_words.csv sources/literature.json data annotations/2025-2026.csv
python scripts/export_site.py data/words.json sources/literature.json data/tells.json   # what src/match.ts reads
python scripts/figures.py work/yearly-counts-2026.csv.gz data figures <words>
```

`data/pubmed-yearly-counts.csv.gz` is a copy of `work/yearly-counts-2026.csv.gz`, so every step after the count can be
re-run from this repository alone, without the download.

Python 3.11+ with NumPy and Matplotlib; nothing else. The full count took 24 minutes on 12 processes (index 4 minutes,
the `groups` pass about 20).

Other scripts: `kobak_sets.py` rebuilds `scripts/groups.json` from Kobak et al.'s published data; `annotations.py`
compiles the labels (run `analyze.py` once before it, and again after); `contexts.py` prints example sentences for a word;
`year_shift.py sources/pubmed work data/year-shift.csv 10` counts 2023–2026 by online date for §8 (about 20 minutes).

## 8. Validation against Kobak et al.

`scripts/validate.py` compares our counts for 2010–2024 with the counts Kobak et al. published
(`sources/kobak2025/yearly-counts.csv.gz`, from the PubMed 2025 baseline). The full report is
`data/validation-2024.json`.

| | Kobak et al. | This repository |
|---|---|---|
| Abstracts per year, 2010–2023 | | within 0.2% in every year |
| Abstracts, 2024 | 1,442,378 | 1,351,592 (6.3% fewer; see below) |
| Word frequencies, 2024 (9,800 words in at least 0.1% of abstracts) | | median difference 0.9%, 95th percentile 3.4%; correlation of the logarithms 0.9999 |
| Word frequencies, 2022 (9,592 words) | | median difference 0.1%, 95th percentile 0.6% |
| Excess words, 2024 | 454 | 453, of which 441 are in both |
| Excess ratio, 2024: *delves*, *underscores*, *showcasing*, *meticulously*, *intricate*, *notably*, *crucial* | 28.0, 13.8, 10.7, 10.4, 7.4, 2.63, 2.11 | 28.7, 13.9, 10.3, 10.4, 7.5, 2.63, 2.13 |
| Lower bound, 2024: common set, rare set, mean | 13.4%, 13.6%, 13.5% | 13.2%, 13.5%, 13.4% |

**The 25 words in only one of the two 2024 sets** (13 only in theirs, 12 only in ours) all sit on the criterion's line in
both datasets: within 0.1 of it in log₁₀ of the ratio, or within 0.0012 of the 0.01 gap. A small change in the counts
moves them across it.

**The 2024 total.** PubMed dates an abstract by its journal issue. An article published online ahead of print carries
its online date until its issue is assigned, and then moves to the issue's year. `scripts/year_shift.py` counts the
abstracts of 2023–2026 again by their online date (`ArticleDate`), to show how large that movement is
(`data/year-shift.csv`). Of the abstracts this snapshot dates to 2025, 151,330 were published online in 2024; in an
older snapshot, those still waiting for an issue counted as 2024. The 90,786 abstracts that this repository has fewer
in 2024 are 60% of them, so the movement is enough to explain the gap, though this does not show it is the only cause.
Years up to 2023 agree within 0.2% because their issues had been assigned before either snapshot was taken. The same
movement will take some of this repository's 2026 abstracts into 2027 in later snapshots, which is one more way in which
2026 is incomplete.
