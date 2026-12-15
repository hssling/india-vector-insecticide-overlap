# Screening protocol (evidence map of insecticide resistance in Indian vectors)

Fixed before any search. Rules in code: `src/vio/evidence.py`; record handling `src/vio/search.py`, `src/vio/screen.py`,
`src/vio/review.py`.

1. Records from the four queries (mosquito and sand-fly, PubMed and Europe PMC; `data/search/evidence_map.yaml`) and
   the hand-search records (journal check of the *Journal of Vector Borne Diseases* and *Indian Journal of Medical
   Research*; sources cited by the WHO Malaria Threats Map for India) are merged on PMID, DOI, or title and year
   (`vio.search.dedupe`). Above 1,500 merged records the word rule of the analysis plan applies, with its check.
2. Title and abstract screening by two independent `claude-sonnet-5-5` passes, neither seeing the other's decisions.
   A record is kept for full text if either pass keeps it (`vio.review.ta_keep`).
3. Full-text eligibility by the same two passes; disagreements are resolved by reading the full text again with both
   reasons shown, and the choice and its reason are recorded. A record whose full text cannot be obtained is listed as
   "full text not obtained", never judged from its title.
4. Include (`vio.evidence.eligible`): Indian field populations of *Anopheles*, *Aedes aegypti*, *Ae. albopictus*,
   *Culex* or *Phlebotomus argentipes*; tested with a WHO tube or bottle test, a CDC bottle test, a larval bioassay
   (WHO diagnostic dose or resistance ratio), or with a resistance mechanism characterised. Laboratory-selected strains
   only if they test cross-resistance. Exclude reviews (their primary studies are screened instead), conference
   abstracts, and reports not in English. Preprints are included and marked. Multi-country studies count only where
   Indian results can be separated.
5. Status (`vio.evidence.status_of`), fixed before the search:
   - only the WHO discriminating (diagnostic) concentration gives a status; another dose is an intensity record, and
     an unconfirmed dose is flagged `dose_unverified`;
   - adult WHO tests (sand flies use the same bands): Abbott correction at 5-20% control mortality, test invalid above
     20%, corrected value rounded to one decimal; 98% or more susceptible, 90% to under 98% possible resistance,
     under 90% resistant; no control mortality reported is flagged `no_control`;
   - larval tests: a WHO diagnostic dose takes the same bands; otherwise RR50 under 5 susceptible, 5 to 10 moderate
     (counted as possible), over 10 resistant (Mazzarri and Georghiou 1995, PMID 8551300);
   - CDC bottle tests: status as the authors report it, flagged;
   - wall-cone, intensity and synergist assays and mechanism-only reports: supporting records, no status;
   - no mortality figure: the authors' status, flagged `status_source = author` (tolerant, incipient, suspected or
     possible resistance count as possible).
6. One record is one test: species (or complex) x sibling species x active x diagnostic concentration x district x
   collection year x method (`vio.evidence.record_key`; names compared case-free). Values that differ between linked
   reports are flagged (`conflicts`) and settled by reading both reports. A survey published more than once is one record from the fullest report, with
   the other papers linked; a pooled multi-district result is one record listing all its States; complex members are
   recorded at complex level with the sibling species noted.
7. The author checks a random 10 per cent of decisions (at least 50, seed 20261215, `vio.review.audit_sample`) and every
   included study's key figures. Above 5 per cent wrong, the cause is corrected and that stage is screened again.
