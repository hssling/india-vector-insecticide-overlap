"""Full-text extraction rows (docs/EXTRACTION_FORM.md): two passes reconciled, eligibility applied, status recomputed.

Each pass writes one CSV per batch with the columns in COLUMNS: one `paper` row per paper (test_type = "paper", with
the screening fields and the reader's eligibility and reason) and one row per test.
"""
import re

import pandas as pd

from vio.evidence import _author, eligible, record_key, status_of
from vio.review import reconcile

PAPER_FIELDS = ["india", "english", "review", "conference_abstract", "preprint", "multi_country", "india_separable",
                "field_population", "cross_resistance", "agri_household_use", "eligibility", "reason"]
TEST_FIELDS = ["species", "vector_layer", "active", "concentration", "diagnostic", "exposure_min", "holding_h", "state",
               "district", "year", "n_tested", "mortality", "control", "rr50", "author_status", "mechanism_tested",
               "mechanism_found", "q_control_reported", "q_abbott", "q_n_adequate", "q_standard", "q_source_stated"]
COLUMNS = ["paper", "test_type"] + PAPER_FIELDS + [f for f in TEST_FIELDS if f not in PAPER_FIELDS] + ["notes"]
COMPARED_PAPER = ["eligibility"]
COMPARED_TEST = ["year", "diagnostic", "n_tested", "mortality", "control", "rr50", "author_status", "state"]
NUMERIC = ["exposure_min", "holding_h", "year", "n_tested", "mortality", "control", "rr50"]
FREE = {"notes", "reason", "author_status", "mechanism_found"}
LISTS = {"state", "district", "mechanism_tested", "active"}  # several values separated by ";"
SHORT = 50  # longest real code seen: "bacillus thuringiensis israelensis IPS-82"
YES = ("yes", "y", "true", "1")


def _canon(value):
    text = "" if pd.isna(value) else str(value).strip()
    if text.lower() == "nan" or value is None:
        return ""
    try:
        number = float(text)
    except ValueError:
        return text
    return str(int(number)) if number.is_integer() else ("%f" % number).rstrip("0").rstrip(".")


def _clean(frame):
    out = frame.reindex(columns=COLUMNS).fillna("").astype(str)
    for name in COLUMNS:
        out[name] = out[name].map(_canon)
    return out


def split(frame):
    frame = _clean(frame)
    paper = frame.test_type.str.lower().eq("paper")
    return frame[paper].reset_index(drop=True), frame[~paper].reset_index(drop=True)


def _num(value):
    try:
        return float(value)
    except ValueError:
        return float("inf")


def _keyed(tests):
    """Key = paper and record key without the year (compared as a value instead); tests sharing a key are numbered in order of mortality, then number tested, then
    resistance ratio (not reading order, which shifts when one reader writes an extra row)."""
    tests = tests.copy()
    tests["key"] = [r["paper"] + "|" + "|".join(record_key(dict(r, year=""))) for r in tests.to_dict("records")]
    order = pd.DataFrame({c: tests[c].map(_num) for c in ("mortality", "n_tested", "rr50")})
    tests = tests.assign(**{"_" + c: order[c] for c in order}).sort_values(
        ["key", "_mortality", "_n_tested", "_rr50"], kind="stable")
    tests["key"] = tests["key"] + "#" + (tests.groupby("key").cumcount() + 1).astype(str)
    return tests.drop(columns=["_mortality", "_n_tested", "_rr50"]).sort_index()


def _verdicts(frame):
    out = frame.copy()
    out["author_status"] = [(_author(v) or v) if v else "" for v in out.author_status]
    return out


