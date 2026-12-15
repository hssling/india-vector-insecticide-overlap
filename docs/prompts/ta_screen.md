# Title and abstract screening: insecticide resistance in Indian disease vectors (study 31)

Decide for each record whether its full text should be read. Judge only from the title and abstract (a record from the
WHO Malaria Threats Map may show only a citation: judge from that).

**Include** if it may report, for India (or with Indian results that could be separated in a multi-country study):
- an insecticide susceptibility or resistance test of field-collected *Anopheles*, *Aedes aegypti*, *Aedes
  albopictus*, *Culex* or the sand fly *Phlebotomus argentipes*: WHO tube or bottle test, CDC bottle test, larval
  bioassay (diagnostic dose or LC50 / resistance ratio), cone or intensity or synergist assay; or
- a resistance mechanism in such vectors (kdr or other sodium-channel mutations, ace-1, esterases, GSTs, P450s); or
- a laboratory-selected strain tested for cross-resistance; or
- whether agricultural or household insecticide use is related to resistance in these vectors.

A field or entomological study counts if it may report susceptibility tests, even if the abstract only says testing was
done. Preprints count.

**Exclude** if it is clearly any of these (give the reason word):
- `not_india` no Indian vector populations or data
- `not_vector` not one of the vectors above (for example houseflies, cockroaches, ticks, crop pests)
- `not_testing` no susceptibility test and no mechanism (for example efficacy of a spray or net on biting or
  malaria cases, new compounds or plant extracts tested only on a laboratory colony, ecology, modelling)
- `review` review, editorial, guideline or commentary
- `abstract_only` conference abstract
- `not_english`
- `duplicate` the same report as another record in your batch (give that record's id in the reason)

When in doubt, include. A record with no abstract: include unless the title alone makes an exclusion certain.

**Output:** a CSV file with the header `id,decision,reason` and one row per record in the batch, in batch order;
`decision` is `include` or `exclude`; `reason` is the reason word for an exclusion (empty for an inclusion).
