# Same molecules in fields and in vector control: agricultural insecticide use and vector resistance in India

Code and derived outputs for a study by Siddalingaiah H S.

**Status:** in preparation. The analysis plan is released here before any outcome is analysed; that
release carries a Zenodo DOI and serves as the pre-registration. Code and outputs follow in later releases.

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

See `CITATION.cff`. The DOI is added at the first release.
