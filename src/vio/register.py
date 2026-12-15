"""Which actives are approved for public health, sold for households and registered on crops; and their IRAC group."""
import csv
import re

import fitz
import pandas as pd

ACTIVE_KINDS = ("active", "biological", "garbled")  # study 24 kinds; a garbled name keeps study 24's best reading
SECTION_USE = [("PUBLIC HEALTH", "public_health"), ("HOUSE HOLD", "household"), ("HOUSEHOLD", "household"),
               ("RODENTICIDE", "rodenticide")]
NOT_FOOD = {"non_food", "public health", "public health/household", "not_grown_in_india", ""}
# A crop-section "crop" that is a pest or a place is not a crop claim. Read from study 24's crop_key (where study 24
# keeps "public health"), not its stratum (DEV-3).
NON_CROP = {"public health", "public health/household", "building", "empty godowns", "rodent control site",
            "mosquito breeding habitat"}
# A table heading that study 24's parser carried as a row's target (e.g. PDF p. 88): not a claim in any sector (DEV-3).
HEADINGS = {"pest", "name of pest", "name of insect/pest", "target pest", "purpose and target pest", "species",
            "use / recommendation", "sr. no."}
NOT_COUNTED = {"rodenticide": "rodenticide", "synergist": "synergist"}  # class_name -> exclusion reason
FORMULATION = re.compile(r"\b(WP|WDG|WG|EC|EW|SC|CS|GR|SL|ULV|LV|AS|RTU|DP|VP|LLIN)\b")


