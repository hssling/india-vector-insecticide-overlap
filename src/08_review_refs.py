"""Primary studies cited by the excluded reviews of insecticide resistance in Indian vectors (analysis plan: reviews
are excluded and their primary studies screened instead). Reference lists come from Europe PMC. Cited records not
already among the records are added as hand-search records and screened in new batches.
Run after 07_ta_batches.py collect: PYTHONPATH=src python src/08_review_refs.py
"""
import json
from pathlib import Path

import pandas as pd

from vio.fetch import EUTILS, http_get
from vio.search import Record, dedupe, parse_pubmed, records_table

ROOT = Path(__file__).resolve().parents[1]
# screened ids of the excluded reviews whose subject is insecticide resistance in Indian vectors
REVIEWS = ["T0007", "T0424", "T0459", "T0816", "T0859", "T1022", "T1045"]
REFS = "https://www.ebi.ac.uk/europepmc/webservices/rest/MED/{}/references?format=json&pageSize=1000&page={}"


def references(pmid):
    out, page = [], 1
    while True:
        data = json.loads(http_get(REFS.format(pmid, page)))
        batch = (data.get("referenceList") or {}).get("reference", [])
        out += batch
        if len(out) >= int(data.get("hitCount", 0)) or not batch:
            return out
        page += 1


def main():
    data, raw = ROOT / "data" / "search", ROOT / "data_raw" / "search"
    ids = pd.read_csv(ROOT / "data" / "screening" / "ids.csv").set_index("id")
    recs = pd.read_csv(data / "records.csv", dtype=str).fillna("").set_index("key")
    records = [Record(**{**r, "sources": set(r["sources"])}) for r in map(json.loads, open(raw / "records.jsonl",
                                                                                         encoding="utf-8"))]
    known = {r.pmid for r in records if r.pmid}
    log, new_pmids, cited_no_pmid = [], set(), []
    for rid in REVIEWS:
        key = ids.loc[rid, "key"]
        pmid = recs.loc[key, "pmid"].split(".")[0]
        if not pmid:
            log.append(dict(review_id=rid, review_key=key, pmid="", cited=0, cited_pmids=0, new=0,
                            note="no PMID: reference list not available from Europe PMC"))
            continue
        refs = references(pmid)
        pmids = {r["id"] for r in refs if r.get("source") == "MED" and r.get("id")}
        new = pmids - known - new_pmids
        new_pmids |= new
        cited_no_pmid += [dict(review_id=rid, citation=" ".join(str(r.get(k, "")) for k in
                                                                   ("authorString", "title", "journalAbbreviation",
                                                                    "pubYear")).strip())
                          for r in refs if not (r.get("source") == "MED" and r.get("id"))]
        log.append(dict(review_id=rid, review_key=key, pmid=pmid, cited=len(refs), cited_pmids=len(pmids),
                        new=len(new), note=""))
    added = []
    ordered = sorted(new_pmids)
    for i in range(0, len(ordered), 200):
        added += parse_pubmed(http_get(f"{EUTILS}efetch.fcgi?db=pubmed&retmode=xml&id={','.join(ordered[i:i + 200])}"))
    added += [Record("", "", "", c["citation"], "", "", "", set()) for c in cited_no_pmid if c["citation"]]
    for r in added:
        r.sources = {"mosquito_handsearch_reviews"}
    pd.DataFrame(log).to_csv(data / "review_refs_log.csv", index=False)
    pd.DataFrame(cited_no_pmid).to_csv(data / "review_refs_no_pmid.csv", index=False)
    old = pd.read_csv(data / "hand_search.csv") if (data / "hand_search.csv").exists() else pd.DataFrame()
    pd.concat([old, pd.DataFrame([dict(route="review_refs", citation=r.title, pmid=r.pmid, doi=r.doi, year=r.year)
                                  for r in added])]).to_csv(data / "hand_search.csv", index=False)
    merged = dedupe(records + added)
    with open(raw / "records.jsonl", "w", encoding="utf-8") as fh:
        for r in merged:
            fh.write(json.dumps({**r.__dict__, "sources": sorted(r.sources)}, ensure_ascii=False) + "\n")
    records_table(merged).to_csv(data / "records.csv", index=False)
    print(pd.DataFrame(log).to_string(), f"\nadded {len(added)}; cited without PMID {len(cited_no_pmid)}; "
                                         f"records now {len(merged)}")


if __name__ == "__main__":
    main()
