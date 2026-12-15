# Analysis plan: the same insecticides in fields and in vector control in India (v1.0)

Study 31. Single author: Siddalingaiah H S. This plan is deposited on Zenodo before:
- the systematic searches are run;
- the overlap, use and resistance tables are computed.

The design was approved on 15 December 2026. Rules that are already in code are named by function. Changes after
deposit are logged in `docs/DEVIATIONS.md`, with dates and with whether results had been seen.

The study is descriptive. It makes no causal claim and no ecological correlation. Wording is "registered",
"approved", "used" and "documented resistance". It never uses "exposure", "driver" or "selection pressure" for India.

## Questions

1. Which insecticides approved for public-health (vector-control) use in India are also registered for crops, and
   which for household use? Give products, crops and formulation types for each.
2. What was the reported national consumption of each overlapping molecule, 2021-22 to 2025-26?
3. What does Indian evidence show about resistance to each molecule and IRAC class? Break it down by vector, State,
   period, method and mechanism.
4. Has any Indian study tested whether agricultural or household insecticide use is associated with vector resistance?
5. Does NCVBDC guidance recommend molecules or classes to which the target vector is documented as resistant? Does it
   require resistance data before a change of insecticide?

**Scope:**
- **Main analysis:** mosquitoes (*Anopheles*, *Aedes aegypti*, *Ae. albopictus*, *Culex*).
- **Layer 2:** sand flies (*Phlebotomus argentipes*, kala-azar).
- **Layer 3:** household products.

Layers are reported separately and never added to the main counts. Out of scope: rodenticides, ticks and other
non-insect vectors.

## Inputs

All inputs are in `data/source_register.csv`, with address, access date and SHA-256. Raw files are not redistributed.

- **Registrations:**
  - study 24, pinned at v1.0.2 (doi 10.5281/zenodo.25091533): `label_claims_raw.csv`, `pesticide_synonyms.csv`,
    `crop_map.csv` (manifest `data/study24/MANIFEST.csv`; register date 30 September 2026);
  - the CIB&RC list of formulations approved for public health, household and rodenticide use (31.07.2026).
- **Consumption:** DPPQS pesticide-wise consumption of indigenous pesticides (table 10), 2021-22 to 2025-26.
- **Classification:** the IRAC Mode of Action Classification, v11.5 (February 2026).
- **Test procedures:**
  - WHO manual for monitoring insecticide resistance in mosquito vectors (2022);
  - WHO discriminating concentrations for mosquitoes (2022) and for sand flies (2023);
  - WHO guidelines for testing mosquito larvicides (2005).
- **Benchmarks:** the WHO Global Plan for Insecticide Resistance Management (2012) and the Global Vector Control
  Response 2017-2030.
- **Programme guidance:**
  - the NCVBDC dosage sheet for IRS and larvicides (updated 09.12.2022);
  - the Compendium on entomological surveillance and vector control;
  - the malaria operational manual (2009);
  - the kala-azar operational guidelines (2015) and vector-control guidelines;
  - the NCVBDC letter of 27 March 2026 on synthetic pyrethroid for kala-azar spraying;
  - the dengue emergency contingency plan;
  - the SOP for introducing public-health insecticides (2020);
  - the environmental management plan.
- **Literature:** PubMed and Europe PMC (with preprints), inception to the search date. The queries are in
  `data/search/evidence_map.yaml` (`vio.queries.build_queries`).
- **WHO Malaria Threats Map:** India *Anopheles* records, used only to cross-check the evidence map, not as a separate
  count.

## Rules

### Overlap register (Table 1, Fig. 1)

- **Unit:** the active ingredient. Printed names resolve through study 24's synonym table plus
  `data/ph_list_aliases.csv` (`vio.register.actives_in`). An unknown name stops the build. Fragments that are not
  actives (such as "Indoor" or "German Cockroaches") are dropped and listed.
- **Sector of a study 24 row** (`vio.register.sector`):
  - a public-health section makes it public-health;
  - a household section makes it household;
  - any other insecticide or bio-insecticide row is a crop claim.
