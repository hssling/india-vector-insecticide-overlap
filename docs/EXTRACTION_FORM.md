# Extraction form (one row per test; two independent passes, reconciled with `vio.review.reconcile`)

| Field | Content |
|---|---|
| paper | record key (PMID, DOI or title-year) |
| species | as printed (e.g. "An. culicifacies species C"); `species_unit` gives complex and sibling |
| vector_layer | mosquito or sand fly |
| active | insecticide tested (ISO name) |
| concentration | concentration as printed (e.g. "0.05%"; for larvae, mg/L) |
| diagnostic | yes / no / unclear: is it the WHO discriminating concentration (WHO 2022 mosquitoes, WHO 2023 sand flies, or the one WHO recommended at the time, as the authors state)? "no" (e.g. 5x, 10x) makes an intensity record |
| exposure_min, holding_h | exposure time (minutes) and holding time (hours); standard 60 and 24 |
| test_type | who_tube, who_bottle, cdc_bottle, larval_diagnostic, larval_rr50, cone, intensity, synergist, mechanism_only |
| state, district | State in full (e.g. "Uttar Pradesh", not "U.P."); district as printed; several separated by ";" |
| year | year of collection (start year if a range; range in notes) |
| n_tested | mosquitoes or larvae exposed |
| mortality | 24-hour mortality as a percentage, 0-100 (convert proportions); larvae: at the diagnostic dose |
| control | control mortality, % |
| rr50 | resistance ratio at LC50 against the stated susceptible reference |
| author_status | the authors' verdict in their words (read case-free; tolerant, incipient, suspected or possible resistance count as possible) |
| status_source | from `status_of`: computed (flags ;no_control, ;dose_unverified), author, cdc_as_reported, supporting, intensity, invalid_control, no_status |
| mechanism_tested | kdr (which mutations), ace-1, esterases, GSTs, P450s, synergist, none |
| mechanism_found | as reported, with frequencies where given |
| agri_household_use | agricultural or household insecticide use near the site: none, mentioned, measured, association tested (the paper tests whether use is associated with resistance) |
| field_population | yes / no (laboratory-selected) |
| cross_resistance | yes if a laboratory strain is tested for cross-resistance |
| conference_abstract, preprint, multi_country, india_separable | screening fields (yes / no) |
| linked_reports, conflicts | filled by `dedupe_tests` |
| quality | control mortality reported; Abbott correction applied; at least 100 tested (adults) or 4 replicates; standard exposure and holding; source of test papers or kits stated (each yes / no / unclear) |
| notes | anything needed to read the row |
