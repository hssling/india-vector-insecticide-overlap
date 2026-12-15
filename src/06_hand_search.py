"""Hand-search records (analysis plan, Inputs): the journal check and the sources cited by the WHO Malaria Threats Map
for India. Run after 05_search.py: PYTHONPATH=src python src/06_hand_search.py

Writes outputs/journal_check.csv, data/search/mtm_sources.csv and data/search/hand_search.csv, and adds the hand-search
records to data/search/records.csv (abstracts to data_raw/search/records.jsonl). Map counts are never reported.
"""
import datetime as dt
import json
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from vio.fetch import EUTILS, http_get
from vio.handsearch import mtm_sources
from vio.search import Record, dedupe, parse_pubmed, records_table

ROOT = Path(__file__).resolve().parents[1]
XMART = "https://xmart-api-public.who.int/MAL_THREATS/FACT_PREVENTION_VIEW"
JOURNALS = {"J Vector Borne Dis": (2003, 2026), "Indian J Malariol": (1947, 2002), "Indian J Med Res": (1945, 2026)}
SUSPENDED = {"Indian J Malariol": range(1964, 1981)}  # NLM catalogue: "Publication suspended 1964-1980"
NOT_REACHABLE = "no open table of contents found (journal archive online starts later)"


def journal_check():
    rows = []
    for ta, (first, last) in JOURNALS.items():
        for year in range(first, last + 1):
            term = quote(f"{ta}[ta] AND {year}[dp]")
            n = int(json.loads(http_get(f"{EUTILS}esearch.fcgi?db=pubmed&retmode=json&retmax=0&term={term}"))
                    ["esearchresult"]["count"])
            note = ("publication suspended (NLM catalogue)" if year in SUSPENDED.get(ta, ())
                    else NOT_REACHABLE if n == 0 else "")
            rows.append(dict(journal=ta, year=year, pubmed_records=n, toc_searched=False, hand_records=0, note=note))
    return pd.DataFrame(rows)


def mtm_rows():
    url, out = f"{XMART}?$filter={quote(chr(39).join(['ISO2 eq ', 'IN', '']))}", []
    while url:
        page = json.loads(http_get(url))
        out += page["value"]
        url = page.get("@odata.nextLink")
    return out


def main():
    data, raw = ROOT / "data" / "search", ROOT / "data_raw" / "search"
    journal_check().to_csv(ROOT / "outputs" / "journal_check.csv", index=False)
    records = [Record(**{**r, "sources": set(r["sources"])}) for r in map(json.loads, open(raw / "records.jsonl",
                                                                                         encoding="utf-8"))]
    rows = mtm_rows()
    (ROOT / "data_raw" / "mtm").mkdir(exist_ok=True)
    json.dump(rows, open(ROOT / "data_raw" / "mtm" / "india_prevention.json", "w", encoding="utf-8"))
    known = {r.pmid for r in records if r.pmid}
    sources = mtm_sources(rows, known)
    sources.to_csv(data / "mtm_sources.csv", index=False)
    new_pmids = sorted(set(sources[(sources.pmid != "") & ~sources.in_records].pmid))
    added = parse_pubmed(http_get(f"{EUTILS}efetch.fcgi?db=pubmed&retmode=xml&id={','.join(new_pmids)}")) \
        if new_pmids else []
    for r in added:
        r.sources = {"mosquito_handsearch_mtm"}
    no_pmid = [Record("", "", "", c, "", "", "", {"mosquito_handsearch_mtm"})
               for c in sources[sources.pmid == ""].citation]
    hand = added + no_pmid
    pd.DataFrame([dict(route="mtm", citation=r.title, pmid=r.pmid, doi=r.doi, year=r.year) for r in hand]).to_csv(
        data / "hand_search.csv", index=False)
    merged = dedupe(records + hand)
    with open(raw / "records.jsonl", "w", encoding="utf-8") as fh:
        for r in merged:
            fh.write(json.dumps({**r.__dict__, "sources": sorted(r.sources)}, ensure_ascii=False) + "\n")
    records_table(merged).to_csv(data / "records.csv", index=False)
    print(f"map rows {len(rows)}; cited sources {len(sources)}; already in records {int(sources.in_records.sum())}; "
          f"added with PMID {len(added)}; added without PMID {len(no_pmid)}; records now {len(merged)} "
          f"({dt.date.today()})")


if __name__ == "__main__":
    main()
