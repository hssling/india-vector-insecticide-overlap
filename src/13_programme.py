"""Programme-guidance check (Table 3): for each vector x molecule-or-class pair the programme recommends, the
documented resistance in that vector in the 10 years before the search (collection start year), nationally and in the
operational area; history pairs listed apart without counts. Run: PYTHONPATH=src python src/13_programme.py
"""
from pathlib import Path

import pandas as pd

from vio.programme import load_pairs, match

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def main():
    pairs = load_pairs(ROOT / "data" / "ncvbdc_guidance.csv")
    tests = pd.read_csv(OUT / "tests.csv", dtype=str).fillna("")
    search_year = int(pd.read_csv(OUT / "search_log.csv", dtype=str)["date"].str[:4].astype(int).max())
    counts = match(pairs, tests, search_year)
    extra = pairs[["target_level", "life_stage", "operational_states", "monitoring_rule", "source_id", "page"]]
    t3 = pd.concat([counts.reset_index(drop=True), extra.reset_index(drop=True)], axis=1)
    t3.insert(0, "layer", ["sand fly" if v.startswith("Phlebotomus") else "mosquito" for v in t3["vector"]])
    t3["window"] = f"collection start {search_year - 10}-{search_year}"
    t3 = t3.sort_values(["layer", "status"], kind="stable").reset_index(drop=True)
    t3.to_csv(OUT / "table3.csv", index=False)
    cur = t3[t3.status == "current"]
    print(len(t3), "pairs;", int((cur.resistant_tests > 0).sum()), "current pairs with documented resistance;",
          f"window {search_year - 10}-{search_year}")


if __name__ == "__main__":
    main()
