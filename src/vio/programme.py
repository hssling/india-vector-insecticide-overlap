"""Programme-guidance check: for each molecule or class the programme recommends for a vector, the documented
resistance in that vector in the last 10 years, nationally and inside the operational area where the guidance names one.
It reports documented resistance, not programme failure."""
import pandas as pd

from vio.evidence import species_unit

BASES = ("programme guidance", "CIB&RC approval")
COLUMNS = ["vector", "target", "target_level", "intervention", "life_stage", "operational_states", "source_id", "page",
           "vector_source", "monitoring_rule", "status", "basis"]


def load_pairs(path):
    return pd.read_csv(path, dtype=str).fillna("")[COLUMNS]


def _states(value):
    return {" ".join(s.split()).lower() for s in str(value).split(";") if s.strip()}


def _recent(tests, search_year, window, statuses=("resistant",)):
    year = pd.to_numeric(tests["year"], errors="coerce")  # a test with no stated year is never counted
    recent = tests[(year >= search_year - window) & tests["status"].isin(statuses)].copy()
    recent["_vector"] = [species_unit(str(v))[0].lower() for v in recent["vector"]]
    return recent


def _mine(p, recent):
    vector = species_unit(p["vector"])[0].lower()
    mine = recent[recent["_vector"].str.startswith(vector) & (recent["life_stage"] == p["life_stage"])]
    column = "irac_group" if p["target_level"] == "class" else "active"
    return mine[mine[column] == p["target"]]


def rows_behind(pairs, tests, search_year, window=10):
    """The test rows counted in match()'s resistant_tests for the current pairs (each row once)."""
    recent = _recent(tests, search_year, window)
    picked = [_mine(p, recent) for p in pairs.to_dict("records") if p["status"] == "current"]
    index = sorted(set().union(*[set(m.index) for m in picked])) if picked else []
    return tests.loc[index]


def match(pairs, tests, search_year, window=10):
    """One row per pair: resistant tests and States reporting them, nationally and in the operational area (NaN where
    the guidance names no area), with window_tests (every classed test of the pair in the window) as denominator. Counted: tests of the pair's life stage, collection start year from
    search_year - window (a blank year is never counted), status "resistant" whatever set it (computed, author or CDC
    as reported; author- and CDC-based counts are given beside the total). History pairs
    (molecules the programme has replaced) are listed with no counts. Vectors match on the expanded species name."""
    recent = _recent(tests, search_year, window)
    classed = _recent(tests, search_year, window, ("resistant", "possible", "susceptible"))
    out = []
    for p in pairs.to_dict("records"):
        row = dict(vector=p["vector"], target=p["target"], intervention=p["intervention"], status=p["status"],
                   basis=p["basis"], resistant_tests=float("nan"), states_resistant=float("nan"),
                   area_resistant_tests=float("nan"), area_states_resistant=float("nan"), author_based=float("nan"),
                   cdc_based=float("nan"), window_tests=float("nan"), area_window_tests=float("nan"))
        if p["status"] != "current":
            out.append(row)
            continue
        mine, every = _mine(p, recent), _mine(p, classed)
        row["window_tests"] = len(every)
        states = set().union(*map(_states, mine["states"])) if len(mine) else set()
        source = mine["status_source"].fillna("") if "status_source" in mine else pd.Series("", index=mine.index)
        row.update(resistant_tests=len(mine), states_resistant=len(states),
                   author_based=int(source.str.contains("author").sum()), cdc_based=int(source.str.contains("cdc").sum()))
        area = _states(p["operational_states"])
        if area:
            inside = mine[[bool(_states(s) & area) for s in mine["states"]]]
            row["area_resistant_tests"] = len(inside)
            row["area_window_tests"] = sum(bool(_states(s) & area) for s in every["states"])
            row["area_states_resistant"] = len(set().union(*map(_states, inside["states"])) & area) if len(
                inside) else 0
        out.append(row)
    return pd.DataFrame(out)
