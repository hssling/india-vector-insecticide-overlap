"""Current State names for the evidence map: renamed States take their present name, and a district of a State that
was later split counts in the State it lies in today (data/state_moves.csv, one row per district met in the tests)."""
import pandas as pd

RENAMED = {"orissa": "Odisha", "uttaranchal": "Uttarakhand", "pondicherry": "Puducherry"}


def _clean(text):
    return " ".join(str(text or "").split())


def load_moves(path):
    return pd.read_csv(path, dtype={"split_year": int})


def current_state(state, district, year, moves):
    """The State a test place lies in today. The district decides for split States whatever the collection year
    (a 1998 test in Dhanbad, then Bihar, counts in Jharkhand); year is accepted for callers that pass it."""
    name = _clean(state)
    name = RENAMED.get(name.lower(), name)
    place = _clean(district).lower()
    if place and len(moves):
        hit = moves[(moves["district"].str.strip().str.lower() == place)
                    & (moves["old_state"].str.strip().str.lower() == name.lower())]
        if len(hit):
            return hit.iloc[0]["new_state"]
    return name


def current_states(states, district, year, moves):
    """A ';'-joined States cell, each part mapped with each of the row's districts (a pooled row over Dhanbad and
    Patna, "Bihar", lies in Jharkhand and Bihar today), sorted and without repeats."""
    districts = [d for d in str(district or "").split(";") if d.strip()] or [None]
    parts = {current_state(s, d, year, moves) for s in str(states or "").split(";") if s.strip() for d in districts}
    return ";".join(sorted(p for p in parts if p))
