"""Hand-search records: sources cited by the WHO Malaria Threats Map for India (via WHO's public xMart API). The map's
own counts are never reported; its citations only feed the record list."""
import re

import pandas as pd


def pmid_from_url(url):
    found = re.search(r"pubmed(?:\.ncbi\.nlm\.nih\.gov)?/(\d+)", str(url or ""))
    return found[1] if found else ""


def mtm_sources(rows, known_pmids):
    """One row per distinct citation: citation, url, pmid, map_rows (how many map records cite it), in_records (its PMID
    is among the search records)."""
    out = {}
    for r in rows:
        citation = " ".join(str(r.get("CITATION_LONG") or "").split())
        if not citation or citation == "NA":
            continue
        url = r.get("CITATION_URL") if r.get("CITATION_URL") not in (None, "NA") else ""
        item = out.setdefault(citation, dict(citation=citation, url=url, pmid=pmid_from_url(url), map_rows=0))
        item["map_rows"] += 1
    df = pd.DataFrame(list(out.values()), columns=["citation", "url", "pmid", "map_rows"])
    df["in_records"] = [bool(p) and p in known_pmids for p in df["pmid"]]
    return df
