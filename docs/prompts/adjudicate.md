# Settling extraction disagreements (study 31)

Two independent readers extracted the same papers with `docs/prompts/extract.md` (read it first: its columns and rules
bind you too). For the papers in your group they disagree on eligibility, on a value, or on whether a test exists. You
are given, for each paper: the list of disagreements (`key, field, pass1, pass2`; a `key` is the paper, or the paper
and the test's record key; field `row` means only one reader wrote that test), both readers' rows, and the full text.

Read the full text again and decide.

1. **Log.** For every listed disagreement whose `field` is not `row`, write one row to your log CSV with the header
   `key,field,pass1,pass2,decision,reason`: copy `key, field, pass1, pass2`, put the value you chose in `decision`
   (empty only if the paper gives no value: then write `none`), and in `reason` one short sentence citing where in the
   paper (e.g. "Table 2, Koraput row: 42/100 dead"). Disagreements with field `row` (a test only one reader wrote) are
   not logged by you: they are settled by your rows in step 2.
2. **Settled rows.** For every paper in your pack write ALL its rows (its one paper row and every test row, including
   the tests both readers agreed on) to your rows CSV, with exactly the header of `docs/prompts/extract.md`. These rows
   replace both readers' rows for that paper. Keep an agreed row as it is unless the text plainly contradicts it; if
   you change one, add a log row with field `agreed:<column>` and the reason. Split or pool tests as extract.md says
   (one row per species x insecticide x concentration x district x year x method where the paper gives them).

Decide from the paper only. Do not guess a value the paper does not give; leave it empty. Do not compute a resistance
status: the code does that from the values.
