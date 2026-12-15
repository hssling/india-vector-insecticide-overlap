# Extraction form (one row per test; two independent passes, reconciled with `vio.review.reconcile`)

| Field | Content |
|---|---|
| paper | record key (PMID, DOI or title-year) |
| species | as printed (e.g. "An. culicifacies species C"); `species_unit` gives complex and sibling |
| vector_layer | mosquito or sand fly |
| active | insecticide tested (ISO name) |
| concentration | diagnostic concentration as printed (e.g. "0.05%"; for larvae, mg/L) |
| test_type | who_tube, who_bottle, cdc_bottle, larval_diagnostic, larval_rr50, cone, intensity, synergist, mechanism_only |
| state, district | as printed; several separated by ";" |
| year | year of collection (start year if a range; range in notes) |
| n_tested | mosquitoes or larvae exposed |
| mortality | 24-hour mortality, % (larvae: at the diagnostic dose) |
| control | control mortality, % |
| rr50 | resistance ratio at LC50 against the stated susceptible reference |
| author_status | susceptible, possible, resistant, as the authors state |
| status_source | computed, author, cdc_as_reported, supporting, invalid_control, no_status (from `status_of`) |
| mechanism_tested | kdr (which mutations), ace-1, esterases, GSTs, P450s, synergist, none |
| mechanism_found | as reported, with frequencies where given |
| agri_household_use | whether the paper mentions or measures agricultural or household insecticide use near the site: none, mentioned, measured |
| field_population | yes / no (laboratory-selected) |
| cross_resistance | yes if a laboratory strain is tested for cross-resistance |
| linked_reports | filled by `dedupe_tests` |
| quality | control mortality reported; Abbott correction applied; at least 100 tested (adults) or 4 replicates; source of test papers or kits stated (each yes / no / unclear) |
| notes | anything needed to read the row |
