# Analysis plan: the same insecticides in fields and in vector control in India (v1.0)

Study 31. Single author: Siddalingaiah H S. This plan is deposited on Zenodo before:
- the systematic searches are run;
- the overlap, consumption and resistance tables are computed.

The design was approved on 15 December 2026. Rules that are already in code are named by function. Changes after
deposit are logged in `docs/DEVIATIONS.md`, with dates and with whether results had been seen.

The study is descriptive. It makes no causal claim and no ecological correlation. Wording is "registered",
"approved", "used" and "documented resistance". It never uses "exposure", "driver" or "selection pressure" for India.

Page numbers in this plan and in the data files are PDF page numbers. In the NCVBDC Compendium, the printed page
number is the PDF page minus 10.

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
- **Consumption and imports:** DPPQS pesticide-wise consumption of indigenous pesticides (table 10) and pesticide-wise
  imports (table 7), 2021-22 to 2025-26.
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
- **Journal check:** before screening, PubMed indexing of the *Journal of Vector Borne Diseases* and the *Indian
  Journal of Medical Research* is checked for the whole search period. Tables of contents of any year not indexed are
  hand-searched, and records found there are added as hand-search records.
- **WHO Malaria Threats Map:** the map's India *Anopheles* records are listed by citation. Any cited source not
  already among the records is added as a hand-search record and screened. Map counts are not reported.

## Rules

### Overlap register (Table 1, Fig. 1)

- **Unit:** the active ingredient.
  - Printed names resolve through study 24's synonym table plus `data/ph_list_aliases.csv`
    (`vio.register.actives_in`). An unknown name stops the build.
  - A study 24 "garbled" name keeps study 24's reading and is listed as uncertain in the supplement (for example,
    "Benzoate" gel read as emamectin benzoate).
- **Sector of a study 24 row** (`vio.register.sector`):
  - a public-health section makes it public-health;
  - a household section makes it household;
  - any other insecticide or bio-insecticide row is a crop claim.
- **Not counted** (each listed with its reason by `vio.register.register_log`):
  - text fragments that are not actives (such as "Indoor" or "German Cockroaches");
  - rodenticides (for example, zinc phosphide);
  - synergists (piperonyl butoxide);
  - crop-section claims whose "crop" is a pest or a place, meaning study 24 crop-map stratum "public health" or
    "public health/household".
- **Public-health approved:** named by the CIB&RC public-health list or by the major-uses public-health section.
- **Crop-registered:** at least one counted crop claim of any kind, including non-food, ornamental and stored grain.
  Food claims are flagged from study 24's crop map, and a food-only count is given beside the main count.
- **Counting** (`vio.register.overlap`): combination products count for each active they name. For each active:
  - crop products are distinct printed product names;
  - crop uses are distinct product-crop pairs;
  - crops are distinct printed crops;
  - treated nets count for their active.
- **Public-health form:** the formulation types printed in the approved product names: WP, EC, GR, CS, EW, SC, net
  and so on (`vio.register.formulation_types`).
- **IRAC group:** read from the IRAC v11.5 classification table (`vio.register.parse_irac`), with 43 named overrides
  in `src/02_irac_groups.py`.
  - The overrides cover *Bt* subspecies, allethrin isomers, two pyrethroids not listed by IRAC (classed 3A),
    baculoviruses, entomopathogenic fungi, rodenticides, and non-insecticide partners (group "none").
  - The result is `data/irac_groups.csv`.

### Consumption (Table 1, Fig. 2)

- **What the figures are:** DPPQS table 10, labelled "reported national consumption, all uses". The table cannot
  separate crop, public-health and household sales. Crop use probably dominates, but the figure is not crop use alone.
- **Matching rows to actives:** rows naming the molecule, with mixtures at full product weight; a molecule found only
  in mixtures is flagged (`vio.dppqs.consumption`).
  - Because a mixture row counts for each active it names, per-active figures are never summed across actives.
  - DPPQS spellings resolve through `data/dppqs_aliases.csv`.
  - Residual or class rows ("Others Chemical Pesticides", "Carbamate") are not assigned to any active.
  - An unspecified "Bacillus Thuringiensis" row is never counted as *Bti*.
- **Missing and zero values:**
  - A molecule with no row is "not reported", never 0. Known cases are DDT and imported treated nets.
  - A blank or "NR" cell is not reported.
  - A year counts as "zero" only when every row naming the molecule reports 0. A 0 beside an unreported row is "not
    reported", and the number of unreported rows is shown.
- **Change** (`vio.dppqs.change`): for each active, tonnes in 2021-22 and 2024-25, their difference and their ratio,
  on rows reported in both years. 2025-26 is provisional and shown beside it.
- **Imports:** a table 7 figure is shown in a separate column only for a molecule a table 7 row names alone. Imports
  are never added to consumption.

### Evidence map (Table 2, Fig. 3)

