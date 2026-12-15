import urllib.error

import fitz

from vio.fulltext import fetch, sections

JATS = """<article><front><article-meta><title-group><article-title>Kdr in An. culicifacies</article-title>
</title-group><abstract><p>We tested DDT.</p></abstract></article-meta></front><body>
<sec><title>Introduction</title><p>Malaria is old news.</p></sec>
<sec sec-type="methods"><title>Materials and methods</title><p>WHO tube tests with 4% DDT.</p></sec>
<sec><title>Results</title><p>Mortality was 42%.</p>
<table-wrap><caption><p>Table 1. Mortality by district</p></caption><table><tr><td>Koraput</td><td>42</td></tr></table>
</table-wrap><fig><caption><p>Figure 1. Map of sites</p></caption></fig></sec>
<sec><title>Discussion</title><p>Our results agree with others.</p></sec></body>
<back><ref-list><ref><mixed-citation>Smith 2001 Lancet</mixed-citation></ref></ref-list></back></article>"""


def test_sections_keep_methods_results_tables_drop_intro_discussion_refs():
    text = sections(JATS)
    for kept in ("Kdr in An. culicifacies", "We tested DDT", "WHO tube tests", "Mortality was 42%", "Koraput",
                 "Table 1. Mortality by district", "Figure 1. Map of sites"):
        assert kept in text
    for dropped in ("Malaria is old news", "agree with others", "Smith 2001"):
        assert dropped not in text


def test_a_404_gives_not_obtained(tmp_path):
    def get(url):
        raise urllib.error.HTTPError(url, 404, "not found", None, None)
    assert fetch(dict(key="pmid:1", pmcid="PMC123"), get, tmp_path) == (None, "not_obtained")
    assert fetch(dict(key="pmid:2", pmcid=""), get, tmp_path) == (None, "not_obtained")


def test_an_author_pdf_overrides_not_obtained(tmp_path):
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Results: mortality 91% with deltamethrin 0.05%")
    doc.save(tmp_path / "pmid_3.pdf")

    def get(url):
        raise urllib.error.HTTPError(url, 404, "not found", None, None)
    text, source = fetch(dict(key="pmid:3", pmcid=""), get, tmp_path)
    assert source == "author_pdf" and "mortality 91%" in text


def test_europepmc_xml_is_used_first(tmp_path):
    def get(url):
        assert "PMC123/fullTextXML" in url
        return JATS
    text, source = fetch(dict(key="pmid:4", pmcid="PMC123"), get, tmp_path)
    assert source == "epmc_oa" and "Mortality was 42%" in text
