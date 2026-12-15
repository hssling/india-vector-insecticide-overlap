"""DPPQS pesticide-wise consumption (table 10): reported national consumption, all uses together.

The table cannot separate crop, public-health and household use. A molecule with no row is "not reported", never 0;
a reported 0 stays 0. Mixtures count at full product weight for each active they name.
"""
import re

import openpyxl
import pandas as pd

YEAR = re.compile(r"^(\d{4}-\d{2})\s*(\*?)$")
PROVISIONAL = "2025-26"  # the source marks it as taken from kharif-season inputs
CHECKED_GROUPS = ("i", "bp", "r", "misc")  # names in these groups must all resolve


def read_table(path):
    """One row per table row and year (ported unchanged from study 29). Blank, "NR" or text is not reported."""
    rows = list(openpyxl.load_workbook(path, data_only=True).active.iter_rows(values_only=True))
    head = next(i for i, r in enumerate(rows) if "Pesticides" in [str(c).strip() for c in r])
    years = {j: m for j, c in enumerate(rows[head]) if (m := YEAR.match(str(c).strip()))}
    name_at = [str(c).strip() for c in rows[head]].index("Pesticides")
    out = []
    for number, row in enumerate(rows[head + 1:], head + 2):
        if not str(row[0]).strip().rstrip(".").isdigit() or not row[name_at]:
            continue
        for j, match in years.items():
            try:
                value, reported = float(row[j]), True
            except (TypeError, ValueError):
                value, reported = float("nan"), False
            out.append({"row": number, "name": str(row[name_at]).strip(), "group": str(row[name_at + 1] or ""),
                        "year": match[1], "value": value, "reported": reported,
                        "provisional": bool(match[2]) or match[1] == PROVISIONAL})
    return pd.DataFrame(out)


def _parts(name):
    return [p.strip() for p in re.split(r"\+|,(?!\d)", name) if p.strip()]


def resolve_names(table, aliases, checked=CHECKED_GROUPS):
    """Printed row name -> its actives. An unknown name in an insecticide, bio-pesticide, rodenticide or
    miscellaneous row raises KeyError; elsewhere it resolves to no active. checked=() leaves every unknown name
    unassigned (the import table, read only for the actives a row names alone)."""
    out = {}
    for name, group in table.drop_duplicates("name")[["name", "group"]].itertuples(index=False):
        actives = []
        for part in _parts(name):
            hit = aliases.get(part.lower())
            if hit is None:
                if group.strip().lower() in checked:
                    raise KeyError(f"DPPQS name not resolved: {part!r} in {name!r}")
                continue
            if hit[1] in ("active", "biological", "garbled") and hit[0]:
                actives.append(hit[0])
        out[name] = sorted(set(actives))
    return out


def _by_active(table, aliases, actives, checked=CHECKED_GROUPS):
    names = resolve_names(table, aliases, checked)
    return pd.DataFrame([{**r, "active": a, "mixture": len(_parts(r["name"])) > 1}
                         for r in table.to_dict("records") for a in names[r["name"]] if a in actives],
                        columns=list(table.columns) + ["active", "mixture"])


def consumption(table, aliases, actives, checked=CHECKED_GROUPS):
    """active x year: tonnes (rows naming it, summed), status reported / zero / not reported, combination_only,
    provisional. Every requested active and table year appears, with or without a row."""
    rows = _by_active(table, aliases, actives, checked)
    years = sorted(table["year"].unique())
    provisional = table.groupby("year")["provisional"].max().to_dict()
    out = []
    for active in actives:
        mine = rows[rows["active"] == active]
        only_mix = bool(len(mine)) and bool(mine["mixture"].all())
        for year in years:
            rows_year = mine[mine["year"] == year]
            cell = rows_year[rows_year["reported"]]
            missing = int((~rows_year["reported"].astype(bool)).sum())
            tonnes = cell["value"].sum() if len(cell) else float("nan")
            # zero only when every row naming the active reports zero; an unreported row could hide use
            status = ("not reported" if not len(cell) or (tonnes == 0 and missing)
                      else "zero" if tonnes == 0 else "reported")
            out.append(dict(active=active, year=year, tonnes=tonnes, status=status, rows_not_reported=missing,
                            combination_only=only_mix, provisional=bool(provisional[year])))
    return pd.DataFrame(out)


def change(table, aliases, actives, first="2021-22", last="2024-25"):
    """Change between two years on the rows reported in both, so a gap cannot look like a rise or a fall."""
    rows = _by_active(table, aliases, actives)
    out = []
    for active in actives:
        mine = rows[rows["active"] == active]
        wide = mine.pivot_table(index="row", columns="year", values="value", aggfunc="first").reindex(
            columns=[first, last])
        both = wide.dropna()
        a, b = (both[first].sum(), both[last].sum()) if len(both) else (float("nan"),) * 2
        out.append(dict(active=active, first_t=a, last_t=b, rows_matched=len(both),
                        rows_unmatched=len(wide) - len(both)))
    return pd.DataFrame(out)