- **Search and screening:** four searches (mosquito and sand-fly, in PubMed and Europe PMC), plus the hand-search
  records above. Records are merged on PMID, DOI, or title and year.
  - Title-and-abstract and full-text screening use two independent `claude-sonnet-5-5` passes. A record is kept if
    either pass keeps it, and disagreements are resolved by re-reading with both reasons shown
    (`docs/SCREENING_PROTOCOL.md`).
  - Reporting follows PRISMA 2020.
- **Size rule, fixed now:** if the merged search returns more than 1,500 records, a word rule applies before
  screening.
  - It sets aside records whose title and abstract lack a term from any one of the `mosquitoes` or `sandflies`, the
    `insecticides` and the `resistance` lists in `data/search/evidence_map.yaml`. Records without an abstract are
    kept.
  - Check: a random 100 set-aside records (seed 20261215) are screened unmarked among the others. If either pass keeps
    more than 2 of them, all set-aside records are screened.
- **Eligibility** (`vio.evidence.eligible`):
  - **Include:** Indian field populations of the in-scope vectors, tested by a WHO tube or bottle test, a CDC bottle
    test, a larval bioassay, or with a characterised resistance mechanism. Laboratory-selected strains count only if
    they test cross-resistance. Multi-country studies count only where Indian results can be separated.
  - **Exclude:** reviews (their primary studies are screened instead), conference abstracts, and reports not in
    English.
  - Preprints are included and marked.
- **Diagnostic concentration:**
  - The reference is the WHO discriminating concentration: WHO 2022 for mosquitoes and WHO 2023 for sand flies, or,
    for older tests, the diagnostic concentration WHO recommended when the test was done, as the authors state it.
  - Extraction records `diagnostic` (yes / no / unclear):
    - "no" (for example a 5x or 10x dose) gives an intensity record, with no status;
    - "unclear" gives a status, flagged `dose_unverified`.
  - The standard procedure is a 1-hour exposure and a 24-hour holding period. Departures are recorded and flagged in
    the quality appraisal.
  - Fewer than 100 adults tested (or fewer than four replicates) is a quality flag, not a reason to exclude.
- **Status** (`vio.evidence.status_of`):
  - Mortality is a percentage, 0-100. Proportions are converted at extraction.
  - **Adult WHO tests** (sand flies use the same bands, WHO 2023):
    - the Abbott correction applies at 5-20% control mortality, and the test is invalid above 20%;
    - the corrected value is rounded to one decimal before banding;
    - 98% or more is susceptible, 90% to under 98% possible resistance, under 90% resistant;
    - with no control mortality reported, the status is computed and flagged `no_control`.
  - **Larval tests:**
    - a WHO diagnostic dose takes the adult bands;
    - otherwise the RR50 is used (field LC50 divided by the LC50 of the stated susceptible reference): under 5
      susceptible, 5 to 10 moderate (counted as possible), over 10 resistant. These cut-offs follow Mazzarri MB,
      Georghiou GP. *J Am Mosq Control Assoc* 1995;11(3):315-22 (PMID 8551300).
  - **CDC bottle tests:** status as the authors report it, flagged.
  - **Wall-cone, intensity and synergist assays, and mechanism-only reports:** supporting records with no status.
  - **No mortality figure:** the authors' status, flagged `author`. Authors' words are read without regard to case;
    "tolerant", "incipient", "suspected" or "possible" resistance count as possible.
- **One test is one record** (`vio.evidence.record_key`, `dedupe_tests`): species (or complex) × sibling species ×
  active × diagnostic concentration × district × collection year × method. Names are compared without case or extra
  spaces, and concentrations without spaces.
  - A survey published twice is counted once, from the fullest report, with the other papers linked.
  - Values that differ between linked reports are flagged (`conflicts`). They are settled by reading both reports,
    and listed in the supplement.
  - A pooled multi-district result is one record listing all its States.
  - Members of a species complex are recorded at complex level ("s.l."), with the sibling species kept as a separate
    field. Different siblings are different records.
  - Table 1 counts tests, with papers beside them.
- **Period** (Table 2, Fig. 3): collection start year up to 2005, 2006-2010, 2011-2015, 2016-2020, and 2021 onwards.
- **Extraction and checks:**
  - Extraction uses `docs/EXTRACTION_FORM.md`, done by the same two passes and reconciled with
    `vio.review.reconcile`.
  - Question 4 is answered from the field `agri_household_use`: none, mentioned, measured, or association tested.
  - Quality: control mortality reported, Abbott applied, adequate numbers, standard exposure and holding, and source
    of test papers or kits stated.
  - The author checks a random 10% of decisions (at least 50, seed 20261215) and every included study's key
    figures. If more than 5% are wrong, that stage is redone.
- **Resistance level:** mapped by active and by IRAC class.

### Programme-guidance check (Table 3)

- **The pairs:** `data/ncvbdc_guidance.csv` holds 30 pairs (vector × molecule or class × intervention × life stage),
  curated from the archived guidance before any search. Each pair has two sources: the document and page naming the
  molecule, and the document and page naming the vector (`vector_source`).
- **Pair status:**
  - 29 pairs are "current".
  - One is "history": DDT for kala-azar spraying, replaced by synthetic pyrethroid since 2015 according to the NCVBDC
    letter of 27 March 2026. It is listed without counts.
