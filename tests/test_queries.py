from pathlib import Path

import pytest

import vio.fetch
from vio.queries import build_queries

YAML = Path(__file__).resolve().parents[1] / "data" / "search" / "evidence_map.yaml"
CLASSES = ["pyrethroid", "organophosphate", "carbamate", "organochlorine", "ddt", "temephos", "larvicid",
           "growth regulator", "israelensis"]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("no query may be sent in Phase 1")
    monkeypatch.setattr(vio.fetch, "http_get", refuse)


def test_four_queries():
    assert sorted(build_queries(YAML)) == ["mosquito_europepmc", "mosquito_pubmed", "sandfly_europepmc",
                                           "sandfly_pubmed"]


def test_mosquito_queries_name_vectors_india_resistance_and_kdr():
    q = build_queries(YAML)
    for key in ("mosquito_pubmed", "mosquito_europepmc"):
        low = q[key].lower()
        for term in ("anopheles", "aedes", "culex", "india", "resistan", "kdr"):
            assert term in low, (key, term)
        assert "phlebotomus" not in low


def test_sandfly_queries_name_the_vector_and_the_disease():
    q = build_queries(YAML)
    for key in ("sandfly_pubmed", "sandfly_europepmc"):
        low = q[key].lower()
        for term in ("phlebotomus", "kala-azar", "visceral leishmaniasis", "india", "resistan"):
            assert term in low, (key, term)


def test_every_query_names_the_classes_in_scope():
    for key, query in build_queries(YAML).items():
        low = query.lower()
        for term in CLASSES:
            assert term in low, (key, term)


def test_pubmed_uses_tiab_and_europepmc_uses_title_abs():
    q = build_queries(YAML)
    assert "[tiab]" in q["mosquito_pubmed"] and "TITLE_ABS:" not in q["mosquito_pubmed"]
    assert "TITLE_ABS:" in q["sandfly_europepmc"] and "[tiab]" not in q["sandfly_europepmc"]
