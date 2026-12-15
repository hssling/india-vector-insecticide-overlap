"""Reported national consumption, all uses (DPPQS table 10) for every public-health or household active of the overlap
register, its 2021-22 to 2024-25 change, and imports (DPPQS table 7) only from rows naming the active alone.
Imports are never added to consumption. Run: PYTHONPATH=src python src/04_consumption.py
"""
from pathlib import Path

import pandas as pd

from vio.dppqs import _parts, change, consumption, read_table, resolve_names
from vio.register import load_aliases

ROOT = Path(__file__).resolve().parents[1]
DATA, RAW, OUT = ROOT / "data", ROOT / "data_raw", ROOT / "outputs"


def main():
    aliases = load_aliases(DATA / "study24" / "pesticide_synonyms.csv",
                           [DATA / "ph_list_aliases.csv", DATA / "dppqs_aliases.csv"])
    ov = pd.read_csv(OUT / "overlap.csv")
    actives = sorted(ov[ov.public_health | ov.household].active)
    use = read_table(RAW / "dppqs_pesticidewise_consumption_2021-26.xlsx")
    consumption(use, aliases, actives).to_csv(OUT / "consumption.csv", index=False)
    change(use, aliases, actives).to_csv(OUT / "change.csv", index=False)
    imp_aliases = load_aliases(DATA / "study24" / "pesticide_synonyms.csv",
                               [DATA / "ph_list_aliases.csv", DATA / "dppqs_aliases.csv",
                                DATA / "dppqs_import_aliases.csv"])
    imports = read_table(RAW / "dppqs_import_2021-26.xlsx")
    single = imports[[len(_parts(n)) == 1 for n in imports["name"]]]
    imp = consumption(single, imp_aliases, actives, checked=())
    names = resolve_names(imports, imp_aliases, checked=())
    pd.DataFrame([dict(name=n, group=g) for n, g in imports.drop_duplicates("name")[["name", "group"]].itertuples(
        index=False) if not names[n]]).to_csv(OUT / "imports_unassigned_names.csv", index=False)
    imp[["active", "year", "tonnes", "status", "provisional"]].to_csv(OUT / "imports.csv", index=False)


if __name__ == "__main__":
    main()