- **Pair basis:**
  - 28 pairs rest on "programme guidance".
  - The two per-molecule net pairs (deltamethrin, alpha-cypermethrin) rest on "CIB&RC approval". They are approved
    nets, "for import only", and the Compendium names pyrethroid nets for malaria (PDF p. 12).
- **Other guidance:**
  - Mosquito larvicidal oil, a programme larvicide on the dosage sheet, is not an insecticide active in the registers
    and is not a pair.
  - *Culex* has larvicide and fogging pairs only. The guidance gives IRS and nets only a "collateral benefit" for
    filariasis.
- **Counting** (`vio.programme.match`):
  - Tests count against pairs of the same life stage: larval tests against larviciding, adult tests against IRS,
    nets, fogging and space spraying.
  - Vectors match on the expanded species name. "Anopheles" covers every *Anopheles* test, and "Anopheles stephensi"
    covers only that species. States are compared without case and recorded in full at extraction.
  - Only "resistant" tests count (not "possible"), whatever set the status (computed, the authors, or a CDC test as
    reported). Author- and CDC-based counts are flagged in Table 3.
  - Window, "the last 10 years": collection start year from the search year minus 10 (for a 2026 search, tests
    collected in 2016 or later).
  - Counts are given nationally, with the number of States, and inside the operational area where the guidance names
    one: kala-azar spraying in Bihar, Jharkhand, Uttar Pradesh and West Bengal.
  - Class pairs (3A) count every pyrethroid test.
- **Reporting:**
  - The column `monitoring_rule` records where the guidance requires vector-resistance data before a change of
    insecticide (IRS; Compendium PDF pp. 31-32). For other interventions it reads "not stated".
  - Table 3 reports documented resistance, not programme failure.

## Display items

- **Table 1:** overlap register. For each molecule: IRAC class, public-health formulation types, crop products, crop
  uses and crops (food flag), household use, 2024-25 reported consumption, and resistance tests (resistant / possible
  / susceptible) in mosquitoes and in sand flies.
- **Fig. 1:** overlap of the crop, public-health and household registers (UpSet plot).
- **Fig. 2:** reported national consumption, 2021-22 to 2025-26, for the overlapping molecules, with the last year
  marked provisional.
- **Table 2 and Fig. 3:** the evidence map by vector × class × period, with States tested and mechanisms found.
- **Table 3:** the programme-guidance check, with the sand-fly rows shown separately and history pairs listed apart.
- **Supplement:**
  - search strings, journal check, PRISMA flow, extraction sheet, quality appraisal, conflicts settled;
  - full overlap list, register exclusion log, uncertain readings;
  - household-layer tables, IRAC overrides, DPPQS alias list.

## What had been seen before registration

- **Registers:**
  - In the study 24 label claims, 26 public-health and 38 household active strings, before name normalisation (feasibility
    check, 15 December 2026). Of these, 12 and 18 respectively also appear in crop claims.
  - The independent code review ran the register functions on the study 24 data to test them. It reported:
    - after normalisation and before the exclusion rules, about 22 public-health actives (13 also on crops) and 37
      household actives (19 also on crops), counts that included zinc phosphide and piperonyl butoxide;
    - 1,403 crop claim rows against 1,274 distinct product-crop pairs;
    - deltamethrin 25% WDG listed with mosquito and cockroach targets in the crop section.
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
  quoted in them were therefore seen, for example that DDT was replaced for kala-azar because of documented
  resistance.
- **Not seen:** no systematic search had been run. No consumption or resistance table had been computed. The overlap
  table had not been produced as an output.

## Changed before registration, after an independent review (15 December 2026)

A `sonnet` code-and-plan review, run before deposit, found no critical faults. The following changes were made, each
covered by a test:
- Rodenticides and synergists are not counted, and crop-section claims against a pest or place are not crop claims.
  An exclusion log is written. Crop uses are distinct product-crop pairs, with a crop count and formulation types
  added.
- The diagnostic-concentration rule, procedure and number flags were added. The RR50 source is cited.
  - Status flags `no_control` and `dose_unverified` were added.
  - Mortality outside 0-100 is refused, and the Abbott value is rounded before banding.
  - Authors' words are read without regard to case.
- Sibling species are part of the record key. Keys are normalised, wider complex names are recognised, and
  conflicting values across linked reports are flagged.
- Guidance pairs gained life stage, vector source, monitoring rule and current/history status.
  - Larvicide pairs now name vectors from the Compendium (PDF p. 36), adding *Culex* rows for *Bacillus sphaericus*
    and pyriproxyfen.
  - Kala-azar DDT became a history pair.
  - Per-molecule net pairs were added on CIB&RC approval.
- Matching uses life stage, expanded vector names and case-free States, and the window is stated as a collection
  start year.
- A year with a 0 beside an unreported row is "not reported".
- Conference abstracts and inseparable multi-country studies are excluded by code.
- Added: the journal check, the Malaria Threats Map use, the size-rule word lists, period bands, the import column,
  the change metric, and the "association tested" value for question 4.
