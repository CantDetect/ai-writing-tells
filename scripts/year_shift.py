"""Why 2024 has fewer abstracts here than in Kobak et al.'s data: the year of an article in PubMed is the year of its
journal issue, and an article published online ahead of print first carries its online date there. When it is later
placed in an issue, the record is revised and its year can move to the next one. Kobak et al. counted the 2025
baseline (records as of late 2024); this repository counts the 2026 baseline plus a year of update files, so many
abstracts their data put in 2024 sit in 2025 here.

This script counts, for the abstracts kept here in 2023 to 2026, the year of their electronic publication
(<ArticleDate DateType="Electronic">). It applies the same filters as count_pubmed.py and checks that it keeps exactly
as many abstracts per file and year as the count did (work/file-years.json).

usage: python year_shift.py <pubmed dir> <work dir> <out.csv> [workers]
"""

import csv, json, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import count_pubmed as cp

YEARS = (2023, 2024, 2025, 2026)


def shift_one(job):
    order, path = job
    table, totals = Counter(), Counter()
    for kind, elem in cp.articles(path):
        if kind != "article":
            continue
        pmid = cp.pmid_of(elem)
        if not pmid or cp.LATEST[pmid] != order or cp.GONE[pmid] > cp.LATEST[pmid]:
            continue
        art = elem.find("MedlineCitation/Article")
        if art is None:
            continue
        lang = art.find("Language")
        if lang is None or lang.text != "eng":
            continue
        abstract = cp.abstract_of(elem)
        if not (250 < len(abstract) < 4000):
            continue
        cut = abstract.find("ABSTRACT TRUNCATED AT")
        if cut != -1:
            abstract = abstract[: cut - 1]
        if not any(mark in abstract[-2:] for mark in ".?!"):
            continue
        pub = art.find("Journal/JournalIssue/PubDate")
        date = " ".join((child.text or "") for child in pub) if pub is not None else ""
        found = cp.YEAR.search(date)
        if not found:
            continue
        year = int(found.group(1))
        if year not in cp.YEARS:
            continue
        totals[year] += 1
        if year not in YEARS:
            continue
        online = art.find("ArticleDate[@DateType='Electronic']/Year")
        table[(year, int(online.text) if online is not None and online.text and online.text.isdigit() else 0)] += 1
    return path.name, table, totals


def main():
    pubmed, work, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    file_years = json.loads((work / "file-years.json").read_text(encoding="utf-8"))
    base, upd = cp.files_in_order(pubmed)
    jobs = [(0, p) for p in base] + [(k + 1, p) for k, p in enumerate(upd)]
    jobs = [(o, p) for o, p in jobs if any(str(y) in file_years.get(p.name, {}) for y in YEARS)]
    table, mismatched = Counter(), []
    with ProcessPoolExecutor(workers, initializer=cp.init_worker, initargs=(str(work), str(cp.GROUPS_FILE), False)) as pool:
        for name, part, totals in pool.map(shift_one, jobs, chunksize=1):
            table.update(part)
            expected = {int(y): n for y, n in file_years.get(name, {}).items()}
            if dict(totals) != expected:
                mismatched.append(name)
    if mismatched:
        raise SystemExit(f"filters disagree with the count in {len(mismatched)} files, e.g. {mismatched[:3]}")
    online_years = sorted({o for _, o in table})
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["issue_year"] + [f"online_{o}" if o else "online_unknown" for o in online_years] + ["total"])
        for year in YEARS:
            row = [table[(year, o)] for o in online_years]
            writer.writerow([year] + row + [sum(row)])
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
