"""Open full text of the records kept at title and abstract. Run: PYTHONPATH=src python src/09_fulltext.py

Texts go to data_raw/fulltext/<key>.txt; data/fulltext/status.csv records the source of each; not_obtained.csv lists
the rest for the author, who may place PDFs in data_raw/fulltext_author/<key>.pdf (key with ":" as "_") at any time;
a re-run picks them up.
"""
import json
import threading
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from vio.fetch import http_get

GET = lambda url: http_get(url, tries=2, timeout=45)  # noqa: E731 - a hanging server must not stall the run
GET_BYTES = lambda url: http_get(url, tries=2, timeout=60, raw=True)  # noqa: E731
from vio.fulltext import _file_name, fetch

ROOT = Path(__file__).resolve().parents[1]
IDCONV = "https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/?format=json&ids={}"


def pmcids(pmids):
    out = {}
    pmids = [p for p in pmids if p]
    for i in range(0, len(pmids), 150):
        data = json.loads(http_get(IDCONV.format(quote(",".join(pmids[i:i + 150])))))
        out.update({str(r["pmid"]): r.get("pmcid", "") for r in data.get("records", []) if r.get("pmid")})
    return out


STATUS = ROOT / "data" / "fulltext" / "status.csv"
WORKERS = 6


class Breaker:
    """A getter that stops asking one host after `limit` failures in a row (it then fails at once for that host)."""

    def __init__(self, get, host, limit=5):
        self.get, self.host, self.limit, self.fails, self.lock = get, host, limit, 0, threading.Lock()

    def __call__(self, url):
        if not url.startswith(self.host):
            return self.get(url)
        if self.fails >= self.limit:
            raise urllib.error.URLError(f"{self.host} skipped after {self.limit} failures in a row")
        try:
            reply = self.get(url)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError):
            with self.lock:
                self.fails += 1
            raise
        with self.lock:
            self.fails = 0
        return reply


def _sources():
    """key -> source of a text fetched in an earlier run (a cached text keeps the source it was first fetched from)."""
    if not STATUS.exists():
        return {}
    old = pd.read_csv(STATUS, dtype=str).fillna("")
    return {k: v for k, v in zip(old.key, old.source) if v != "not_obtained"}


def _write(out, recs):
    status = pd.DataFrame(out)
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    status.to_csv(STATUS, index=False)
    miss = status[status.source == "not_obtained"].join(recs[["title", "year", "journal", "doi"]], on="key")
    miss[["id", "key", "title", "journal", "year", "doi"]].to_csv(STATUS.parent / "not_obtained.csv", index=False)
    return status


def main():
    kept = pd.read_csv(ROOT / "data" / "screening" / "ta_kept.csv")
    recs = pd.read_csv(ROOT / "data" / "search" / "records.csv", dtype=str).fillna("").set_index("key")
    rows = kept.join(recs, on="key").fillna("")
    rows["pmid"] = rows["pmid"].str.split(".").str[0]
    pmc = pmcids(list(rows["pmid"]))
    raw, author = ROOT / "data_raw" / "fulltext", ROOT / "data_raw" / "fulltext_author"
    done = _sources()
    raw.mkdir(parents=True, exist_ok=True)
    author.mkdir(parents=True, exist_ok=True)
    get = Breaker(GET, "https://www.ebi.ac.uk/")

    def one(r):
        record = dict(key=r["key"], pmcid=pmc.get(r["pmid"], ""), pmid=r["pmid"], doi=r.get("doi", ""))
        cached = raw / f"{_file_name(r['key'])}.txt"
        if cached.exists() and not (author / f"{_file_name(r['key'])}.pdf").exists():
            text, source = cached.read_text(encoding="utf-8"), done.get(r["key"], "cached")
        else:
            text, source = fetch(record, get, author, GET_BYTES, ROOT / "data_raw" / "fulltext_oa")
            if text:
                cached.write_text(text, encoding="utf-8")
        return dict(id=r["id"], key=r["key"], pmid=r["pmid"], pmcid=record["pmcid"], source=source,
                    chars=len(text or ""))

    out = []
    with ThreadPoolExecutor(WORKERS) as pool:
        for row in pool.map(one, rows.to_dict("records")):
            out.append(row)
            if len(out) % 25 == 0:
                _write(out, recs)
                print(len(out), flush=True)
    status = _write(out, recs)
    print(status.source.value_counts().to_dict())


if __name__ == "__main__":
    main()
