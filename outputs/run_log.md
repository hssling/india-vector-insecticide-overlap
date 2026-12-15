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
