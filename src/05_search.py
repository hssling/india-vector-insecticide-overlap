"""Run the four registered searches once (analysis plan v1.0). Run: PYTHONPATH=src python src/05_search.py

Identifiers, titles and counts go to data/search/records.csv and outputs/search_log.csv; abstracts stay in
data_raw/search/records.jsonl. A database that returns fewer records than it reports stops the run.
"""
import datetime as dt
import json
from pathlib import Path

import pandas as pd

from vio.fetch import http_get, search_europepmc, search_pubmed
from vio.queries import build_queries
from vio.search import dedupe, records_table, size_rule_applies

ROOT = Path(__file__).resolve().parents[1]
RUNNERS = {"pubmed": search_pubmed, "europepmc": search_europepmc}


def main():
    queries = build_queries(ROOT / "data" / "search" / "evidence_map.yaml")
    raw = ROOT / "data_raw" / "search"
    raw.mkdir(parents=True, exist_ok=True)
    found, log, today = [], [], dt.date.today().isoformat()
    for query_id, query in queries.items():
        database = query_id.split("_")[1]
        records = RUNNERS[database](query, http_get)
        for record in records:
            record.sources = {query_id}
        found += records
        log.append(dict(query_id=query_id, database=database, query=query, retrieved=len(records), date=today))
        print(query_id, len(records), flush=True)
    merged = dedupe(found)
    with open(raw / "records.jsonl", "w", encoding="utf-8") as fh:
        for r in merged:
            fh.write(json.dumps({**r.__dict__, "sources": sorted(r.sources)}, ensure_ascii=False) + "\n")
    records_table(merged).to_csv(ROOT / "data" / "search" / "records.csv", index=False)
    pd.DataFrame(log).to_csv(ROOT / "outputs" / "search_log.csv", index=False)
    print(f"{len(found)} found, {len(merged)} after merging; size rule applies: {size_rule_applies(len(merged))}")


if __name__ == "__main__":
    main()
