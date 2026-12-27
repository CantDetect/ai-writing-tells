#!/usr/bin/env node
// Mark this list's words in a draft, sentence by sentence. No dependencies, no network: the text stays on your computer.
//   node check.mjs draft.txt            the words at least two studies name (tier A)
//   node check.mjs --all draft.txt      also the single-source words and the single-study patterns
//   node check.mjs --json draft.txt     the same as JSON
//   cat draft.txt | node check.mjs      from standard input
// It counts words. It doesn't say who wrote the text, and it gives no score (README, "What this cannot tell you").
// Needs Node 22.18 or later, which runs src/match.ts as it is.
import { readFileSync } from "node:fs";
import { findTells } from "./src/match.ts";

const args = process.argv.slice(2);
const flags = new Set(args.filter((a) => a.startsWith("--")));
const file = args.find((a) => !a.startsWith("--"));
const unknown = [...flags].filter((f) => !["--all", "--json", "--help"].includes(f));
if (flags.has("--help") || unknown.length || (!file && process.stdin.isTTY)) {
  console.log(`${unknown.length ? `Unknown option ${unknown.join(" ")}\n\n` : ""}node check.mjs [--all] [--json] <file.txt>\n\n--all   also single-source words and single-study patterns\n--json  machine-readable output`);
  process.exit(unknown.length ? 2 : 0);
}

const data = JSON.parse(readFileSync(new URL("./data/tells.json", import.meta.url), "utf8"));
const text = readFileSync(file ?? 0, "utf8").replace(/\r\n/g, "\n");
const tells = findTells(text, data, flags.has("--all"));

const wordsIn = (s) => (s.match(/[\p{L}\p{N}]+(?:['’-][\p{L}\p{N}]+)*/gu) ?? []).length;
const sentences = [...new Intl.Segmenter("en", { granularity: "sentence" }).segment(text)]
  .map(({ segment, index }) => ({ start: index, end: index + segment.length, text: segment, words: wordsIn(segment) }))
  .filter((s) => s.words > 0);
const words = sentences.reduce((sum, s) => sum + s.words, 0);
const mean = words / (sentences.length || 1);
const spread = Math.sqrt(sentences.reduce((sum, s) => sum + (s.words - mean) ** 2, 0) / (sentences.length || 1));

/** what the list knows of a find: the studies that name it and how far its use rose in PubMed */
function about(tell) {
  if (tell.kind === "pattern") return { form: text.slice(tell.start, tell.end), pattern: tell.pattern, tier: tell.tier, studies: data.patterns[tell.pattern].studies };
  const [, , ratio, year] = data.forms[tell.form];
  return { form: tell.form, tier: tell.tier, studies: data.lemmas[tell.lemma].studies, ...(ratio ? { timesTrend: ratio, in: year } : {}) };
}

if (flags.has("--json")) {
  console.log(JSON.stringify({ words, sentences: sentences.length, sentenceLength: { mean: +mean.toFixed(1), sd: +spread.toFixed(1) }, found: tells.map((t) => ({ start: t.start, end: t.end, ...about(t) })) }, null, 1));
  process.exit(0);
}

const paint = process.stdout.isTTY && !process.env.NO_COLOR ? (s) => `\x1b[31;4m${s}\x1b[0m` : (s) => `[${s}]`;
for (const s of sentences) {
  const here = tells.filter((t) => t.start >= s.start && t.start < s.end);
  if (!here.length) continue;
  let line = "";
  let at = s.start;
  for (const t of here) {
    line += text.slice(at, t.start) + paint(text.slice(t.start, t.end));
    at = t.end;
  }
  console.log(`${(line + text.slice(at, s.end)).replace(/\s+/g, " ").trim()}\n`);
}
const seen = new Map();
for (const t of tells) {
  const a = about(t);
  seen.set(a.form.toLowerCase(), { ...a, times: (seen.get(a.form.toLowerCase())?.times ?? 0) + 1 });
}
for (const a of [...seen.values()].sort((x, y) => y.times - x.times || (y.timesTrend ?? 0) - (x.timesTrend ?? 0))) {
  console.log(`${String(a.times).padStart(3)}  ${a.form.padEnd(18)} ${a.pattern ? `pattern (${a.pattern})` : `tier ${a.tier}`}${a.timesTrend ? `, ${a.timesTrend.toFixed(1)}x its trend in PubMed in ${a.in}` : ""}`);
}
console.log(`${seen.size ? "\n" : ""}${tells.length} found in ${words} words. ${sentences.length} sentence${sentences.length === 1 ? "" : "s"}, ${mean.toFixed(1)} words on average, standard deviation ${spread.toFixed(1)}.`);
