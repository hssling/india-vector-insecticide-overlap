"""Search strings for the evidence map, filled from data/search/evidence_map.yaml (adapted from study 29)."""
import re

import yaml

KEYS = ("mosquito_pubmed", "mosquito_europepmc", "sandfly_pubmed", "sandfly_europepmc")


def build_queries(yaml_path):
    """{key: query} for the four searches; {block:tiab} becomes PubMed terms, {block:epmc} Europe PMC terms."""
    spec = yaml.safe_load(open(yaml_path, encoding="utf-8"))
    quoted = lambda t: f'"{t}"' if " " in t or "-" in t else t  # noqa: E731

    def group(match):
        name, form = match[1], match[2]
        if form == "tiab":
            return " OR ".join(quoted(t) + "[tiab]" for t in spec[name])
        terms = []
        for t in spec[name]:
            # a wildcard inside a quoted phrase is ignored by Europe PMC (study 29, 11 December 2026)
            terms += [t[:-1], t[:-1] + "s"] if " " in t and t.endswith("*") else [t]
        return " OR ".join("TITLE_ABS:" + quoted(t) for t in terms)

    return {k: re.sub(r"\{(\w+):(tiab|epmc)\}", group, spec[k]) for k in KEYS}