def reconcile_passes(pass1, pass2):
    """(agreed papers, agreed tests, paper disagreements, test disagreements). Tests are matched on paper and the
    record key (a repeated key in one pass is numbered in reading order); numbers are compared as numbers."""
    p1, t1 = split(pass1)
    p2, t2 = split(pass2)
    p1, p2 = p1.assign(key=p1.paper, present="yes"), p2.assign(key=p2.paper, present="yes")
    t1, t2 = _keyed(t1).assign(present="yes"), _keyed(t2).assign(present="yes")
    cols = ["key", "present"] + COLUMNS
    agreed_p, dis_p = reconcile(p1[cols], p2[cols], ["key"], ["present"] + COMPARED_PAPER)
    agreed_t, dis_t = reconcile(_verdicts(t1[cols]), _verdicts(t2[cols]), ["key"], ["present"] + COMPARED_TEST)
    keep = lambda agreed, source: source[source.key.isin(agreed.key)].drop(  # noqa: E731
        columns="present").reset_index(drop=True)
    return keep(agreed_p, p1), keep(agreed_t, t1), dis_p, dis_t


def to_disagreements(dis_papers, dis_tests):
    """One row per disagreement: key, field, pass1, pass2. A test found by one pass only is field "row"."""
    out = []
    for dis, fields in ((dis_papers, COMPARED_PAPER), (dis_tests, COMPARED_TEST)):
        for row in dis.to_dict("records"):
            only1, only2 = row.get("present_2", "") == "", row.get("present", "") == ""
            if only1 or only2:
                out.append(dict(key=row["key"], field="row", pass1="present" if only1 else "",
                                pass2="present" if only2 else ""))
                continue
            for f in fields:
                a, b = _canon(row.get(f, "")), _canon(row.get(f + "_2", ""))
                if a.lower() != b.lower():
                    out.append(dict(key=row["key"], field=f, pass1=a, pass2=b))
    return pd.DataFrame(out, columns=["key", "field", "pass1", "pass2"])


def check_adjudicated(disagreements, log):
    """Every disagreement has a decision and a reason in the adjudication log."""
    done = {(k, f) for k, f, d, r in zip(log.key, log.field, log.decision, log.reason) if str(d) and str(r)}
    missing = [(k, f) for k, f in zip(disagreements.key, disagreements.field) if (k, f) not in done]
    if missing:
        raise ValueError(f"{len(missing)} disagreements not adjudicated, e.g. {missing[:3]}")


def _yes(value):
    return str(value).strip().lower() in YES


def apply_eligibility(papers, tests):
    """The reader's eligibility, then `vio.evidence.eligible` on each test with the paper's screening fields. A paper
    stays in only if at least one of its tests is eligible; an excluded paper keeps no tests."""
    papers, tests = papers.copy(), tests.copy()
    keep_tests, verdict = [], {}
    for p in papers.to_dict("records"):
        if p["eligibility"].lower() != "include":
            verdict[p["paper"]] = ("exclude", p["reason"] or "reader_excluded")
            continue
        study = dict(india=_yes(p["india"]), english=p["english"] == "" or _yes(p["english"]),
                     review=_yes(p["review"]), conference_abstract=_yes(p["conference_abstract"]),
                     multi_country=_yes(p["multi_country"]), india_separable=_yes(p["india_separable"]),
                     cross_resistance=_yes(p["cross_resistance"]))
        mine = tests[tests.paper == p["paper"]]
        reasons, ok = [], []
        for idx, t in mine.iterrows():
            field = _yes(t["field_population"]) if t["field_population"] else _yes(p["field_population"])
            good, why = eligible(dict(study, vector=t["species"], test_type=t["test_type"], field_population=field))
            (ok.append(idx) if good else reasons.append(why))
        if ok:
            verdict[p["paper"]] = ("include", "")
            keep_tests += ok
        else:
            paper_ok, paper_why = eligible(dict(study, vector="Anopheles", test_type="who_tube",
                                                field_population=True))
            why = paper_why if not paper_ok else (reasons[0] if reasons else "no_eligible_test")
            verdict[p["paper"]] = ("exclude", why)
    papers["eligibility"] = papers.paper.map(lambda k: verdict[k][0])
    papers["reason"] = papers.paper.map(lambda k: verdict[k][1])
    return papers, tests.loc[keep_tests].reset_index(drop=True)


def _status_input(row):
    out = {k: (None if v == "" else v) for k, v in row.items()}
    for name in ("mortality", "control", "rr50"):
        out[name] = None if out.get(name) is None else float(out[name])
    return out


