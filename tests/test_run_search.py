import json
from pathlib import Path

import pandas as pd
import pytest

from vio.fetch import search_pubmed
from vio.search import Record, dedupe, records_table, size_rule_applies

ROOT = Path(__file__).resolve().parents[1]


def test_shortfall_stops_the_run():
    def get(url):
        if "esearch" in url:
            return json.dumps({"esearchresult": {"count": "3", "idlist": ["1", "2"]}})
        raise AssertionError("no fetch after a short id list")
    with pytest.raises(RuntimeError):
        search_pubmed("q", get)


def test_both_streams_one_record():
    a = Record("", "111", "10.1/x", "Kdr in Anopheles", "2019", "J", "abstract", {"mosquito_pubmed"})
    b = Record("", "111", "", "Kdr in Anopheles", "2019", "J", "", {"sandfly_europepmc"})
    c = Record("", "222", "", "Sand fly DDT", "2015", "J", "x", {"sandfly_pubmed"})
    table = records_table(dedupe([a, b, c]))
    assert len(table) == 2
    assert table.set_index("pmid").loc["111", "streams"] == "mosquito;sandfly"
    assert table.set_index("pmid").loc["222", "streams"] == "sandfly"


def test_committed_records_have_no_abstract():
    table = records_table(dedupe([Record("", "1", "", "T", "2020", "J", "SECRET ABSTRACT", {"mosquito_pubmed"})]))
    assert "abstract" not in table.columns and "SECRET" not in table.to_csv()
    path = ROOT / "data" / "search" / "records.csv"
    if path.exists():
        assert "abstract" not in pd.read_csv(path).columns


def test_size_rule_not_applied_below_1500():
    assert not size_rule_applies(1318) and not size_rule_applies(1500) and size_rule_applies(1501)
