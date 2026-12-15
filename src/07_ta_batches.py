"""Title-and-abstract screening batches. Run: PYTHONPATH=src python src/07_ta_batches.py [collect]

With "collect", reads both passes strictly (every id once), applies vio.review.ta_outcome and writes
data/screening/ta_outcome.csv and data/screening/ta_kept.csv.

Batches hold abstracts, so they stay in data_raw/screening/batches/. The id list is committed; readers see neither the
id list nor the other pass's decisions.
"""
import csv
import json
import random
import textwrap
from pathlib import Path

from vio.review import SEED
from vio.screen import make_batches

ROOT = Path(__file__).resolve().parents[1]
OUT, RAW = ROOT / "data" / "screening", ROOT / "data_raw" / "screening" / "batches"
MAX_CHARS = 170_000


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    records = [json.loads(line) for line in open(ROOT / "data_raw" / "search" / "records.jsonl", encoding="utf-8")]
    records.sort(key=lambda r: r["key"])
    random.Random(SEED).shuffle(records)
    ids, start, first = [], 0, 1
    if (OUT / "ids.csv").exists():  # later hand-search records: new batches after the existing ones, ids continue
        old = list(csv.DictReader(open(OUT / "ids.csv", encoding="utf-8")))
        done = {r["key"] for r in old}
        records = [r for r in records if r["key"] not in done]
        ids = [(r["batch"], r["id"], r["key"]) for r in old]
        start, first = len(old), int(old[-1]["batch"][1:]) + 1
    batches = make_batches(records, "T", MAX_CHARS)
    batches = [[(f"T{start + k + 1:04d}", r) for k, (_, r) in enumerate(b, sum(map(len, batches[:j])))]
               for j, b in enumerate(batches)]
    for number, batch in enumerate(batches, first):
        lines = []
        for rid, r in batch:
            ids.append((f"T{number:02d}", rid, r["key"]))
            lines += [f"### {rid}", "T: " + " ".join(r["title"].split())]
            lines += textwrap.wrap("A: " + (" ".join(r["abstract"].split()) or "(no abstract)"), 400)
        (RAW / f"T{number:02d}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(OUT / "ids.csv", "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows([("batch", "id", "key")] + ids)
    print(len(ids), "records;", len(batches), "new batches")


def collect_passes():
    import pandas as pd
    from vio.review import ta_outcome
    from vio.screen import collect
    ids = pd.read_csv(OUT / "ids.csv")
    stopped = pd.read_csv(OUT / "stopped.csv") if (OUT / "stopped.csv").exists() else pd.DataFrame(
        columns=["pass", "batch", "note"])
    decided = {}
    for n in (1, 2):
        gone = set(stopped[stopped["pass"] == n]["batch"])
        decided[n] = collect(OUT / f"ta_pass{n}", ids[~ids.batch.isin(gone)].id)
    out = ta_outcome(decided[1], decided[2], list(ids.id))
    ids["pass1"], ids["pass2"] = ids.id.map(decided[1]), ids.id.map(decided[2])
    ids["outcome"] = ids.id.map(out)
    ids.to_csv(OUT / "ta_outcome.csv", index=False)
    ids[ids.outcome == "include"][["batch", "id", "key"]].to_csv(OUT / "ta_kept.csv", index=False)
    print(ids.outcome.value_counts().to_dict(), "| agreement",
          round((ids.pass1 == ids.pass2).mean(), 3))


if __name__ == "__main__":
    import sys
    collect_passes() if sys.argv[1:] == ["collect"] else main()
