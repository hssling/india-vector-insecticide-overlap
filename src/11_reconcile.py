"""Final papers and tests. Run: PYTHONPATH=src python src/11_reconcile.py

Reads the agreed rows (src/10_extract_batches.py disagreements), the re-reading agent's settled rows
(data/extraction/adjudicated/Xnn.csv: every row of each paper it settled) and its log of value decisions
(data/extraction/adjudication/Xnn.csv: key, field, pass1, pass2, decision, reason); tests only one reader wrote are
logged from the settled rows (`vio.extraction.row_log`). The whole log is written to data/extraction/adjudication.csv;
every disagreement must be in it. Then applies
`vio.evidence.eligible`, applies the verification corrections (data/verification/corrections.csv,
`vio.evidence.apply_corrections`, DEV-10), recomputes every status with `vio.evidence.status_of` and joins linked reports with
`vio.evidence.dedupe_tests`. Values that linked reports give differently are settled from data/extraction/conflicts.csv
(key, field, value, reason), which the re-reading agent writes after reading both reports (listed in the supplement
with the adjudication log).

Writes outputs/papers.csv and data/extraction/tests_reconciled.csv.
"""
from pathlib import Path

import pandas as pd

from vio.evidence import apply_corrections, dedupe_tests, record_links, drop_pooled_overlaps, life_stage
from vio.extraction import COLUMNS, apply_eligibility, override_eligibility, check_adjudicated, combine, row_log, with_status

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "data" / "extraction"


def _read(path, columns=None):
    return pd.read_csv(path, dtype=str).fillna("") if path.exists() else pd.DataFrame(columns=columns or [])


def main():
    disagreements = _read(EX / "disagreements.csv", ["key", "field", "pass1", "pass2"])
    files = sorted((EX / "adjudicated").glob("*.csv"))
    adjudicated = pd.concat([_read(f) for f in files], ignore_index=True) if files else pd.DataFrame(columns=COLUMNS)
    logs = sorted((EX / "adjudication").glob("*.csv"))
    log = pd.concat([_read(f) for f in logs] + [row_log(disagreements, adjudicated)], ignore_index=True)
    log.to_csv(EX / "adjudication.csv", index=False)
    check_adjudicated(disagreements, log)
    papers, tests = combine(_read(EX / "agreed_papers.csv"), _read(EX / "agreed_tests.csv"), adjudicated)
    papers, tests = apply_eligibility(papers, tests)
    papers, tests = override_eligibility(papers, tests, _read(ROOT / "data" / "verification" / "eligibility_overrides.csv"))  # author check, DEV-11
    corrections = _read(ROOT / "data" / "verification" / "corrections.csv")
    tests = apply_corrections(tests, corrections)
    conflicts = _read(EX / "conflicts.csv", ["key", "field", "value", "reason"])
    separate = set(conflicts[(conflicts.field == "link") & (conflicts.value == "separate")].key)
    conflicts = conflicts[conflicts.field != "link"]
    tests = record_links(dedupe_tests(with_status(drop_pooled_overlaps(tests)), separate=separate), corrections)
    pending = tests[tests.conflicts != ""]
    settled = set(zip(conflicts.key, conflicts.field))
    open_ = [(k, f) for k, fs in zip(pending.key, pending.conflicts) for f in fs.split(";") if (k, f) not in settled]
    if open_:
        pending.to_csv(EX / "conflicts_open.csv", index=False)
        raise SystemExit(f"{len(open_)} conflicts between linked reports to settle (data/extraction/conflicts_open.csv)")
    for row in conflicts.to_dict("records"):
        tests.loc[tests.key == row["key"], row["field"]] = row["value"]
    if len(conflicts):
        tests = with_status(tests.drop(columns=["status", "status_source"]))
    tests["life_stage"] = tests.test_type.map(life_stage)
    obtained = set(papers.paper)
    status = _read(ROOT / "data" / "fulltext" / "status.csv")
    pre = _read(EX / "pre_read.csv").rename(columns={"key": "paper"})
    missing = status[~status.key.isin(obtained | set(pre.paper))]
    papers = pd.concat([papers, pre, pd.DataFrame(dict(paper=missing.key, eligibility="not_obtained",
                                                       reason="full text not obtained"))], ignore_index=True)
    (ROOT / "outputs").mkdir(exist_ok=True)
    papers[["paper", "eligibility", "reason", "agri_household_use", "preprint", "multi_country"]].fillna("").to_csv(
        ROOT / "outputs" / "papers.csv", index=False)
    tests.to_csv(EX / "tests_reconciled.csv", index=False)
    print(papers.eligibility.value_counts().to_dict(), "|", len(tests), "tests;", tests.status.value_counts().to_dict())


if __name__ == "__main__":
    main()
