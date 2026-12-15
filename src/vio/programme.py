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


def match(pairs, tests, search_year, window=10):
    """One row per pair: resistant tests and States reporting them, nationally and in the operational area (NaN where
    the guidance names no area). Counted: tests of the pair's life stage, collection start year from
    search_year - window, status "resistant" whatever set it (computed, author or CDC as reported). History pairs
    (molecules the programme has replaced) are listed with no counts. Vectors match on the expanded species name."""
    recent = tests[(tests["year"].astype(int) >= search_year - window) & (tests["status"] == "resistant")].copy()
    recent["_vector"] = [species_unit(str(v))[0].lower() for v in recent["vector"]]
    out = []
    for p in pairs.to_dict("records"):
        row = dict(vector=p["vector"], target=p["target"], intervention=p["intervention"], status=p["status"],
                   basis=p["basis"], resistant_tests=float("nan"), states_resistant=float("nan"),
                   area_resistant_tests=float("nan"), area_states_resistant=float("nan"))
        if p["status"] != "current":
            out.append(row)
            continue
        vector = species_unit(p["vector"])[0].lower()
        mine = recent[recent["_vector"].str.startswith(vector) & (recent["life_stage"] == p["life_stage"])]
        column = "irac_group" if p["target_level"] == "class" else "active"
        mine = mine[mine[column] == p["target"]]
        states = set().union(*map(_states, mine["states"])) if len(mine) else set()
        row.update(resistant_tests=len(mine), states_resistant=len(states))
        area = _states(p["operational_states"])
        if area:
            inside = mine[[bool(_states(s) & area) for s in mine["states"]]]
            row["area_resistant_tests"] = len(inside)
            row["area_states_resistant"] = len(set().union(*map(_states, inside["states"])) & area) if len(
                inside) else 0
        out.append(row)
    return pd.DataFrame(out)
