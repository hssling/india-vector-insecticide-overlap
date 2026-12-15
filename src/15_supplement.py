"""Supplement S1 (outputs/supp_S1.xlsx): one sheet per item listed under "Supplement" in the analysis plan.
Run: PYTHONPATH=src python src/15_supplement.py
"""
import re
from pathlib import Path

import pandas as pd

from vio import figures

ROOT = Path(__file__).resolve().parents[1]
OUT, DATA = ROOT / "outputs", ROOT / "data"
QUALITY = ["q_control_reported", "q_abbott", "q_n_adequate", "q_standard", "q_source_stated"]


def deviations():
    rows = [l for l in (ROOT / "docs" / "DEVIATIONS.md").read_text(encoding="utf-8").splitlines()
            if re.match(r"\| DEV-\d+", l)]
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    return pd.DataFrame(cells, columns=["id", "date", "change", "results seen", "reason"])


def main():
    tests = pd.read_csv(OUT / "tests.csv", dtype=str)
    papers = pd.read_csv(OUT / "papers.csv", dtype=str)
    prisma = figures.prisma_counts(ROOT)
    reasons = prisma.pop("excluded_reasons")
    prisma_rows = list(prisma.items()) + [(f"excluded: {k}", v) for k, v in reasons.items()]
    irac = pd.concat([pd.read_csv(DATA / "irac_groups.csv"), pd.read_csv(DATA / "irac_vector_extra.csv")])
    overlap = pd.read_csv(OUT / "overlap.csv")
    household = overlap[overlap.household].merge(pd.read_csv(OUT / "resistance_by_active.csv"), on="active",
                                                 how="left")
    sheets = {
        "S1.1 search strings": pd.read_csv(OUT / "search_log.csv"),
        "S1.2 journal check": pd.read_csv(OUT / "journal_check.csv"),
        "S1.3 PRISMA counts": pd.DataFrame(prisma_rows, columns=["item", "n"]),
        "S1.4 records screened": pd.read_csv(DATA / "screening" / "ta_outcome.csv"),
        "S1.5 papers": papers,
        "S1.6 test records": tests,
        "S1.7 quality appraisal": tests[["paper", "species", "active", "test_type", "year"] + QUALITY],
        "S1.8 no collection year": tests[tests["year"].isna()],
        "S1.9 conflicts settled": pd.read_csv(DATA / "extraction" / "conflicts.csv"),
        "S1.10 adjudication log": pd.read_csv(DATA / "extraction" / "adjudication.csv"),
        "S1.11 overlap register": overlap,
        "S1.12 register exclusions": pd.read_csv(OUT / "register_log.csv"),
        "S1.13 household layer": household,
        "S1.14 IRAC overrides": irac[irac["source"].str.startswith("override")],
        "S1.15 DPPQS aliases": pd.concat([pd.read_csv(DATA / "dppqs_aliases.csv"),
                                          pd.read_csv(DATA / "dppqs_import_aliases.csv")]),
        "S1.16 deviations": deviations(),
    }
    with pd.ExcelWriter(OUT / "supp_S1.xlsx", engine="openpyxl") as xl:
        pd.DataFrame({"sheet": list(sheets), "rows": [len(v) for v in sheets.values()]}).to_excel(
            xl, sheet_name="contents", index=False)
        for name, frame in sheets.items():
            frame.to_excel(xl, sheet_name=name[:31], index=False)
    print({k: len(v) for k, v in sheets.items()})


if __name__ == "__main__":
    main()
