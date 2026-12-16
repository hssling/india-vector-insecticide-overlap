# Same molecules in fields and in vector control: agricultural insecticide use and vector resistance in India

Code and derived outputs for a study by Siddalingaiah H S.

**Status:** v1.0.2 (16 December 2026): full analysis after the author's check, supplement sheets numbered in order of citation, the extracted test records, Tables 1-3, Figures 1-4,
Supplement S1 and the deviations log (DEV-1 to DEV-11, `docs/DEVIATIONS.md`), as reported in the manuscript prepared for
the *Journal of Vector Borne Diseases*. The analysis plan was released first (v0.1.0), before any search was run.

Analysis plan v1.0, registered 15 December 2026 before the systematic searches: https://doi.org/10.5281/zenodo.25250552 (v0.1.0). Full analysis v1.0.0: https://doi.org/10.5281/zenodo.25280971. Full analysis after the author's check v1.0.1: https://doi.org/10.5281/zenodo.25297078; v1.0.2 (current; supplement sheets in the order the article cites them): https://doi.org/10.5281/zenodo.25299761. All versions: https://doi.org/10.5281/zenodo.25250551.

## Data

CIB&RC lists of registered pesticide uses and of formulations approved for public-health and household use (study 24 census, Zenodo 10.5281/zenodo.25091533), DPPQS pesticide-wise consumption, NCVBDC programme guidance, WHO and IRAC classifications, and published studies of insecticide resistance in Indian disease vectors (published documents). Third-party source documents are not redistributed, because others hold their copyright; `data/source_register.csv` gives the address and SHA-256 hash of each, so anyone can fetch and check the same files.

## Layout

| Folder | Content |
|---|---|
| `docs/` | Analysis plan and data notes |
| `src/` | Analysis code |
| `outputs/` | Aggregate results tables (no unit-level data) |
| `tests/` | Checks of the data build and of the results |

## Licence

Code: MIT (`LICENSE`). Analysis plan and protocol documents (`docs/`), curated tables (`data/`) and aggregate outputs (`outputs/`): CC BY 4.0 (`LICENSE-DATA`). Both licences ask only for attribution; reuse, adaptation and commercial use are allowed.

## Citation

See `CITATION.cff`. Cite all versions with https://doi.org/10.5281/zenodo.25250551.
