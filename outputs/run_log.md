# Run log (Phase 2)

## Overlap register (src/03_overlap.py), 16 December 2026

Result: 19 public-health actives, 11 also registered on crops (all 11 with a food crop); 36 household actives, 18 also
on crops; 11 both public-health and household; 7 in all three registers.

Compared with what was disclosed before registration (the code review's test run: about 22 public-health actives, 13
on crops, and 37 household, 19 on crops, before the exclusion rules, counting zinc phosphide and piperonyl butoxide):
- the frozen exclusion rules (rodenticides, synergists) remove piperonyl butoxide from the public-health count and zinc
  phosphide from the household and household-crop counts: first run 21 public-health (13 on crops), 36 household (18);
- DEV-3 then removes triflumezopyrim and spinetoram, whose only public-health row is a table heading carried as a row
  (study 24 row mup_insecticide-01259, PDF p. 88): 19 public-health (11 on crops).
No other difference.

## Consumption (src/04_consumption.py), 16 December 2026

Reported national consumption, all uses (DPPQS table 10), for the 44 public-health or household actives. 2024-25: 24
reported, 11 reported as zero on every row naming them (among them temephos, Bti, pirimiphos-methyl, chlorpyrifos-methyl,
fenitrothion, cyfluthrin), 9 with no row ("not reported", among them DDT, Bacillus sphaericus, metofluthrin).
Imports (table 7) are read only from rows naming one active; the import table's abbreviated codes are resolved for the
six public-health or household actives they name (data/dppqs_import_aliases.csv, plus DDVP = dichlorvos); every other
import name is left unassigned and listed in outputs/imports_unassigned_names.csv.

## Searches and hand-search (src/05_search.py, src/06_hand_search.py), 16 December 2026

Four registered searches: PubMed mosquito 1,219, Europe PMC mosquito 1,014, PubMed sand fly 74, Europe PMC sand fly 70;
each retrieved exactly the count the database reported. 2,377 records, 1,316 after merging; the size rule (more than
1,500) does not apply. Journal check: see outputs/journal_check.csv and DEV-4. WHO Malaria Threats Map (India rows
through WHO's public xMart service, FACT_PREVENTION_VIEW): 81 cited sources; 42 already among the records; 5 with a
PubMed record added; 34 without one (reports, theses) added as citation-only records. Records to screen: 1,353.

## Title-and-abstract screening (src/07_ta_batches.py, src/08_review_refs.py), 16 December 2026

1,353 records in 14 batches; pass 1 `claude-sonnet-5-5`, pass 2 `claude-haiku-5-5` (DEV-1); no batch was stopped by the
provider's filter. The excluded reviews of insecticide resistance in Indian vectors (T0007, T0424, T0459, T0816, T0859,
T1022, T1045) had their reference lists read from Europe PMC (data/search/review_refs_log.csv; T0459 has no PMID and
T0816 and T1045 have no reference list in Europe PMC): 169 further records (cited PubMed records and citation-only
records) were screened in batches T15-T16 by the same two readers. Total 1,522 records: 432 kept for full text, 1,090
excluded; the two passes agreed on 94.9% of decisions.

## Full text (src/09_fulltext.py), 16 December 2026

Of 432 records kept at title and abstract, full text was obtained for 136 (Europe PMC 88, PMC 14, open-access PDF
listed by OpenAlex 34, DEV-5) and not obtained for 296 (data/fulltext/not_obtained.csv; mostly older issues of the
Indian Journal of Malariology, Journal of Communicable Diseases and Journal of Vector Borne Diseases). Before reading
(DEV-6): one retracted paper (PMID 35025867) and two notices excluded; one text was a front page only (not obtained).
132 papers in 32 extraction batches (data/extraction/batches.csv).

## Re-reading and reconciliation (16 December 2026)

