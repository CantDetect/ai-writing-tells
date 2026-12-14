"""Download the PubMed 2026 baseline and the update files after it, each checked against NCBI's md5.

usage: python -I fetch_pubmed.py <out dir>
Files that are already there and match their md5 are skipped, so the script can be run again after a break.
"""
import hashlib, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = "https://ftp.ncbi.nlm.nih.gov/pubmed/"
out = Path(sys.argv[1])

def listing(folder):
    html = urllib.request.urlopen(ROOT + folder, timeout=120).read().decode()
    return sorted(set(re.findall(r'href="(pubmed\d+n\d+\.xml\.gz)"', html)))

def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def fetch(folder, name):
    target = out / folder / name
    target.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(6):
        try:
            want = urllib.request.urlopen(f"{ROOT}{folder}{name}.md5", timeout=120).read().decode().split("=")[-1].strip()
            if target.exists() and md5_of(target) == want:
                return "kept"
            tmp = target.with_suffix(".part")
            with urllib.request.urlopen(f"{ROOT}{folder}{name}", timeout=300) as r, open(tmp, "wb") as f:
                while block := r.read(1 << 20):
                    f.write(block)
            if md5_of(tmp) != want:
                raise ValueError("md5 mismatch")
            tmp.replace(target)
            return "got"
        except Exception as error:
            print(f"retry {name}: {error}", flush=True)
            time.sleep(10 * (attempt + 1))
    return "FAILED"

jobs = [("baseline/", n) for n in listing("baseline/")] + [("updatefiles/", n) for n in listing("updatefiles/")]
print(f"{len(jobs)} files", flush=True)
done = 0
with ThreadPoolExecutor(3) as pool:
    for (folder, name), state in zip(jobs, pool.map(lambda job: fetch(*job), jobs)):
        done += 1
        if state == "FAILED" or done % 25 == 0:
            print(f"{done}/{len(jobs)} {folder}{name} {state}", flush=True)
print("finished", flush=True)
