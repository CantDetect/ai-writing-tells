// Find the words and patterns of this dataset in a text. Reads the compact data file data/tells.json (written by
// scripts/export_site.py). No dependencies; cantdetect.com's AI Word Checker runs this same file. Positions are UTF-16
// units, as String.slice counts them.
//
// What is marked by default: a word form whose lemma at least two independent studies name (tier A) and that, at its peak,
// appeared in PubMed abstracts at least twice as often as the trend before ChatGPT predicted. With `extended`, also every
// other form of those lemmas, the single-source words (tier B: excess style words in PubMed, named by one study or found
// only by the dataset's own count, that doubled at their peak and stayed under 2% of abstracts) and the single-study patterns.

export type Tier = "A" | "B";

export type TellsData = {
  version: string;
  years: number[];
  /** the year ChatGPT was released after: the last year of the trend each excess ratio extrapolates */
  baseline: number;
  studies: Record<string, { label: string; url: string }>;
  lemmas: { lemma: string; tier: Tier; studies: string[] }[];
  /** form: [lemma index, marked by default (1/0), peak excess ratio or 0, year of the peak or 0, share of abstracts per year
   *  in parts per million] */
  forms: Record<string, [number, number, number, number, number[]]>;
  patterns: Record<PatternId, { tier: Tier; studies: string[]; ratio: number | null }>;
};

export type PatternId = "participle" | "testament";

export type Tell =
  | { kind: "word"; start: number; end: number; form: string; lemma: number; tier: Tier; marked: boolean }
  | { kind: "pattern"; start: number; end: number; pattern: PatternId; tier: Tier; marked: boolean };

// a present participle opening a clause after a comma (", highlighting the need"). This approximates, without a
// part-of-speech tagger, the rule Biber's tagger uses for present participial clauses (Reinhart et al. 2025 counted them
// with it): punctuation, an -ing verb, then a preposition, determiner, quantifier or pronoun. It misses clauses whose next
// word is an adverb, and -ing words that are not verbs, or are prepositions, are left out
const participle = /,\s+((?:[a-z]+)ing)\s+(?=(?:the|a|an|its|their|his|her|our|your|this|these|that|those|to|in|on|for|with|from|by|at|of|into|it|them|us|him|me|both|each|all|many|several|more|some|any|no)\b)/g;
const notVerbs = new Set(
  "thing something nothing anything everything morning evening during including according regarding concerning following notwithstanding pending excepting considering spring string ring king wing sibling ceiling building meaning feeling being".split(" "),
);
const testament = /\b(?:a\s+)?testament\s+to\b/gi;

/** every tell in a text, in order; overlapping finds keep the first */
export function findTells(text: string, data: TellsData, extended: boolean): Tell[] {
  const found: Tell[] = [];
  for (const match of text.matchAll(/[A-Za-z]+(?:['’][a-z]+)?/g)) {
    const form = match[0].toLowerCase();
    const entry = data.forms[form];
    if (!entry) continue;
    const [lemma, marked] = entry;
    const tier = data.lemmas[lemma].tier;
    if (!marked && !extended) continue;
    found.push({ kind: "word", start: match.index, end: match.index + match[0].length, form, lemma, tier, marked: marked === 1 });
  }
  if (extended) {
    for (const match of text.matchAll(participle)) {
      if (notVerbs.has(match[1].toLowerCase())) continue;
      const start = match.index + match[0].indexOf(match[1]);
      found.push({ kind: "pattern", start, end: start + match[1].length, pattern: "participle", tier: data.patterns.participle.tier, marked: false });
    }
    for (const match of text.matchAll(testament)) {
      found.push({ kind: "pattern", start: match.index, end: match.index + match[0].length, pattern: "testament", tier: data.patterns.testament.tier, marked: false });
    }
  }
  found.sort((a, b) => a.start - b.start || b.end - a.end);
  const kept: Tell[] = [];
  for (const tell of found) if (!kept.length || tell.start >= kept[kept.length - 1].end) kept.push(tell);
  return kept;
}

/** a form's share of PubMed abstracts in a year, as a fraction */
export const shareIn = (data: TellsData, form: string, year: number) => {
  const entry = data.forms[form];
  const at = data.years.indexOf(year);
  return entry && at >= 0 ? entry[4][at] / 1e6 : null;
};