def with_status(tests):
    tests = tests.copy()
    pairs = [status_of(_status_input(r)) for r in tests.to_dict("records")]
    tests["status"] = [s or "" for s, _ in pairs]
    tests["status_source"] = [h for _, h in pairs]
    return tests


def free_text_cells(frame):
    """(row, column) of cells that should hold a short code or number but hold prose."""
    bad = []
    for i, row in enumerate(frame.reindex(columns=COLUMNS).fillna("").astype(str).to_dict("records")):
        for name, value in row.items():
            if name in FREE:
                continue
            parts = value.split(";") if name in LISTS else [value]
            if any(len(p.strip()) > SHORT for p in parts):
                bad.append((i, name))
    return bad


REFS = re.compile(r"^\s*(references|literature cited|bibliography|reference)\s*$", re.I | re.M)


def trim(text):
    """Cut the reference list of a PDF text: the last 'References' heading in the second half of the text."""
    found = [m.start() for m in REFS.finditer(text) if m.start() > len(text) / 2]
    return text[:found[-1]] if found else text


def pack(sized, limit):
    """Batches of keys in order, each under `limit` characters; a paper is never split (a longer one is alone)."""
    batches, current, size = [], [], 0
    for key, n in sized:
        if current and size + n > limit:
            batches.append(current)
            current, size = [], 0
        current.append(key)
        size += n
    return batches + ([current] if current else [])


def combine(agreed_papers, agreed_tests, adjudicated):
    """Final rows: for every paper the re-reading agent settled, its rows replace both passes; others stay agreed."""
    adj_p, adj_t = split(adjudicated)
    orphans = set(adj_t.paper) - set(adj_p.paper)
    if orphans:
        raise ValueError(f"adjudicated tests with no paper row: {sorted(orphans)[:3]}")
    settled = set(adj_p.paper)
    papers = pd.concat([_clean(agreed_papers[~agreed_papers.paper.isin(settled)]), adj_p], ignore_index=True)
    tests = pd.concat([_clean(agreed_tests[~agreed_tests.paper.isin(settled)]), adj_t], ignore_index=True)
    return papers.drop_duplicates("paper"), tests


MIN_CHARS = 1000  # a shorter text is a notice or a front page only, with no tests


def readable(status, pre_read):
    """Keys whose full text goes to the readers: obtained, at least MIN_CHARS long, and not decided before reading
    (data/extraction/pre_read.csv: retracted papers and the notices about them)."""
    decided = set(pre_read.key)
    ok = (status.source != "not_obtained") & (status.chars.astype(int) >= MIN_CHARS) & ~status.key.isin(decided)
    return list(status[ok].key)


def row_log(disagreements, settled):
    """Log rows for tests only one reader wrote: "keep" when the re-reader's settled rows contain that test (same
    paper and record key without the year), otherwise "drop"."""
    _, tests = split(settled)
    have = set(_keyed(tests).key) if len(tests) else set()
    rows = disagreements[disagreements.field == "row"].copy()
    rows["decision"] = ["keep" if k in have else "drop" for k in rows.key]
    rows["reason"] = "settled from the full text: the re-reader's rows for this paper " + rows.decision.map(
        {"keep": "include this test", "drop": "do not include this test"})
    return rows.reset_index(drop=True)


def override_eligibility(papers, tests, overrides):
    """Eligibility set by the author's check (data/verification/eligibility_overrides.csv: paper, eligibility, reason,
    note; DEV-11). An excluded paper keeps no tests. A paper not in `papers` raises ValueError."""
    papers, tests = papers.copy(), tests.copy()
    for o in overrides.fillna("").to_dict("records"):
        hit = papers["paper"] == o["paper"]
        if not hit.any():
            raise ValueError(f"override names an unknown paper: {o['paper']}")
        papers.loc[hit, ["eligibility", "reason"]] = [o["eligibility"], o["reason"]]
        if o["eligibility"] != "include":
            tests = tests[tests["paper"] != o["paper"]]
    return papers, tests.reset_index(drop=True)
