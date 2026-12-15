# Full-text eligibility and extraction: insecticide resistance in Indian disease vectors (study 31)

You read the full texts in one batch file. Each paper starts with a line `### <paper key>`. Texts from PDFs may have
broken lines, headers and footers; tables may be flattened: read them carefully. Use only what the paper reports. Do
not guess a value; leave it empty.

## 1. One `paper` row per paper

`test_type` = `paper`. Fill:

| column | value |
|---|---|
| india | yes if the paper reports Indian vector populations |
| english | yes / no |
| review | yes if it is a review, editorial, guideline or commentary (no new tests) |
| conference_abstract, preprint | yes / no |
| multi_country | yes if populations from more than one country; then india_separable yes if Indian results are given separately |
| field_population | yes if field-collected (or their F1); no if only a laboratory colony or laboratory-selected strain |
| cross_resistance | yes if a laboratory-selected strain is tested for cross-resistance to other insecticides |
| agri_household_use | none, mentioned, measured, or association_tested (the paper tests whether agricultural or household insecticide use is associated with resistance) |
| eligibility | include or exclude (rules below) |
| reason | for an exclusion: not_india, not_english, review, conference_abstract, india_not_separable, vector_out_of_scope, laboratory_strain, no_eligible_test, duplicate_text, not_obtained_text (the text is not the paper, e.g. only a title page) |

**Include** a paper that reports, for Indian field populations of *Anopheles*, *Aedes aegypti*, *Aedes albopictus*,
*Culex* or the sand fly *Phlebotomus argentipes*, at least one of: a WHO tube or bottle test, a CDC bottle test, a
larval bioassay (WHO diagnostic dose, or LC50 with a resistance ratio), a cone, intensity or synergist assay, or a
characterised resistance mechanism. A laboratory-selected strain counts only if tested for cross-resistance. Reviews,
conference abstracts and reports not in English are excluded; preprints are included. A multi-country study counts
only if the Indian results can be separated.

## 2. One row per test (only for an included paper)

A test is one species (or complex) x sibling species x insecticide x concentration x district x collection year x
method. Write one row per such combination. If a table gives one result per district, write one row per district. If
a result is pooled over several districts, write one row with all districts (and States) separated by ";".

| column | value |
|---|---|
| paper | the paper key from the `###` line |
| test_type | who_tube, who_bottle, cdc_bottle, larval_diagnostic, larval_rr50, cone, intensity, synergist, mechanism_only |
| species | as printed, short (e.g. `An. culicifacies species C`, `Ae. aegypti`, `P. argentipes`) |
| vector_layer | mosquito or sand fly |
| active | insecticide tested, ISO common name in lower case (e.g. ddt, malathion, deltamethrin, alpha-cypermethrin, permethrin, lambda-cyhalothrin, temephos, bendiocarb, propoxur, fenitrothion, pirimiphos-methyl) |
| concentration | as printed, no spaces (e.g. `4%`, `0.05%`; larvae in mg/L e.g. `0.02mg/L`) |
| diagnostic | yes if the WHO discriminating (diagnostic) concentration (WHO 2022 mosquitoes, WHO 2023 sand flies, or the one WHO recommended at the time, as the authors state); no if another dose (e.g. 5x, 10x: intensity); empty if unclear |
| exposure_min, holding_h | exposure time in minutes and holding time in hours (usual: 60 and 24) |
| state | State in full (e.g. `Uttar Pradesh`, not `U.P.`); several separated by ";" |
| district | district as printed; several separated by ";" |
| year | year of collection (the start year if a range; give the range in notes); empty if not stated (never the publication year) |
| n_tested | number of mosquitoes or larvae exposed |
| mortality | 24-hour mortality as a percentage 0-100 (convert a proportion such as 0.42 to 42); larvae at the diagnostic dose; use the uncorrected value if both are given and say so in notes |
| control | control mortality as a percentage |
| rr50 | resistance ratio at LC50 against the stated susceptible reference |
| author_status | the authors' verdict in a few words (e.g. `resistant`, `possible resistance`, `incipient resistance`, `susceptible`) |
| mechanism_tested | kdr (with the mutations, e.g. `kdr L1014F;L1014S`), ace-1, esterases, GSTs, P450s, synergist, or none |
| mechanism_found | as reported, short, with frequencies where given (e.g. `L1014F 0.42`) |
| field_population | yes / no for this test (leave empty to use the paper's value) |
| q_control_reported, q_abbott, q_n_adequate, q_standard, q_source_stated | yes / no / unclear: control mortality reported; Abbott correction applied; at least 100 tested (adults) or 4 replicates; standard exposure and holding; source of test papers or kits stated |
| notes | anything needed to read the row (one short sentence) |

Leave the paper-only columns empty on test rows, and the test columns empty on the paper row. A `mechanism_only` row
has the species, place and year and the mechanism columns, without mortality. A synergist assay is its own row
(`synergist`), not a second WHO tube row.

## Output

A CSV file with exactly this header, then the paper row and test rows of every paper in batch order:

```
paper,test_type,india,english,review,conference_abstract,preprint,multi_country,india_separable,field_population,cross_resistance,agri_household_use,eligibility,reason,species,vector_layer,active,concentration,diagnostic,exposure_min,holding_h,state,district,year,n_tested,mortality,control,rr50,author_status,mechanism_tested,mechanism_found,q_control_reported,q_abbott,q_n_adequate,q_standard,q_source_stated,notes
```

Quote any cell that contains a comma. Every paper in the batch has exactly one paper row. Cells other than `notes`,
`reason`, `author_status` and `mechanism_found` hold short codes or numbers (each ";"-separated part at most 40
characters).
