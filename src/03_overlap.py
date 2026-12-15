"""Overlap register run: outputs/overlap.csv (one row per counted active), outputs/register_log.csv (every mention not
counted, with its reason) and outputs/overlap_sets.csv (register membership, for Fig. 1).
Run: PYTHONPATH=src python src/03_overlap.py
"""
import json
from pathlib import Path

import pandas as pd

from vio.register import load_aliases, load_crop_map, load_irac, overlap, parse_ph_list, register_log
from vio.tables import register_counts

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "outputs"


def main():
    aliases = load_aliases(DATA / "study24" / "pesticide_synonyms.csv", [DATA / "ph_list_aliases.csv"])
    irac = load_irac(DATA / "irac_groups.csv")
    crops = load_crop_map(DATA / "study24" / "crop_map.csv")
    claims = pd.read_csv(DATA / "study24" / "label_claims_raw.csv", dtype=str).fillna("")
    ph = parse_ph_list(ROOT / "data_raw" / "cib_public_health_list.pdf", aliases)
    ov = overlap(claims, ph, aliases, irac, crops)
    OUT.mkdir(exist_ok=True)
    ov.to_csv(OUT / "overlap.csv", index=False)
    register_log(claims, aliases, irac, crops).to_csv(OUT / "register_log.csv", index=False)
    ov[["active", "public_health", "household", "crop", "food_crop"]].to_csv(OUT / "overlap_sets.csv", index=False)
    print(json.dumps(register_counts(ov)))


if __name__ == "__main__":
    main()
