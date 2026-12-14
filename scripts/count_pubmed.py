"""Yearly word counts over every English PubMed abstract, 2010 to 2026, the way Kobak et al. (2025) counted them.

This is a re-implementation of the pipeline in github.com/berenslab/llm-excess-vocab (MIT licence), run on a newer snapshot:
the PubMed 2026 baseline plus the 2026 update files. It keeps their rules exactly:

  * records: the first <Language> is "eng"; the abstract (all <AbstractText> parts joined by a space) is longer than 250 and
    shorter than 4,000 characters; anything from "ABSTRACT TRUNCATED AT" on is cut; the abstract ends in . ? or ! within its
    last two characters; the year is the first four-digit year in the journal issue's <PubDate>.
  * a correction, erratum, corrigendum or retraction notice (by its title) stays in the year's total with an empty abstract.
  * the clean-up regular expressions are read from their own source file (scripts/preprocess_and_count_utils.py), not copied
    by hand, and applied the same way (a search string first, then its replacements in order).
  * words: scikit-learn's default token pattern, (?u)\\b\\w\\w+\\b, lower-cased, counted once per abstract (binary).

What is new here: a record that appears in several files is counted once, in its latest version, and a record deleted in a
later update file is not counted (the baseline has each PMID once; the update files revise and delete). Alongside the word
counts, each year's number of abstracts that contain at least one word of each group in scripts/groups.json (Kobak et al.'s
"common" and "rare" style-word sets, all their 2024 style words, and the tier A forms), for the frequency gap of a group.
The output keeps a word if at least one in a million abstracts contain it, as Kobak et al.'s CountVectorizer(min_df=1e-6).

usage:
  python count_pubmed.py index  <pubmed dir> <work dir> [workers]   # which PMIDs the update files revise or delete
  python count_pubmed.py count  <pubmed dir> <work dir> [workers]   # count; writes yearly-counts-2026.csv.gz, group-counts.csv
  python count_pubmed.py groups <pubmed dir> <work dir> <groups.json> [workers]
      # group counts only, 2020 to 2026, for word groups chosen after the count (each year's own excess style words);
      # reads only the files that hold records from those years (file-years.json, written by `count`)
"""

import ast, gzip, json, pickle, re, sys, time, warnings
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

YEARS = list(range(2010, 2027))
TOKEN = re.compile(r"(?u)\b\w\w+\b")
YEAR = re.compile(r"([12]\d\d\d)")
TITLE_NOTICES = ("Correction:", "Correction to:", "Erratum:", "Erratum to:", "Corrigendum:", "Corrigendum to:", "Retracted:")
KOBAK_UTILS = Path(__file__).resolve().parent.parent / "sources" / "kobak2025" / "preprocess_and_count_utils.py"
GROUPS_FILE = Path(__file__).resolve().parent / "groups.json"
MAX_PMID = 60_000_000
MIN_DF = 1e-6


