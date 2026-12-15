"""The single author check (DEV-2): outputs/author_check_workbook.xlsx and outputs/author_check_key.csv.
Sheets: a 10% sample (at least 50, seed 20261215) of title-abstract and of eligibility decisions; the key figures of
every study behind a "resistant" count in Table 3 and of a random 10% of the other included studies; readings the
re-readers flagged; full texts not obtained; journal options (data/journal_options.csv, if present).
Run: PYTHONPATH=src python src/16_author_check.py
"""
import math
from pathlib import Path

import pandas as pd

from vio.programme import load_pairs, rows_behind

ROOT = Path(__file__).resolve().parents[1]
OUT, DATA = ROOT / "outputs", ROOT / "data"
SEED = 20261215
FIGURES = ["paper", "species", "active", "concentration", "test_type", "state", "district", "year", "n_tested",
           "mortality", "control", "rr50", "author_status", "status", "status_source"]
MARK = ["author_mark (ok / wrong)", "author_note"]


def link(key):
    kind, _, ident = str(key).partition(":")
    return {"pmid": f"https://pubmed.ncbi.nlm.nih.gov/{ident}/", "doi": f"https://doi.org/{ident}"}.get(kind, "")


def sample(frame, share=0.10, floor=50):
    n = min(len(frame), max(floor, math.ceil(share * len(frame))))
    return frame.sample(n=n, random_state=SEED).sort_index()


def with_marks(frame):
    out = frame.copy()
    for m in MARK:
        out[m] = ""
    return out


def main():
    records = pd.read_csv(DATA / "search" / "records.csv", dtype=str).fillna("")[["key", "title", "year", "journal"]]
    ta = pd.read_csv(DATA / "screening" / "ta_outcome.csv", dtype=str).merge(records, on="key", how="left")
    papers = pd.read_csv(OUT / "papers.csv", dtype=str).fillna("").merge(records, left_on="paper", right_on="key",
                                                                          how="left")
    tests = pd.read_csv(OUT / "tests.csv", dtype=str).fillna("")
    ta_s = sample(ta)[["id", "key", "title", "year", "journal", "outcome"]].rename(columns={"outcome": "decision"})
    el = papers[papers.eligibility.isin(["include", "exclude"])]
    el_s = sample(el)[["paper", "title", "year", "journal", "eligibility", "reason"]]
    for f in (ta_s, el_s):
        f.insert(1, "link", [link(k) for k in f.iloc[:, 0 if f is el_s else 1]])
    search_year = int(pd.read_csv(OUT / "search_log.csv", dtype=str)["date"].str[:4].astype(int).max())
    behind = rows_behind(load_pairs(DATA / "ncvbdc_guidance.csv"), tests, search_year)
    t3_papers = sorted(set(behind.paper))
    t3 = behind[FIGURES]  # the rows Table 3 counts
    others = pd.Series(sorted(set(el[el.eligibility == "include"].paper) - set(t3_papers)))
    pick = others.sample(n=math.ceil(0.10 * len(others)), random_state=SEED).sort_values()
    rnd = tests[tests.paper.isin(pick) & (tests.status != "")][FIGURES]
    for f in (t3, rnd):
        f.insert(1, "link", [link(k) for k in f["paper"]])
    flagged = pd.read_csv(DATA / "extraction" / "flagged_readings.csv", dtype=str)
    missing = papers[papers.eligibility == "not_obtained"][["paper", "title", "year", "journal"]].copy()
    missing.insert(1, "link", [link(k) for k in missing["paper"]])
    missing["author_pdf_supplied (file name in data_raw/fulltext_author/)"] = ""
    readme = pd.DataFrame({"read me": [
        "One check for study 31 (DEV-2). Mark each row 'ok' or 'wrong' in author_mark; add a note where wrong.",
        "audit_screening / audit_eligibility: a 10% sample (at least 50, seed 20261215) of the decisions.",
        "key_figures_table3: every test counted as resistant in Table 3 (collection 2016 on), with its study.",
        "key_figures_random: the tests of a random 10% of the other included studies (seed 20261215).",
        "flagged_readings: judgement calls the re-readers made; mark 'ok' or give the right value.",
        "not_obtained: full texts not retrieved; supplying a PDF is optional (it is read and extracted like the rest).",
        "journals: choose one (fees and rules from official pages).",
        "If more than 5% of a stage's sampled decisions are wrong, that stage is redone after its cause is fixed.",
        "Status rule: WHO adult >= 98 susceptible, 90-97.9 possible, < 90 resistant (Abbott at 5-20% control);"
        " larval RR50 < 5 susceptible, 5-10 possible, > 10 resistant."]})
    sheets = {"read me": readme, "audit_screening": with_marks(ta_s), "audit_eligibility": with_marks(el_s),
              "key_figures_table3": with_marks(t3), "key_figures_random": with_marks(rnd),
              "flagged_readings": with_marks(flagged), "not_obtained": missing}
    if (DATA / "journal_options.csv").exists():
        sheets["journals"] = with_marks(pd.read_csv(DATA / "journal_options.csv"))
    with pd.ExcelWriter(OUT / "author_check_workbook.xlsx", engine="openpyxl") as xl:
        for name, frame in sheets.items():
            frame.to_excel(xl, sheet_name=name, index=False)
    key = pd.concat([ta_s.assign(stage="screening", item=ta_s["id"])[["stage", "item", "decision"]],
                     el_s.assign(stage="eligibility", item=el_s["paper"], decision=el_s["eligibility"])[
                         ["stage", "item", "decision"]]])
    key.to_csv(OUT / "author_check_key.csv", index=False)
    print({k: len(v) for k, v in sheets.items()}, "| Table 3 studies:", len(t3_papers), "| random:", len(pick))


if __name__ == "__main__":
    main()
