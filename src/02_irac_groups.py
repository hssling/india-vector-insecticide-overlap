"""Write data/irac_groups.csv: the IRAC group of every active in the study 24 insecticide rows and the CIB&RC
public-health list. Groups are read from the IRAC v11.5 table; OVERRIDES covers names printed differently there or not
there (non-insecticides get group "none" and say what they are). Run: python src/02_irac_groups.py
"""
import csv
from pathlib import Path

import pandas as pd

from vio.register import actives_in, load_aliases, parse_irac, parse_ph_list, sector

ROOT = Path(__file__).resolve().parents[1]
CLASS = {"1A": "carbamate", "1B": "organophosphate", "2A": "cyclodiene organochlorine", "2B": "phenylpyrazole",
         "3A": "pyrethroid", "3B": "DDT/methoxychlor", "4A": "neonicotinoid", "4C": "sulfoximine",
         "4D": "butenolide", "4E": "mesoionic", "4F": "pyridylidene", "5": "spinosyn", "6": "avermectin/milbemycin",
         "7A": "juvenile hormone analogue", "7C": "pyriproxyfen", "11A": "Bacillus thuringiensis",
         "11B": "Lysinibacillus sphaericus", "13": "uncoupler (pyrrole)", "15": "benzoylurea", "16": "buprofezin", "31": "baculovirus"}
IRAC_P = "IRAC v11.5 "
OVERRIDES = {  # active: (group, class, source)
    "bacillus thuringiensis var. israelensis": ("11A", "", "override: IRAC v11.5 p.11 lists B. thuringiensis subsp. israelensis"),
    "bacillus thuringiensis var. kurstaki": ("11A", "", "override: IRAC v11.5 p.11 lists B. thuringiensis subsp. kurstaki"),
    "bacillus thuringiensis var. galleriae": ("11A", "", "override: IRAC v11.5 p.11 group 11A (B. thuringiensis)"),
    "d-allethrin": ("3A", "", "override: allethrin isomer; IRAC v11.5 p.9 lists the allethrins in 3A"),
    "s-bioallethrin": ("3A", "", "override: IRAC v11.5 p.9 lists 'Bioallethrin S-cyclopentenyl isomer' in 3A"),
    "fluvalinate": ("3A", "", "override: IRAC v11.5 p.9 lists tau-fluvalinate in 3A"),
    "metofluthrin": ("3A", "", "override: pyrethroid not listed in IRAC v11.5; classed with the pyrethroids"),
    "renofluthrin": ("3A", "", "override: pyrethroid not listed in IRAC v11.5; classed with the pyrethroids"),
    "thiocyclam hydrogen oxalate": ("14", "nereistoxin analogue", "override: IRAC v11.5 p.11 lists thiocyclam in 14"),
    "helicoverpa armigera nucleopolyhedrovirus": ("31", "", "override: IRAC v11.5 p.15 lists Helicoverpa armigera NPV"),
    "spodoptera litura nucleopolyhedrovirus": ("31", "", "override: IRAC v11.5 p.15 group 31 (NPVs)"),
    "metarhizium anisopliae": ("UNF", "fungal agent", "override: IRAC v11.5 p.17 group UNF (Metarhizium)"),
    "isaria fumosorosea": ("UNF", "fungal agent", "override: IRAC v11.5 p.17 lists Paecilomyces fumosoroseus in UNF"),
    "lecanicillium lecanii": ("UNF", "fungal agent", "override: entomopathogenic fungus; IRAC group UNF"),
    "paecilomyces lilacinus": ("none", "nematicide (fungal)", "override: nematophagous fungus, not an insecticide"),
    "verticillium chlamydosporium": ("none", "nematicide (fungal)", "override: nematophagous fungus"),
    "bacillus firmus": ("none", "nematicide (bacterial)", "override: nematicide"),
    "cyclobutrifluram": ("none", "nematicide", "override: nematicide"),
    "fluensulfone": ("none", "nematicide", "override: nematicide"),
    "fluopyram": ("none", "fungicide/nematicide", "override: not in IRAC"),
    "piperonyl butoxide": ("none", "synergist", "override: synergist, not an insecticide"),
    "gossyplure": ("none", "pheromone", "override: pheromone"),
    "metaldehyde": ("none", "molluscicide", "override: molluscicide"),
    "carbon tetrachloride": ("none", "fumigant", "override: fumigant not in IRAC"),
    "ethylene dichloride": ("none", "fumigant", "override: fumigant not in IRAC"),
    "pseudomonas fluorescens": ("none", "biofungicide", "override: biocontrol agent"),
    "trichoderma harzianum": ("none", "biofungicide", "override: biocontrol agent"),
    "trichoderma viride": ("none", "biofungicide", "override: biocontrol agent"),
}
for name in ("azoxystrobin", "carbendazim", "carboxin", "hexaconazole", "isoprothiolane", "kresoxim-methyl",
             "pyraclostrobin", "tebuconazole", "thiram"):
    OVERRIDES[name] = ("none", "fungicide", "override: fungicide partner in a combination product")
for name in ("barium carbonate", "brodifacoum", "bromadiolone", "coumatetralyl", "flocoumafen", "zinc phosphide"):
    OVERRIDES[name] = ("none", "rodenticide", "override: rodenticide")


def actives():
    aliases = load_aliases(ROOT / "data" / "study24" / "pesticide_synonyms.csv", [ROOT / "data" / "ph_list_aliases.csv"])
    claims = pd.read_csv(ROOT / "data" / "study24" / "label_claims_raw.csv", dtype=str).fillna("")
    names = set()
    for _, c in claims.iterrows():
        if sector(c["section"], c["pclass"]):
            names |= set(actives_in(c["actives"], aliases)[0])
    ph = parse_ph_list(ROOT / "data_raw" / "cib_public_health_list.pdf", aliases)
    return sorted(names | (set(ph.active) - {""}))


def main():
    names = actives()
    parsed = parse_irac(ROOT / "data_raw" / "irac_moa.pdf", names)
    rows = []
    for name in names:
        if name in OVERRIDES:
            group, cls, source = OVERRIDES[name]
        elif name in parsed:
            group, page = parsed[name]
            cls, source = "", f"{IRAC_P}p.{page}"
        else:
            raise SystemExit(f"no IRAC group for {name}: add it to OVERRIDES")
        rows.append(dict(active=name, irac_group=group, class_name=cls or CLASS.get(group, ""), source=source))
    with open(ROOT / "data" / "irac_groups.csv", "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, ["active", "irac_group", "class_name", "source"])
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "actives;", sum(r["source"].startswith("override") for r in rows), "overrides")


if __name__ == "__main__":
    main()