def load_replacements():
    """the `to_replace` dict of cleanup_abstracts_inplace(), evaluated from the source as a literal"""
    with warnings.catch_warnings():
        # their patterns are written as plain strings ("\s"); Python reads them the same way, with a warning
        warnings.simplefilter("ignore", SyntaxWarning)
        tree = ast.parse(KOBAK_UTILS.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "cleanup_abstracts_inplace":
            for inner in ast.walk(node):
                if isinstance(inner, ast.Assign) and getattr(inner.targets[0], "id", None) == "to_replace":
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", SyntaxWarning)
                        table = ast.literal_eval(inner.value)
                    return [((key,) if isinstance(key, str) else tuple(key), [(re.compile(p), r) for p, r in subs.items()]) for key, subs in table.items()]
    raise SystemExit("to_replace not found in Kobak's source")


def files_in_order(pubmed: Path):
    base = sorted((pubmed / "baseline").glob("pubmed*.xml.gz"))
    upd = sorted((pubmed / "updatefiles").glob("pubmed*.xml.gz"))
    return base, upd


def articles(path):
    """(kind, element) for each PubmedArticle and DeleteCitation in a file, cleared after use"""
    with gzip.open(path, "rb") as handle:
        for _, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag == "PubmedArticle":
                yield "article", elem
                elem.clear()
            elif elem.tag == "DeleteCitation":
                yield "delete", elem
                elem.clear()


def pmid_of(article):
    node = article.find("MedlineCitation/PMID")
    return int(node.text) if node is not None and node.text and node.text.isdigit() else None


# ---- index: the update files' revisions and deletions --------------------------------------------------------------

def index_one(job):
    order, path = job
    seen, deleted = [], []
    for kind, elem in articles(path):
        if kind == "article":
            pmid = pmid_of(elem)
            if pmid:
                seen.append(pmid)
        else:
            deleted.extend(int(p.text) for p in elem.findall("PMID") if p.text and p.text.isdigit())
    return order, seen, deleted


def build_index(pubmed: Path, work: Path, workers: int):
    base, upd = files_in_order(pubmed)
    latest = np.zeros(MAX_PMID, dtype=np.int16)  # 0: only in the baseline; k > 0: last seen in update file k
    gone = np.zeros(MAX_PMID, dtype=np.int16)  # k > 0: deleted in update file k
    jobs = [(k + 1, path) for k, path in enumerate(upd)]
    with ProcessPoolExecutor(workers) as pool:
        for order, seen, deleted in pool.map(index_one, jobs):
            if seen:
                arr = np.array(seen)
                latest[arr] = np.maximum(latest[arr], order)
            if deleted:
                arr = np.array(deleted)
                gone[arr] = np.maximum(gone[arr], order)
    work.mkdir(parents=True, exist_ok=True)
    np.save(work / "latest.npy", latest)
    np.save(work / "gone.npy", gone)
    print(f"update files: {len(upd)}; PMIDs revised: {(latest > 0).sum():,}; deleted for good: {((gone > 0) & (gone >= latest)).sum():,}")


# ---- count -------------------------------------------------------------------------------------------------------

REPLACEMENTS = None
LATEST = GONE = None
GROUPS = None
WORDS = True
GROUP_YEARS_FROM = 2020


def load_groups(path: Path = GROUPS_FILE):
    return {name: frozenset(words) for name, words in json.loads(path.read_text(encoding="utf-8")).items()}


def init_worker(work: str, groups_path: str = str(GROUPS_FILE), words: bool = True):
    global REPLACEMENTS, LATEST, GONE, GROUPS, WORDS
    REPLACEMENTS = load_replacements()
    GROUPS = load_groups(Path(groups_path))
    WORDS = words
    LATEST = np.load(Path(work) / "latest.npy", mmap_mode="r")
    GONE = np.load(Path(work) / "gone.npy", mmap_mode="r")


def text_of(node):
    return "".join(node.itertext()) if node is not None else ""


def abstract_of(article):
    abstract = article.find("MedlineCitation/Article/Abstract")
    if abstract is None:
        return ""
    return " ".join(text_of(part).strip() for part in abstract.iter("AbstractText")).strip()


def clean(text: str) -> str:
    for keys, subs in REPLACEMENTS:
        if all(key in text for key in keys):
            for pattern, repl in subs:
                text = pattern.sub(repl, text)
    return text


def count_one(job):
    order, path = job  # order 0: a baseline file; k > 0: update file k
    totals = Counter()
    counts = {year: Counter() for year in YEARS}
    groups = {year: Counter() for year in YEARS}
    kept = dropped = 0
    for kind, elem in articles(path):
        if kind != "article":
            continue
        pmid = pmid_of(elem)
        if not pmid:
            continue
        # counted once, in its latest version, unless deleted after that
        if LATEST[pmid] != order or GONE[pmid] > LATEST[pmid]:
            continue
        art = elem.find("MedlineCitation/Article")
        if art is None:
            continue
        lang = art.find("Language")
        if lang is None or lang.text != "eng":
            dropped += 1
            continue
        abstract = abstract_of(elem)
        if not (250 < len(abstract) < 4000):
            dropped += 1
            continue
        cut = abstract.find("ABSTRACT TRUNCATED AT")
        if cut != -1:
            abstract = abstract[: cut - 1]
        tail = abstract[-2:]
        if not any(mark in tail for mark in ".?!"):
            dropped += 1
            continue
        pub = art.find("Journal/JournalIssue/PubDate")
        date = " ".join((child.text or "") for child in pub) if pub is not None else ""
        found = YEAR.search(date)
        if not found:
            dropped += 1
            continue
        year = int(found.group(1))
        if year not in counts:
            continue
        title = text_of(art.find("ArticleTitle"))
        totals[year] += 1
        kept += 1
        if any(notice in title for notice in TITLE_NOTICES) or title == "Retraction":
            continue
        tokens = set(TOKEN.findall(clean(abstract).lower()))
        if WORDS:
            counts[year].update(tokens)
        for name, members in GROUPS.items():
            if not members.isdisjoint(tokens):
                groups[year][name] += 1
    return (path.name, totals, {year: dict(c) for year, c in counts.items() if c},
            {year: dict(c) for year, c in groups.items() if c}, kept, dropped)


def run_count(pubmed: Path, work: Path, workers: int):
    base, upd = files_in_order(pubmed)
    jobs = [(0, path) for path in base] + [(k + 1, path) for k, path in enumerate(upd)]
    names = list(load_groups())
    totals = Counter()
    groups = {year: Counter() for year in YEARS}
    file_years = {}
    # one row per word, one column per year; grown as new words come in
    vocab: dict[str, int] = {}
    table = np.zeros((1 << 21, len(YEARS)), dtype=np.int64)
    started = time.time()
    kept_all = dropped_all = 0
    with ProcessPoolExecutor(workers, initializer=init_worker, initargs=(str(work),)) as pool:
        for done, (name, tot, cnt, grp, kept, dropped) in enumerate(pool.map(count_one, jobs, chunksize=1), 1):
            totals.update(tot)
            file_years[name] = {str(y): n for y, n in sorted(tot.items())}
            for year, c in grp.items():
                groups[year].update(c)
            for year, c in cnt.items():
                ids = [vocab.setdefault(word, len(vocab)) for word in c]
                if len(vocab) > table.shape[0]:
                    grown = np.zeros((max(len(vocab), 2 * table.shape[0]), len(YEARS)), dtype=np.int64)
                    grown[: table.shape[0]] = table
                    table = grown
                np.add.at(table[:, YEARS.index(year)], np.array(ids, dtype=np.int64), np.fromiter(c.values(), dtype=np.int64, count=len(c)))
            kept_all += kept
            dropped_all += dropped
            if done % 50 == 0 or done == len(jobs):
                print(f"{done}/{len(jobs)} {name} kept {kept_all:,} dropped {dropped_all:,} words {len(vocab):,} {time.time() - started:,.0f}s", flush=True)
    table = table[: len(vocab)]
    n_docs = sum(totals[y] for y in YEARS)
    keep = table.sum(axis=1) >= MIN_DF * n_docs
    words = sorted((w for w, i in vocab.items() if keep[i]))
    out = work / "yearly-counts-2026.csv.gz"
    with gzip.open(out, "wt", encoding="utf-8", newline="") as handle:
        handle.write("word," + ",".join(map(str, YEARS)) + "\n")
        for word in words:
            handle.write(word + "," + ",".join(str(v) for v in table[vocab[word]]) + "\n")
        handle.write("," + ",".join(str(totals[year]) for year in YEARS) + "\n")
    with open(work / "group-counts.csv", "w", encoding="utf-8", newline="") as handle:
        handle.write("group," + ",".join(map(str, YEARS)) + "\n")
        for group in names:
            handle.write(group + "," + ",".join(str(groups[year][group]) for year in YEARS) + "\n")
        handle.write("total," + ",".join(str(totals[year]) for year in YEARS) + "\n")
    with open(work / "totals.pkl", "wb") as handle:
        pickle.dump(dict(totals), handle)
    (work / "file-years.json").write_text(json.dumps(file_years, indent=0), encoding="utf-8")
    print(f"wrote {out}: {len(words):,} of {len(vocab):,} words (min_df {MIN_DF}); abstracts per year: "
          + ", ".join(f"{y} {totals[y]:,}" for y in YEARS))


def run_groups(pubmed: Path, work: Path, groups_path: Path, workers: int):
    base, upd = files_in_order(pubmed)
    file_years = json.loads((work / "file-years.json").read_text(encoding="utf-8"))
    wanted = lambda path: any(int(y) >= GROUP_YEARS_FROM for y in file_years.get(path.name, {}))
    jobs = [(0, path) for path in base if wanted(path)] + [(k + 1, path) for k, path in enumerate(upd) if wanted(path)]
    names = list(load_groups(groups_path))
    years = [y for y in YEARS if y >= GROUP_YEARS_FROM]
    totals = Counter()
    groups = {year: Counter() for year in YEARS}
    started = time.time()
    with ProcessPoolExecutor(workers, initializer=init_worker, initargs=(str(work), str(groups_path), False)) as pool:
        for done, (name, tot, _, grp, kept, dropped) in enumerate(pool.map(count_one, jobs, chunksize=1), 1):
            totals.update(tot)
            for year, c in grp.items():
                groups[year].update(c)
            if done % 50 == 0 or done == len(jobs):
                print(f"{done}/{len(jobs)} {name} {time.time() - started:,.0f}s", flush=True)
    out = work / f"group-counts-{groups_path.stem}.csv"
    with open(out, "w", encoding="utf-8", newline="") as handle:
        handle.write("group," + ",".join(map(str, years)) + "\n")
        for group in names:
            handle.write(group + "," + ",".join(str(groups[year][group]) for year in years) + "\n")
        handle.write("total," + ",".join(str(totals[year]) for year in years) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    step, pubmed, work = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    if step == "groups":
        run_groups(pubmed, work, Path(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 10)
        raise SystemExit
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    if step == "index":
        build_index(pubmed, work, workers)
    elif step == "count":
        run_count(pubmed, work, workers)
    else:
        raise SystemExit(__doc__)