- 31 packs (88 papers with any disagreement; X22 had none) re-read by `claude-sonnet-5-5`, which wrote every row of each disputed paper (`data/extraction/adjudicated/`) and logged each value decision (`data/extraction/adjudication/`, joined in `adjudication.csv`).
- Two printed values not usable as numbers were moved to notes: a control mortality printed "0-5%" (below the Abbott threshold) and an exposure printed "15 and 30 min".
- Linked reports (DEV-7): rows of one paper are never merged; a link needs a stated district and year; 15 value conflicts in four paper pairs were re-read (`conflicts.csv`): three pairs are different tests (`link,separate`); in the fourth (Dhar and Alirajpur, alpha-cypermethrin 2017) one paper reports a first test and the repeat, the other only the repeat, which is no conflict (the fuller report is kept).
- Consistency sweep: the insectary-adapted lines of pmid:39260695 are laboratory colonies under the frozen field-population rule (4 rows marked `no`); pooled multi-district rows that repeat a district row of the same paper are dropped (`drop_pooled_overlaps`).
- Result: 93 papers included, 42 excluded, 297 not obtained; 1,403 test records (587 resistant, 172 possible, 313 susceptible, 331 without a status: supporting or no usable figure).

## Evidence map (16 December 2026)

- `_canon` had read the coded answer "none" as a blank; fixed (test `test_coded_none_is_a_value_not_a_blank`), comparison rerun: no value disagreement changed, 107 agreed papers keep "none" for question 4.
- Test actives normalised (`data/test_active_aliases.csv`: strain names of Bti and B. sphaericus, deltamethrin with PBO); three vector-control actives outside the register classed in `data/irac_vector_extra.csv` (bendiocarb 1A, fenthion 1B, dieldrin 2A with the reason).
- Current States through `data/state_moves.csv` (Godda to Jharkhand; Khammam, Mahabubnagar, Warangal to Telangana).
- Outputs: `tests.csv` (1,403 records), `table2.csv` (199 cells), `resistance_by_active.csv`, `table1.csv` (22 actives on crops and in public-health or household use), `q4.csv` (included papers: none 72, mentioned 21, measured 0, association tested 0).

## Programme-guidance check (16 December 2026)

- `match` now drops tests with no stated collection year before the window (it cast year to int); author- and CDC-based resistant counts are given beside each total.
- `outputs/table3.csv`: 30 pairs (29 current, 1 history without counts), window collection start 2016-2026 (search year 2026); 14 current pairs have documented resistance in the window.

## Figures and supplement (16 December 2026)

- `src/14_figures.py`: Fig. 1 register overlap (UpSet-style), Fig. 2 reported national consumption of the 11 public-health actives also on crops (2025-26 dashed and open, provisional; "not reported" a gap), Fig. 3 evidence map (species x class x period; number = tests with a status, shade = share resistant, sequential blue), Fig. 4 PRISMA 2020 flow. PNG 600 dpi, TIFF 1200 dpi LZW, EPS; all 6.75 in wide or less. Each PNG read: year labels rotated (they touched), PRISMA "other methods" arrow routed at right angles.
- `src/15_supplement.py`: `supp_S1.xlsx`, 16 sheets (1,403 test records; 256 with no collection year listed apart).
- Committed text check: no quoted passage over 74 characters in any extraction or log file.

## Corrections at the draft's accuracy review (16 December 2026)
- Malaria Threats Map: 39 cited sources were added (5 with a PubMed record, 34 citation-only); two citation-only entries carried the same title, so they make 37 records (PRISMA count).
- Not obtained (296 rows plus one front page only = 297): about a third are from Indian journals (J Vector Borne Dis 36, Indian J Malariol 26, J Commun Dis 18, Indian J Med Res 14, Indian J Exp Biol 5, J Environ Biol 5); of 253 with a year, 127 are before 2010 and 65 from 2016 on. The earlier note 'mostly older issues of' Indian journals overstated this.
- Table 3 now gives window_tests (every classed test of the pair in the window) as the denominator beside resistant_tests (`vio.programme.match`).
- DEV-9 recorded (Indian Journal of Malariology in the journal check).
