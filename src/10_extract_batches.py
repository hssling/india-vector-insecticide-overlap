"""Full-text extraction batches. Run: PYTHONPATH=src python src/10_extract_batches.py [disagreements]

Without an argument: packs the obtained full texts (reference lists cut, `vio.extraction.trim`) into batches of about
120,000 characters in data_raw/extraction/batches/Xnn.txt (texts are not redistributed) and writes the paper list to
data/extraction/batches.csv.

With "disagreements": reads both passes (data/extraction/pass{1,2}/Xnn.csv), checks that every paper of every batch
has exactly one paper row in each pass and that coded cells hold codes, and writes data/extraction/disagreements.csv
(key, field, pass1, pass2) for the re-reading agent, plus the agreed rows in data/extraction/agreed_{papers,tests}.csv.
"""
import sys
from pathlib import Path

import pandas as pd

from vio.extraction import COLUMNS, free_text_cells, pack, readable, reconcile_passes, to_disagreements, trim
from vio.fulltext import _file_name

ROOT = Path(__file__).resolve().parents[1]
OUT, RAW = ROOT / "data" / "extraction", ROOT / "data_raw" / "extraction" / "batches"
MAX_CHARS = 120_000


def batches():
    status = pd.read_csv(ROOT / "data" / "fulltext" / "status.csv", dtype=str).fillna("")
    status["chars"] = status.chars.astype(int)
    keys = readable(status, pd.read_csv(OUT / "pre_read.csv", dtype=str))
    texts = {k: trim((ROOT / "data_raw" / "fulltext" / f"{_file_name(k)}.txt").read_text(encoding="utf-8"))
             for k in keys}
    groups = pack([(k, len(t)) for k, t in texts.items()], MAX_CHARS)
    RAW.mkdir(parents=True, exist_ok=True)
    rows = []
    for n, keys in enumerate(groups, 1):
        name = f"X{n:02d}"
        body = "\n\n".join(f"### {k}\n{texts[k]}" for k in keys)
        (RAW / f"{name}.txt").write_text(body + "\n", encoding="utf-8")
        rows += [dict(batch=name, paper=k, chars=len(texts[k])) for k in keys]
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "batches.csv", index=False)
    print(len(texts), "papers;", len(groups), "batches")


def read_pass(n, plan):
    frames = []
    for name, papers in plan.groupby("batch"):
        path = OUT / f"pass{n}" / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"pass {n} has no {path.name}")
        frame = pd.read_csv(path, dtype=str).fillna("")
        missing = [c for c in COLUMNS if c not in frame.columns]
        if missing:
            raise ValueError(f"pass {n} {name}: columns missing {missing}")
        rows = frame[frame.test_type.str.lower() == "paper"].paper.value_counts()
        wrong = [p for p in papers.paper if rows.get(p, 0) != 1]
        if wrong or set(frame.paper) - set(papers.paper):
            raise ValueError(f"pass {n} {name}: paper rows wrong for {wrong or set(frame.paper) - set(papers.paper)}")
        bad = free_text_cells(frame)
        if bad:
            raise ValueError(f"pass {n} {name}: prose in coded cells {bad[:5]}")
        frames.append(frame[COLUMNS])
    return pd.concat(frames, ignore_index=True)


def disagreements():
    plan = pd.read_csv(OUT / "batches.csv", dtype=str)
    papers, tests, dis_p, dis_t = reconcile_passes(read_pass(1, plan), read_pass(2, plan))
    listed = to_disagreements(dis_p, dis_t)
    papers.to_csv(OUT / "agreed_papers.csv", index=False)
    tests.to_csv(OUT / "agreed_tests.csv", index=False)
    listed.to_csv(OUT / "disagreements.csv", index=False)
    print(len(papers), "papers and", len(tests), "tests agreed;", len(listed), "disagreements in",
          listed.key.str.split("|").str[0].nunique(), "papers")


def packs():
    """One pack per batch with disputed papers, for the re-reader: the disagreements (values to decide, and the tests
    only one reader wrote) and both readers' rows for those papers (data/extraction/packs/Xnn_*.csv)."""
    plan = pd.read_csv(OUT / "batches.csv", dtype=str)
    listed = pd.read_csv(OUT / "disagreements.csv", dtype=str).fillna("")
    listed["paper"] = listed.key.str.split("|").str[0]
    (OUT / "packs").mkdir(exist_ok=True)
    for name, papers in plan.groupby("batch"):
        mine = listed[listed.paper.isin(papers.paper)]
        if mine.empty:
            continue
        mine.drop(columns="paper").to_csv(OUT / "packs" / f"{name}_disagreements.csv", index=False)
        for n in (1, 2):
            rows = pd.read_csv(OUT / f"pass{n}" / f"{name}.csv", dtype=str).fillna("")
            rows[rows.paper.isin(mine.paper)].to_csv(OUT / "packs" / f"{name}_pass{n}.csv", index=False)
        print(name, mine.paper.nunique(), "papers,", len(mine), "disagreements")


if __name__ == "__main__":
    {"disagreements": disagreements, "packs": packs}.get((sys.argv[1:] or [""])[0], batches)()
