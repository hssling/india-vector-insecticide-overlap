from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from vio.dppqs import change, consumption, read_table, resolve_names
from vio.register import load_aliases

ROOT = Path(__file__).resolve().parents[1]
A = load_aliases(ROOT / "data" / "study24" / "pesticide_synonyms.csv",
                 [ROOT / "data" / "ph_list_aliases.csv", ROOT / "data" / "dppqs_aliases.csv"])
YEARS = ["2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]


def book(tmp_path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    for row in [["TITLE"], ["Unit : M.T."], ["S. No.", "Pesticides", "Group"] + YEARS] + rows:
        ws.append(row)
    wb.save(tmp_path / "t.xlsx")
    return read_table(tmp_path / "t.xlsx")


def test_missing_zero_blank_and_mixture_only(tmp_path):
    t = book(tmp_path, [["1", "Malathion", "i", 600, 610, "", "NR", 500],
                        ["2", "Bacillus thuringiensis var. israelensis", "bp", 1, 0, 0, 0, 0],
                        ["3", "Lamda-cyhalothrin + Thiamethoxam", "i", 10, 11, 12, 13, 14],
                        ["Grand Total", None, None, 1, 1, 1, 1, 1]])
    out = consumption(t, A, ["malathion", "temephos", "bacillus thuringiensis var. israelensis",
                             "lambda-cyhalothrin"]).set_index(["active", "year"])
    assert (out.loc[("temephos", "2021-22"), "status"], pd.isna(out.loc[("temephos", "2021-22"), "tonnes"])) == (
        "not reported", True)
    assert out.loc[("malathion", "2023-24"), "status"] == "not reported"
    assert out.loc[("malathion", "2024-25"), "status"] == "not reported"
    assert out.loc[("malathion", "2021-22"), ["status", "tonnes"]].tolist() == ["reported", 600]
    assert out.loc[("bacillus thuringiensis var. israelensis", "2024-25"), ["status", "tonnes"]].tolist() == [
        "zero", 0]
    lam = out.loc[("lambda-cyhalothrin", "2022-23")]
    assert (lam.tonnes, bool(lam.combination_only)) == (11, True)
    assert bool(out.loc[("malathion", "2025-26"), "provisional"]) and not out.loc[("malathion", "2024-25"),
                                                                                   "provisional"]


def test_change_uses_rows_reported_in_both_years(tmp_path):
    t = book(tmp_path, [["1", "Deltamethrin", "i", 100, 0, 0, 200, 0],
                        ["2", "Deltamethrin + Buprofezin", "i", 50, 0, 0, "", 0]])
    c = change(t, A, ["deltamethrin"]).set_index("active").loc["deltamethrin"]
    assert (c.first_t, c.last_t, c.rows_matched, c.rows_unmatched) == (100, 200, 1, 1)


def test_unknown_name_in_an_insecticide_group_is_reported(tmp_path):
    t = book(tmp_path, [["1", "Unheardofmethrin", "i", 1, 1, 1, 1, 1]])
    with pytest.raises(KeyError, match="Unheardofmethrin"):
        resolve_names(t, A)


def test_every_real_insecticide_group_name_resolves():
    path = ROOT / "data_raw" / "dppqs_pesticidewise_consumption_2021-26.xlsx"
    if not path.exists():
        pytest.skip("raw source not on this machine")
    names = resolve_names(read_table(path), A)  # raises on an unknown name in groups i, bp, r, misc
    assert names["Alphamethrin"] == ["alpha-cypermethrin"] and names["Primiphos methyl"] == ["pirimiphos-methyl"]
    assert names["Bacillus Thuringiensis"] == ["bacillus thuringiensis (subspecies not stated)"]
    assert names["Others Chemical Pesticides"] == []


def test_zero_with_an_unreported_row_is_not_reported(tmp_path):
    t = book(tmp_path, [["1", "Temephos", "i", 0, 0, 0, 0, 0], ["2", "Temephos", "i", "NR", 1, 1, 1, 1]])
    out = consumption(t, A, ["temephos"]).set_index(["active", "year"])
    assert out.loc[("temephos", "2021-22"), ["status", "rows_not_reported"]].tolist() == ["not reported", 1]
    assert out.loc[("temephos", "2022-23"), ["status", "rows_not_reported"]].tolist() == ["reported", 0]


def test_import_table_can_leave_unknown_names_unassigned(tmp_path):
    t = book(tmp_path, [[1, "THIOBENC(i)", "misc", 5, 5, 5, 5, 5], [2, "MALATHN(i)", "misc", 1, 2, 3, 4, 5]])
    names = resolve_names(t, A_IMP, checked=())
    assert names["THIOBENC(i)"] == [] and names["MALATHN(i)"] == ["malathion"]
    with pytest.raises(KeyError):
        resolve_names(t, A_IMP)  # the consumption table stays strict


A_IMP = load_aliases(ROOT / "data" / "study24" / "pesticide_synonyms.csv",
                     [ROOT / "data" / "ph_list_aliases.csv", ROOT / "data" / "dppqs_aliases.csv",
                      ROOT / "data" / "dppqs_import_aliases.csv"])
