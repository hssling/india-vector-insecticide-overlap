"""Open full text for eligibility and extraction: Europe PMC full-text XML, then PMC, then a PDF the author supplied.

Only the parts that carry test results are kept: title, abstract, methods, results, tables and figure captions. The
introduction, discussion, conclusions and references are dropped to keep reading costs down. Texts stay in data_raw/.
"""
import re
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

EPMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"
PMC_XML = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={}"
DROP = re.compile(r"^\s*(\d+\.?\s*)?(introduction|background|discussion|conclusions?|acknowledg|funding|"
                  r"competing|conflicts?|author|references|abbreviations|declarations?|data availability|"
                  r"ethics|supplementary)", re.I)


def _strip_ns(root):
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def _text(el):
    return " ".join(" ".join(el.itertext()).split())


def sections(xml):
    root = _strip_ns(ET.fromstring(xml))
    out = []
    title = root.find(".//article-title")
    if title is not None:
        out.append("TITLE: " + _text(title))
    for abstract in root.findall(".//front//abstract"):
        out.append("ABSTRACT: " + _text(abstract))
    body = root.find(".//body")
    if body is None:
        return "\n\n".join(out)
    secs = body.findall("sec")
    if not secs:
        out.append(_text(body))
    for sec in secs:
        head = sec.find("title")
        name = _text(head) if head is not None else ""
        if DROP.match(name):
            for item in sec.iter():
                if item.tag in ("table-wrap", "fig"):
                    out.append(_text(item))
            continue
        out.append(f"== {name}\n" + _text(sec))
    return "\n\n".join(out)


def _file_name(key):
    return re.sub(r"[^A-Za-z0-9.-]+", "_", key)


def fetch(record, get, author_dir):
    """(text, source): source epmc_oa, pmc, author_pdf or not_obtained (text None)."""
    pmcid = (record.get("pmcid") or "").strip()
    if pmcid:
        for url, source in ((EPMC_XML.format(pmcid), "epmc_oa"), (PMC_XML.format(pmcid.removeprefix("PMC")), "pmc")):
            try:
                xml = get(url)
                text = sections(xml)
                if len(text) > 200 and "<body" in xml:
                    return text, source
            except (urllib.error.HTTPError, urllib.error.URLError, ET.ParseError, TimeoutError, ConnectionError):
                continue
    pdf = Path(author_dir) / f"{_file_name(record['key'])}.pdf"
    if pdf.exists():
        import fitz
        with fitz.open(pdf) as doc:
            return "\n".join(page.get_text() for page in doc), "author_pdf"
    return None, "not_obtained"