- **Public-health approved:** named by the CIB&RC public-health list or by the major-uses public-health section.
- **Crop-registered:** at least one crop claim of any kind, including non-food, ornamental and stored grain. Food
  claims are flagged from study 24's crop map, and a food-only count is given beside the main count.
- **Counting:** combination products count for each active they name.
  - Crop products are distinct printed product names.
  - Crop uses are product-crop rows.
  - Treated nets count for their active.
- **IRAC group:** read from the IRAC v11.5 classification table (`vio.register.parse_irac`), with 42 named overrides
  in `src/02_irac_groups.py`.
  - The overrides cover *Bt* subspecies, allethrin isomers, two pyrethroids not listed by IRAC (classed 3A),
    baculoviruses, entomopathogenic fungi, and non-insecticide partners (group "none").
  - The result is `data/irac_groups.csv`.

### Consumption (Table 1, Fig. 2)

- **What the figures are:** DPPQS table 10, labelled "reported national consumption, all uses". The table cannot
  separate crop, public-health and household sales. Crop use probably dominates, but the figure is not crop use alone.
- **Matching rows to actives:** rows naming the molecule, with mixtures at full product weight; a molecule found only
  in mixtures is flagged (`vio.dppqs.consumption`).
  - DPPQS spellings resolve through `data/dppqs_aliases.csv`.
  - Residual or class rows ("Others Chemical Pesticides", "Carbamate") are not assigned to any active.
  - An unspecified "Bacillus Thuringiensis" row is never counted as *Bti*.
- **Missing and zero values:**
  - A molecule with no row is "not reported", never 0. Known cases are DDT and imported treated nets.
  - A blank or "NR" cell is not reported.
  - A reported 0 stays 0.
- **Years:** 2025-26 is provisional. Change is measured from 2021-22 to 2024-25, on rows reported in both years
  (`vio.dppqs.change`). Imports are not added.

### Evidence map (Table 2, Fig. 3)

- **Search and screening:** four searches (mosquito and sand-fly, in PubMed and Europe PMC). Records are merged on
  PMID, DOI, or title and year.
  - Title-and-abstract and full-text screening use two independent `claude-sonnet-5-5` passes. A record is kept if
    either pass keeps it, and disagreements are resolved by re-reading with both reasons shown
    (`docs/SCREENING_PROTOCOL.md`).
  - Reporting follows PRISMA 2020.
- **Size rule, fixed now:** if the merged search returns more than 1,500 records, a word rule applies before
  screening.
  - It sets aside records whose title and abstract lack a vector word, an insecticide word or a resistance word.
    Records without an abstract are kept.
  - Check: a random 100 set-aside records (seed 20261215) are screened unmarked among the others. If either pass keeps
    more than 2 of them, all set-aside records are screened.
- **Eligibility** (`vio.evidence.eligible`):
  - **Include:** Indian field populations of the in-scope vectors, tested by a WHO tube or bottle test, a CDC bottle
    test, a larval bioassay, or with a characterised resistance mechanism. Laboratory-selected strains count only if
    they test cross-resistance.
  - **Exclude:** reviews (their primary studies are screened instead), conference abstracts, and reports not in
    English.
  - Preprints are included and marked.
- **Status** (`vio.evidence.status_of`):
  - **Adult WHO tests:**
    - the Abbott correction applies at 5-20% control mortality, and the test is invalid above 20%;
    - 98% or more is susceptible, 90% to under 98% possible resistance, under 90% resistant.
  - **Larval tests:**
    - a WHO diagnostic dose takes the same bands;
    - otherwise the RR50 is used: under 5 susceptible, 5 to 10 moderate (counted as possible), over 10 resistant.
  - **CDC bottle tests:** status as reported, flagged.
  - **Wall-cone, intensity and synergist assays, and mechanism-only reports:** supporting records with no status.
  - **No mortality figure:** the authors' status, flagged.