def _key(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def load_aliases(path, extra=None):
    """Printed name (lower case, stripped) -> (active or "", study 24 kind). extra: further CSVs of the same layout."""
    out = {}
    for p in [path] + list(extra or []):
        with open(p, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                out[r["name_raw"].strip().lower()] = (r["iso_name"].strip(), r["kind"].strip())
    return out


def load_irac(path):
    """active -> (irac_group, class_name)."""
    with open(path, encoding="utf-8") as fh:
        return {r["active"]: (r["irac_group"], r["class_name"]) for r in csv.DictReader(fh)}


def actives_in(actives_raw, aliases):
    """(actives, dropped tokens) for one printed actives cell; an unknown name raises KeyError, never drops."""
    actives, dropped = [], []
    for token in (t.strip() for t in str(actives_raw).split("+")):
        if not token:
            continue
        active, kind = aliases[token.lower()]
        if kind in ACTIVE_KINDS and active:
            actives.append(active)
        else:
            dropped.append(token)
    return sorted(set(actives)), dropped


def sector(section, pclass):
    """public_health, household or crop for an insecticide row of study 24; None for other pesticide classes."""
    if pclass not in ("insecticide", "bio_insecticide"):
        return None
    upper = str(section).upper()
    if "PUBLIC HEALTH" in upper:
        return "public_health"
    if "HOUSEHOLD" in upper:
        return "household"
    return "crop"


def load_crop_map(path):
    """Study 24 crop lookup: printed crop (exact, and "~" + letters and digits) -> {stratum, food}."""
    out = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            stratum = r["stratum"].strip()
            entry = {"stratum": stratum, "key": r["crop_key"].strip(), "food": r["crop_key"].strip() not in ("", "unresolved")
                     and stratum not in NOT_FOOD}
            out[r["name_raw"]] = entry
            out.setdefault("~" + _key(r["name_raw"]), entry)
    return out


def _crop(crop_raw, crops):
    return crops.get(crop_raw) or crops.get("~" + _key(crop_raw)) or {"stratum": "", "key": "", "food": False}


def formulation_types(texts):
    """Formulation types printed in product names, e.g. "EC; WP; net"; "other" when none is recognised."""
    found = set()
    for text in texts:
        if re.search(r"\bnets?\b|LLIN", str(text), re.I):
            found.add("net")
        found |= {m for m in FORMULATION.findall(str(text)) if m != "LLIN"}
    return "; ".join(sorted(found, key=lambda x: (x == "net", x))) or "other"


def parse_ph_list(pdf_path, aliases=None):
    """CIB&RC public-health list: one row per formulation and active (sr, formulation, use, page, active_raw, active).

    The active is left empty when no aliases are given."""
    entries, use = [], None
    for page_no, page in enumerate(fitz.open(pdf_path), 1):
        for line in (l.strip() for l in page.get_text().splitlines()):
            if not line or line.startswith(("Sr No", "Formulation registered", "INSECTICIDES REGISTERED",
                                            "HOUSEHOLD/ PUBLIC", "(As on", "APPROVED FORMULATION OF SOLO")):
                continue
            header = re.match(r"^(?:[A-C]\.\s+|APPROVED FORMULATION OF COMBINATION)", line)
            if header:
                use = next(u for word, u in SECTION_USE if word in line.upper())
                continue
            numbered = re.match(r"^(\d{1,3})\.?(?:\s+(.*))?$", line)
            if numbered and (not entries or int(numbered[1]) == entries[-1]["sr"] + 1):
                entries.append(dict(sr=int(numbered[1]), formulation=(numbered[2] or "").strip(), use=use,
                                    page=page_no))
            elif entries:
                entries[-1]["formulation"] = (entries[-1]["formulation"] + " " + line).strip()
    rows = []
    for e in entries:
        for part in e["formulation"].split("+"):
            name = re.split(r"\s\d|\s\(|\s0", " " + part.strip(), maxsplit=1)[0].strip()
            row = dict(e, active_raw=name, active="")
            if aliases is not None:
                active, kind = aliases[name.lower()]
                row["active"] = active if kind in ACTIVE_KINDS else ""
            rows.append(row)
    return pd.DataFrame(rows, columns=["sr", "formulation", "use", "page", "active_raw", "active"])


def parse_irac(pdf_path, names):
    """name -> (IRAC group, page) as printed in the classification table of IRAC v11.5; names not found are absent.

    The latest group or sub-group code printed before the name's first appearance in the table is its group."""
    text, codes = "", []
    for page_no, page in enumerate(fitz.open(pdf_path), 1):
        lines = page.get_text().splitlines()
        if not any("Main Group and Primary Site" in l for l in lines):
            continue
        for line in lines[2:]:  # page number and running title
            line = line.strip()
            if re.fullmatch(r"(?:\d{1,2}[A-H]?|UN[A-Z]?)\s*\*?", line):  # "UN*": unknown mode of action
                codes.append((len(text), line.rstrip("* "), page_no))
            text += line if line.endswith("-") else line + " "  # a name broken after its hyphen is rejoined
    out = {}
    for name in names:
        found = re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text, re.I)
        if found:
            before = [c for c in codes if c[0] <= found.start()]
            if before:
                out[name] = (before[-1][1], before[-1][2])
    return out


def _classified(claims, aliases, irac, crops):
    """(row_id, sector, active or token, product, crop, reason) for every active mention; reason "" = counted."""
    for _, c in claims.iterrows():
        where = sector(c["section"], c["pclass"])
        if not where:
            continue
        actives, dropped = actives_in(c["actives"], aliases)
        for token in dropped:
            yield c["row_id"], where, token, c, "not_an_active"
        heading = " ".join(str(c["crop_raw"]).split()).lower() in HEADINGS
        for active in actives:
            reason = NOT_COUNTED.get(irac.get(active, ("", ""))[1], "")
            if not reason and heading:
                reason = "heading_artefact"
            elif not reason and where == "crop" and _crop(c["crop_raw"], crops).get("key", "") in NON_CROP:
                reason = "non_crop_target"
            yield c["row_id"], where, active, c, reason


def register_log(claims, aliases, irac, crops):
    """Every mention not counted in the overlap register, with the reason (the supplement lists them)."""
    return pd.DataFrame([dict(row_id=r, sector=w, item=i, product_raw=c["product_raw"], crop_raw=c["crop_raw"],
                              reason=why) for r, w, i, c, why in _classified(claims, aliases, irac, crops) if why],
                        columns=["row_id", "sector", "item", "product_raw", "crop_raw", "reason"])


def overlap(claims, ph_list, aliases, irac, crops):
    """One row per counted active: IRAC group; public-health, household and crop status; formulation types of the
    public-health products; crop products, distinct product-crop uses, crops and food use. Rodenticides and
    synergists are not counted; crop-section claims against a pest or place are not crop claims (register_log)."""
    rec = {}

    def get(active):
        return rec.setdefault(active, dict(public_health=False, household=False, crop=False, ph_forms=set(),
                                           products=set(), uses=set(), crops=set(), food_crop=False))

    for _, where, active, c, reason in _classified(claims, aliases, irac, crops):
        if reason:
            continue
        r = get(active)
        r[where] = True
        if where == "crop":
            r["products"].add(_key(c["product_raw"]))
            r["uses"].add((_key(c["product_raw"]), _key(c["crop_raw"])))
            r["crops"].add(_key(c["crop_raw"]))
            r["food_crop"] |= _crop(c["crop_raw"], crops)["food"]
        elif where == "public_health":
            r["ph_forms"].add(str(c["product_raw"]))
    for _, p in ph_list.iterrows():
        cls = irac.get(p["active"], ("", ""))[1]
        if p["active"] and p["use"] in ("public_health", "household") and cls not in NOT_COUNTED:
            r = get(p["active"])
            r[p["use"]] = True
            if p["use"] == "public_health":
                r["ph_forms"].add(p["formulation"])
    rows = []
    for active, r in rec.items():
        group, cls = irac.get(active, ("", ""))
        rows.append(dict(active=active, irac_group=group, class_name=cls, public_health=r["public_health"],
                         household=r["household"], crop=r["crop"],
                         ph_formulation_types=formulation_types(r["ph_forms"]) if r["ph_forms"] else "",
                         crop_products=len(r["products"]), crop_uses=len(r["uses"]), n_crops=len(r["crops"]),
                         food_crop=r["food_crop"]))
    return pd.DataFrame(rows).sort_values("active").reset_index(drop=True)
