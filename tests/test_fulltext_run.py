import importlib.util
import json
from pathlib import Path

_spec = importlib.util.spec_from_file_location("ft_run", Path(__file__).resolve().parents[1] / "src" / "09_fulltext.py")
ft_run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ft_run)


def test_pmcids_matches_numeric_pmids(monkeypatch):
    payload = {"records": [{"pmid": 26747858, "pmcid": "PMC5853671"},
                           {"pmid": 26589658, "status": "error"}]}
    monkeypatch.setattr(ft_run, "http_get", lambda url: json.dumps(payload))
    out = ft_run.pmcids(["26747858", "26589658", ""])
    assert out["26747858"] == "PMC5853671"
    assert out.get("26589658", "") == ""


def test_breaker_skips_a_failing_host_after_five_failures_in_a_row():
    import urllib.error
    calls = []

    def get(url):
        calls.append(url)
        raise urllib.error.HTTPError(url, 500, "down", None, None)
    guarded = ft_run.Breaker(get, "https://www.ebi.ac.uk/", limit=5)
    for _ in range(8):
        try:
            guarded("https://www.ebi.ac.uk/europepmc/x")
        except urllib.error.URLError:
            pass
    assert len(calls) == 5
    other = []
    ok = ft_run.Breaker(lambda u: other.append(u) or "fine", "https://www.ebi.ac.uk/", limit=5)
    assert ok("https://api.openalex.org/works/pmid:1") == "fine"