- **One test is one record** (`vio.evidence.record_key`, `dedupe_tests`): species (or complex) × active ×
  diagnostic concentration × district × collection year × method.
  - A survey published twice is counted once, from the fullest report, with the other papers linked.
  - A pooled multi-district result is one record listing all its States.
  - Members of a species complex are recorded at complex level, with the sibling species noted.
  - Table 1 counts tests, with papers beside them.
- **Extraction and checks:**
  - Extraction uses `docs/EXTRACTION_FORM.md`, done by the same two passes and reconciled with
    `vio.review.reconcile`. Question 4 is answered from the field `agri_household_use`.
  - Quality: four items per study (control mortality reported, Abbott applied, adequate numbers, source of papers or
    kits stated).
  - The author checks a random 10% of decisions (at least 50, seed 20261215) and every included study's key
    figures. If more than 5% are wrong, that stage is redone.
- **Resistance level:** mapped by active and by IRAC class.

### Programme-guidance check (Table 3)

- **The pairs:** `data/ncvbdc_guidance.csv` holds 26 programme pairs (vector × molecule or class × intervention),
  with source page, curated from the archived guidance before any search. The basis is "programme guidance" for all.
  - The "CIB&RC approval" basis is reserved for pairs that would have to be built from the approval list if guidance
    were missing. None were needed.
- **Counting** (`vio.programme.match`):
  - "Resistant" tests only (not "possible"), from the 10 years before the search date.
  - Counted nationally, with the number of States.
  - Also counted inside the operational area where the guidance names one: kala-azar spraying in Bihar, Jharkhand,
    Uttar Pradesh and West Bengal.
  - Class pairs (3A) count every pyrethroid test.
- **Reporting:** the table reports documented resistance, not programme failure. It also quotes the guidance's
  requirement that a change of insecticide be supported by vector-resistance data (Compendium pp. 31-32).

## Display items

- **Table 1:** overlap register. For each molecule: IRAC class, public-health use and form, crop products and crops
  (food flag), household use, 2024-25 reported consumption, and resistance tests (resistant / possible / susceptible)
  in mosquitoes and in sand flies.
- **Fig. 1:** overlap of the crop, public-health and household registers (UpSet plot).
- **Fig. 2:** reported national consumption, 2021-22 to 2025-26, for the overlapping molecules, with the last year
  marked provisional.
- **Table 2 and Fig. 3:** the evidence map by vector × class × period, with States tested and mechanisms found.
- **Table 3:** the programme-guidance check, with the sand-fly rows shown separately.
- **Supplement:** search strings, PRISMA flow, extraction sheet, quality appraisal, full overlap list, household-layer
  tables, IRAC overrides, DPPQS alias list.

## What had been seen before registration

- **Registers:**
  - In the study 24 label claims, 26 public-health and 38 household active strings, before name normalisation (feasibility
    check, 15 December 2026). Of these, 12 and 18 respectively also appear in crop claims.
  - The full list of study 24 insecticide active names.
  - The CIB&RC public-health list's layout, and its counts by section: 22 public-health, 102 household and 9
    rodenticide formulations.
- **Consumption:** the DPPQS table 10 row names and groups (to build the alias table). The DPPQS State table's layout:
  one all-pesticide total per State, which ruled out a State analysis.
  - Two figures were seen during the design review: malathion 631 t in 2024-25 and *Bti* 0 t in 2024-25.
  - No other consumption figure was looked at.
- **Literature:** PubMed counts and the first titles for four exploratory queries (15 December 2026):
  - 55 records for *Anopheles* resistance in India;
  - 33 for *Aedes* resistance in India;
  - 12 for agricultural use and vector resistance worldwide (titles only);
  - 4 for agricultural use and vector resistance in India.
- **Guidance:** the NCVBDC guidance documents were read in full to curate the programme pairs. Resistance results
  quoted in them (e.g. that DDT was replaced for kala-azar because of documented resistance) were therefore seen.
- **Not seen:** no systematic search had been run. No overlap, consumption or resistance table had been computed.
