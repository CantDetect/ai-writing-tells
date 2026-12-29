# AI writing tells

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25179767.svg)](https://doi.org/10.5281/zenodo.25179767)

The words and patterns that published research has found large language models over-use, graded by how much evidence
stands behind each one. Alongside the list: Kobak et al.'s excess-vocabulary analysis of PubMed abstracts, re-run on
every English abstract from 2010 to 2026.

The findings are written up for a general reader, with charts, at
[cantdetect.com/en/blog/pubmed-ai-vocabulary-2026](https://cantdetect.com/en/blog/pubmed-ai-vocabulary-2026) (also in
[Spanish](https://cantdetect.com/es/blog/palabras-de-chatgpt-pubmed-2026) and
[Chinese](https://cantdetect.com/zh/blog/pubmed-ai-vocabulary-2026)). To mark the list's words in a text of your own, use
the [AI Word Checker](https://cantdetect.com/en/ai-word-checker).

![Share of PubMed abstracts containing each word, 2010–2026, against the trend before ChatGPT](figures/words.svg)

*Share of English PubMed abstracts that contain each word, by year (black). The dashed line extends the 2021–2022 trend.
The shaded area is the excess.*

## Findings

We counted 18,053,129 English abstracts in PubMed from 2010 to 2026 (by journal issue year; records as of 13 December
2026) with Kobak et al.'s filters, tokenizer and formula.

**1. Kobak et al.'s 2024 result reproduces.** On a newer snapshot of PubMed, 2024 has 453 excess words (theirs: 454,
with 441 in both), and the lower bound on abstracts processed with an LLM is 13.4% (theirs: 13.5%). `METHODOLOGY.md` §8
has the comparison.

**2. The share kept rising.** Kobak et al.'s two 2024 word sets, applied unchanged to later years, put the lower bound at
22.7% for 2025 and 24.6% for 2026, up from 13.4% in 2024 and 2.2% in 2023. Before ChatGPT, the same projection of the
same words misses by at most one percentage point. Built afresh from each year's own excess style words, as they built
theirs for 2024, the bound is 13.6% for 2024, 15.5% for 2025 and 10.8% for 2026, but that version stops measuring after
2024. Each year's set is larger than the last (292 words in 2024, 1,059 in 2026), and 84% of abstracts already contained
one of the 2026 words in 2022, which leaves the gap almost no room to show (`METHODOLOGY.md` §3).

![Lower bound on the share of PubMed abstracts processed with an LLM, 2023–2026](figures/lower-bound.svg)

**3. The words that became known as tells fell back.** *delves* appeared in 28.7 times as many abstracts in 2024 as its
trend predicted, and 2.7 times in 2026. *realm* (5.1 to 0.9) and *commendable* (6.6 to 1.1) are back at their trend;
*showcasing* (10.3 to 2.3) and *meticulously* (10.4 to 2.7) nearly so. Geng & Trotta (2025) first showed this fall, for
*delve*, in arXiv papers.

**4. Others kept rising, and new ones appeared.** *underscoring* went from 7.4 to 16.9 times its trend, *highlighting*
from 2.6 to 4.8. Everyday words moved most in absolute terms: *across* is in 22% of 2026 abstracts against 6% in 2022,
*findings* in 30% against 13%. Words that were not in excess at all in 2024 now are: *cautiously* (10.2 times its trend
in 2026), *incompletely* (8.6), *redefines* (15), *reframes* (20). 2026 has 1,358 excess style words; 2024 had 380.

![The 24 style words most in excess in 2026; those not in excess in 2024 in colour](figures/new-tells.svg)

**5. The longer projection does not explain it.** 2025 and 2026 are projected from 2022 over three and four years, where
the paper's years use two. Windows of the same length that end before ChatGPT flag 2 to 7 style words (three years) and
12 to 18 (four years), against 710 in 2025 and 1,358 in 2026.

## The list

`data/words.json` holds every word with the studies that name it, its yearly share of PubMed abstracts from 2010 to
2026, and its excess ratio for each year since 2023. `data/words.csv` has the same, one row per form.

| Tier | What it takes | Words | Marked by default |
|---|---|---|---|
| **A** | Named by at least two independent studies | 31 lemmas | 60 forms of 27 lemmas: those whose use at least doubled against the pre-ChatGPT trend |
| **B** | One source: Kobak et al.'s 2024 list (319), one other study (5), or only this repository's count of 2023–2026 (1,159) | 1,483 forms | none |

The four word studies are:

- **Kobak et al. 2025**: excess vocabulary in 15.1 million PubMed abstracts.
- **Liang et al. 2024**: peer reviews and papers.
- **Juzek & Ward 2025**: PubMed, checked against what ChatGPT itself writes.
- **Yakura et al. 2024**: spoken English.

`METHODOLOGY.md` gives the rules. Two of them do the most work:

- A study counts for a word only if the word appears in its text or tables.
- Shared corpora are disclosed: five tier A words rest on two PubMed studies.
- This repository's own count is never a second study: it is Kobak et al.'s method, re-run.

To mark the words in a text, use `src/match.ts`. It has no dependencies, and [cantdetect.com's AI Word
Checker](https://cantdetect.com/en/ai-word-checker) runs the same file:

```ts
import { findTells } from "./src/match";
import data from "./data/tells.json";

findTells("This study delves into the intricate interplay…", data, false);
// [{ kind: "word", form: "delves", tier: "A", marked: true, … }, { kind: "word", form: "intricate", … }]
```

## Check a draft from the command line

`check.mjs` marks the list's words in a text file, sentence by sentence, with how far each word rose in PubMed. It has no
dependencies and makes no network calls, so the text stays on your computer. It needs Node 22.18 or later.

```console
$ node check.mjs draft.txt
This study [delves] into the [intricate] interplay between sleep and memory.

  1  delves             tier A, 28.7x its trend in PubMed in 2024
  1  intricate          tier A, 7.5x its trend in PubMed in 2024

2 found in 11 words. 1 sentence, 11.0 words on average, standard deviation 0.0.
```

`--all` adds the single-source words and the single-study patterns, and `--json` prints positions, tiers and studies.

It counts words; it is not an AI detector and gives no score. If a detector's score is what you're working on,
[humanative.app](https://humanative.app/) shows which sentences of a text ours marks and rewrites them, free for short texts.

## Beyond single words

`data/patterns.json` lists a pattern only if a published study counted it in model-written text against comparable human
text. The rate below is the study's own.

| Pattern | Direction | Evidence |
|---|---|---|
| Nominalizations | more | **Two studies.** GPT-4o 2.1× the human rate in general English (Reinhart et al. 2025). In student argumentative essays, ChatGPT-3.5 and GPT-4 about 1.5× and 1.6× (Herbold et al. 2023) |
| Phrasal coordination ("A and B") | more | **Two studies.** GPT-4o 1.9× (Reinhart et al.). GPT-4o mini prefers coordination in essays (Liu & Liu 2025) |
| Hedges, epistemic and stance markers | **fewer** | **Two studies.** Hedges at 50–63% of the human rate (Reinhart et al.). Epistemic markers 0.06 for students, 0.00 for GPT-4 (Herbold et al.) |
| Variation in sentence length | **less** | **Two studies.** Higher within-paragraph standard deviation in human science writing (Desaire et al. 2023). A wider spread in human news (Muñoz-Ortiz et al. 2024) |
| Present participial clause (", highlighting…") | more | One study. GPT-4o 5.3×, Llama 3 Instruct 2.2–2.6×, base models about 1× (Reinhart et al.) |
| *testament to* | more | One study. 222 against 7 per million words (Milička et al. 2026) |
| *that* relative clause as subject | more | One study. GPT-4o 2.6× (Reinhart et al.) |
| Agentless passive | **fewer** | One study. GPT-4o 53% of the human rate. Llama 3 Instruct is close to human (Reinhart et al.) |

Every figure above comes from 2023–2024 models (GPT-3.5 to GPT-4o, Llama 3). No study has yet compared successive model
generations on the same corpus for these patterns.

## Claims the evidence does not support, or supports only weakly

| Claim | What the studies found |
|---|---|
| The em dash gives AI away | **Two small, weak measurements.** Twelve models range from 0 to 10.6 em dashes per 1,000 words. The human reference ranges from 0.3 to 17.1 (Freeburg 2026). Newer models use fewer. Meanwhile human-signed writing uses more: medRxiv discussions with an em dash rose from 4.2% to 11.6% (Czuma 2026) |
| Lists of three | **One preprint, weak.** In English argumentative essays, four models averaged 7.13 per essay against 3.73 from expert writers and 4.87 from non-experts (Bakhshi 2026, under review). A language model did the counting, with no check against human coders |
| "It's not X, it's Y" | **Weak and mixed.** In NLP papers, "not X but Y" went from 0.097 to 0.126 per 1,000 words. "It's not X, it's Y" was too rare to count (Zamaraeva et al. 2026). In creative writing, one small model used it 1.10 times per 1,000 characters against a human baseline of 0.17, while o3 used it 0.10 times (Paech et al. 2025). The construction that did rise in NLP papers is "rather than", and only in newer GPT models |
| Full of transition words | **Contradicted.** GPT-4 used fewer discourse markers than students, and conjuncts were at the human rate in GPT-4o. Single words such as *additionally* did rise and are in the list |
| AI hedges everything | **Contradicted.** Fewer hedges and stance markers than people (see above) |
| AI sentences are longer, or shorter | **No consistent direction.** It is the variation that differs, not the average |

## What this cannot tell you

- **These are population averages, not a test of one text.** Many abstracts moved together. A text that uses *delve* was
  not thereby written by a model, and a text without these words was not thereby written by a person.
- **A lower bound is not an estimate.** At least 24.6% of 2026 abstracts carry the vocabulary; the true share of
  abstracts that went through an LLM is higher by an unknown amount, and the bound cannot say whether a model wrote,
  edited or only polished them.
- **The list goes stale.** Words that became known as tells fell after 2024, while other model-favoured words kept rising
  (Geng & Trotta 2025 showed this first on arXiv). The data runs to 2026 for that reason.
- **The word data is English biomedical abstracts.** The other studies extend it to peer reviews, essays, news and speech,
  but not evenly, and no study meets the two-study bar for Spanish or Chinese.
- **2026 is not complete.** Records for issues dated 2026 are still being added, and articles published online in 2026
  can move to a 2027 issue (`METHODOLOGY.md` §8 shows how this moved 2024).
- **An AI assistant (Claude) labelled the 2,461 new excess words as style or content, with no second annotator.** Every call is in `annotations/` and can be
  changed; the bound in finding 2 uses the labels, the 2024-set bound does not.

## Files

| Path | What it is | Licence |
|---|---|---|
| `data/words.json`, `data/words.csv` | the list, with tiers, studies and PubMed trends | CC BY 4.0 |
| `data/patterns.json` | patterns, and claims not supported, with the studies' numbers | CC BY 4.0 |
| `data/excess/excess-YYYY.csv` | excess words of every year 2013–2026, with style/content labels | CC BY 4.0 |
| `data/excess-summary.csv`, `data/lower-bound.csv` | counts per year; lower bound on LLM-processed abstracts | CC BY 4.0 |
| `data/placebo.csv`, `data/placebo/`, `data/lower-bound-placebo.csv` | the same analyses over windows before ChatGPT | CC BY 4.0 |
| `data/validation-2024.json`, `data/year-shift.csv` | our 2024 against Kobak et al.'s; issue year against online year | CC BY 4.0 |
| `data/pubmed-yearly-counts.csv.gz` | every word's yearly abstract count, 2010–2026 | CC BY 4.0 |
| `data/tells.json` | the compact file `src/match.ts` reads | CC BY 4.0 |
| `annotations/2025-2026.csv`, `annotations/placebo.csv` | our style/content labels, compiled from `annotations/labels-*.txt` | CC BY 4.0 |
| `sources/kobak2025/` | Kobak et al.'s published counts, labels and code | MIT (theirs) |
| `sources/literature.json` | the studies, what each names, and their numbers | CC BY 4.0 |
| `check.mjs` | marks the list's words in a text file | MIT |
| `scripts/`, `src/` | the pipeline and the matcher | MIT |

## Reproduce

See `METHODOLOGY.md` §7. The steps: download (about 75 GB), count, analyse, build, figures. You need Python with NumPy and
Matplotlib.

## Cite

```bibtex
@misc{cantdetect2026tells,
  title  = {AI writing tells: an evidence-graded list, and PubMed excess vocabulary 2010--2026},
  author = {{CantDetect}},
  year   = {2026},
  doi    = {10.5281/zenodo.25179767},
  url    = {https://github.com/CantDetect/ai-writing-tells},
  note   = {Version 1.1.0}
}
```

The DOI 10.5281/zenodo.25179767 always resolves to the latest version. Each version also has its own DOI, listed in [CHANGELOG.md](CHANGELOG.md).

Please also cite Kobak et al. (2025), whose method and code the PubMed analysis reproduces.

## References

- Bakhshi, A. D. (2026). Saying More Than They Know: A Framework for Quantifying Epistemic-Rhetorical Miscalibration in Large Language Models. arXiv:2604.19768 (under review). https://arxiv.org/abs/2604.19768
- Czuma, P. (2026). Em-ergence of the em-dash: a population-level rise in em-dash frequency in medRxiv preprints at the dawn of the large-language-model era. arXiv:2606.29540. https://arxiv.org/abs/2606.29540
- Czuma, P. (2026). The em-dash em-beds in Congress: A population-level rise in em-dash frequency in U.S. congressional press releases at the dawn of the large-language-model era, 2021-2025. arXiv:2608.05889. https://arxiv.org/abs/2608.05889
- Desaire, H., Chua, A. E., Isom, M., Jarosova, R., & Hua, D. (2023). Distinguishing academic science writing from humans or ChatGPT with over 99% accuracy using off-the-shelf machine learning tools. Cell Reports Physical Science, 4(6), 101426. https://doi.org/10.1016/j.xcrp.2023.101426
- Freeburg, E. M. (2026). The Last Fingerprint: How Markdown Training Shapes LLM Prose. arXiv:2603.27006. https://arxiv.org/abs/2603.27006
- Geng, M., & Trotta, R. (2025). Human-LLM Coevolution: Evidence from Academic Writing. Findings of ACL 2025. https://arxiv.org/abs/2502.09606
- Herbold, S., Hautli-Janisz, A., Heuer, U., Kikteva, Z., & Trautsch, A. (2023). A large-scale comparison of human-written versus ChatGPT-generated essays. Scientific Reports, 13, 18617. https://doi.org/10.1038/s41598-023-45644-9
- Juzek, T. S., & Ward, Z. B. (2025). Why Does ChatGPT "Delve" So Much? Exploring the Sources of Lexical Overrepresentation in Large Language Models. COLING 2025. https://arxiv.org/abs/2412.11385
- Kobak, D., González-Márquez, R., Horvát, E.-Á., & Lause, J. (2025). Delving into LLM-assisted writing in biomedical publications through excess vocabulary. Science Advances, 11(27), eadt3813. https://doi.org/10.1126/sciadv.adt3813
- Liang, W., Izzo, Z., Zhang, Y., Lepp, H., Cao, H., Zhao, X., Chen, L., Ye, H., Liu, S., Huang, Z., McFarland, D. A., & Zou, J. Y. (2024). Monitoring AI-Modified Content at Scale: A Case Study on the Impact of ChatGPT on AI Conference Peer Reviews. ICML 2024. With: Liang, W. et al. (2024). Mapping the Increasing Use of LLMs in Scientific Papers. arXiv:2404.01268. https://arxiv.org/abs/2403.07183
- Liu, W., & Liu, X. (2025). A comparative analysis of syntactic complexity in argumentative essays from rhetorical perspective: ChatGPT vs. English native speakers. PLOS ONE, 20(8), e0329410. https://doi.org/10.1371/journal.pone.0329410
- Milička, J., Marklová, A., & Cvrček, V. (2026). AI Brown and AI Koditex: LLM-generated corpora comparable to human-written corpora of English and Czech texts. Language Resources and Evaluation, 60, 77. https://arxiv.org/abs/2509.22996
- Muñoz-Ortiz, A., Gómez-Rodríguez, C., & Vilares, D. (2024). Contrasting linguistic patterns in human and LLM-generated news text. Artificial Intelligence Review, 57, 265. https://arxiv.org/abs/2308.09067
- Paech, S., Roush, A., Goldfeder, J., & Shwartz-Ziv, R. (2025). Antislop: A Comprehensive Framework for Identifying and Eliminating Repetitive Patterns in Language Models. arXiv:2510.15061. https://arxiv.org/abs/2510.15061
- Reinhart, A., Markey, B., Laudenbach, M., Pantusen, K., Yurko, R., Weinberg, G., & Brown, D. W. (2025). Do LLMs write like humans? Variation in grammatical and rhetorical styles. PNAS, 122(8), e2422455122. https://arxiv.org/abs/2410.16107
- Resende, N., & Castilho, S. (2026). The Style of Machines: A Stylometric Study of LLM Generation and Translation. Proceedings of the First Workshop on Style in GenAI-Translated Content (StyGenAI), 57-65. https://aclanthology.org/2026.stygenai-1.5/
- Yakura, H., Lopez-Lopez, E., Brinkmann, L., de la Serna, I., Kirfel, L., Gupta, P., Soraperra, I., Eisenmann, T. F., Wulff, D. U., & Rahwan, I. (2024). Empirical evidence of Large Language Model's influence on human spoken communication. arXiv:2409.01754 (v4). https://arxiv.org/abs/2409.01754
- Zamaraeva, O., Gude, A., Santos-Ríos, R., & Gómez-Rodríguez, C. (2026). I would rather quit NLP than read another paper like this: The rise of antithesis in NLP papers. arXiv:2610.10092. https://arxiv.org/abs/2610.10092

## Maintained by

[CantDetect](https://cantdetect.com), which makes writing tools, including an AI detector and a rewriting service. We
publish the data and the code so that every number here can be checked without taking our word for it. Corrections are
welcome as issues or pull requests. A correction needs a published source.
