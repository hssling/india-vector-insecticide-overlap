"""Open full text of the records kept at title and abstract. Run: PYTHONPATH=src python src/09_fulltext.py

Texts go to data_raw/fulltext/<key>.txt; data/fulltext/status.csv records the source of each; not_obtained.csv lists
the rest for the author, who may place PDFs in data_raw/fulltext_author/<key>.pdf (key with ":" as "_") at any time;
a re-run picks them up.
"""
import json
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from vio.fetch import http_get
from vio.fulltext import _file_name, fetch

ROOT = Path(__file__).resolve().parents[1]
IDCONV = "https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/?format=json&ids={}"


def pmcids(pmids):
    out = {}
    pmids = [p for p in pmids if p]
    for i in range(0, len(pmids), 150):
        data = json.loads(http_get(IDCONV.format(quote(",".join(pmids[i:i + 150])))))
        out.update({r["pmid"]: r.get("pmcid", "") for r in data.get("records", []) if r.get("pmid")})
    return out


def main():
    kept = pd.read_csv(ROOT / "data" / "screening" / "ta_kept.csv")
    recs = pd.read_csv(ROOT / "data" / "search" / "records.csv", dtype=str).fillna("").set_index("key")
    rows = kept.join(recs, on="key")
    rows["pmid"] = rows["pmid"].str.split(".").str[0]
    pmc = pmcids(list(rows["pmid"]))
    raw, author = ROOT / "data_raw" / "fulltext", ROOT / "data_raw" / "fulltext_author"
    raw.mkdir(parents=True, exist_ok=True)
    author.mkdir(parents=True, exist_ok=True)
    out = []
    for r in rows.to_dict("records"):
        record = dict(key=r["key"], pmcid=pmc.get(r["pmid"], ""))
        cached = raw / f"{_file_name(r['key'])}.txt"
        if cached.exists() and not (author / f"{_file_name(r['key'])}.pdf").exists():
            text, source = cached.read_text(encoding="utf-8"), "cached"
        else:
            text, source = fetch(record, http_get, author)
            if text:
                cached.write_text(text, encoding="utf-8")
        out.append(dict(id=r["id"], key=r["key"], pmid=r["pmid"], pmcid=record["pmcid"], source=source,
                        chars=len(text or "")))
    status = pd.DataFrame(out)
    old = pd.read_csv(ROOT / "data" / "fulltext" / "status.csv") if (ROOT / "data" / "fulltext" /
                                                                      "status.csv").exists() else None
    if old is not None:  # a cached text keeps the source it was first fetched from
        prev = old.set_index("key")["source"]
        status["source"] = [prev.get(k, s) if s == "cached" else s for k, s in zip(status.key, status.source)]
    (ROOT / "data" / "fulltext").mkdir(exist_ok=True)
    status.to_csv(ROOT / "data" / "fulltext" / "status.csv", index=False)
    miss = status[status.source == "not_obtained"].join(recs[["title", "year", "journal", "doi"]], on="key")
    miss[["id", "key", "title", "journal", "year", "doi"]].to_csv(ROOT / "data" / "fulltext" / "not_obtained.csv",
                                                                index=False)
    print(status.source.value_counts().to_dict())


if __name__ == "__main__":
    main()
