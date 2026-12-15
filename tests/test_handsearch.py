from vio.handsearch import mtm_sources, pmid_from_url


def test_pmid_from_url():
    assert pmid_from_url("https://www.ncbi.nlm.nih.gov/pubmed/24718406") == "24718406"
    assert pmid_from_url("https://pubmed.ncbi.nlm.nih.gov/12345678/") == "12345678"
    assert pmid_from_url("https://doi.org/10.1/x") == "" and pmid_from_url(None) == ""


def test_mtm_sources_lists_each_citation_once_and_marks_known():
    rows = [dict(CITATION_LONG="A (2014) T", CITATION_URL="https://www.ncbi.nlm.nih.gov/pubmed/111"),
            dict(CITATION_LONG="A (2014) T", CITATION_URL="https://www.ncbi.nlm.nih.gov/pubmed/111"),
            dict(CITATION_LONG="B (2019) report", CITATION_URL="NA"),
            dict(CITATION_LONG="C (2001) U", CITATION_URL="https://www.ncbi.nlm.nih.gov/pubmed/222")]
    out = mtm_sources(rows, known_pmids={"111"}).set_index("citation")
    assert len(out) == 3
    assert out.loc["A (2014) T", "in_records"] and not out.loc["C (2001) U", "in_records"]
    assert out.loc["B (2019) report", "pmid"] == "" and not out.loc["B (2019) report", "in_records"]
    assert out.loc["A (2014) T", "map_rows"] == 2
