"""Each year's own "rare" word set, built the way Kobak et al. built theirs for 2024: the year's excess words annotated as
style words, with a frequency under 0.02. Written as a groups file for `count_pubmed.py groups`.

usage: python own_groups.py <data dir> <out groups.json>
"""

import csv, json, sys
from pathlib import Path

RARE_BELOW = 0.02

data, out = Path(sys.argv[1]), Path(sys.argv[2])
groups = {}
for year in range(2023, 2027):
    path = data / "excess" / f"excess-{year}.csv"
    if not path.exists():
        continue
    with open(path, encoding="utf-8") as handle:
        groups[f"rare_{year}"] = sorted(r["word"] for r in csv.DictReader(handle)
                                        if r["type"] == "style" and float(r["frequency"]) < RARE_BELOW)
out.write_text(json.dumps(groups, indent=1), encoding="utf-8")
print({k: len(v) for k, v in groups.items()})
