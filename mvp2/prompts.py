"""Task prompt for the smolagents agent — MVP2 (loosened guardrail).

This is still the *scaffold* (see ../02_key_concepts.md §5): everything the
model reads each turn. The difference from ../mvp/prompts.py is what it does
NOT contain: it does NOT hand the agent the exact list of expected outputs.

In the mvp, dag.compute_dag() computed that list and we pasted it in here — a
guardrail *by construction*. In mvp2 we delete that and instead describe the
*pattern* (the lattice + the two aggregation rules) and make the LLM DERIVE the
reachable product set and the edges itself. The domain knowledge moved from
code-the-validator-owns into prose-the-model-reads: by construction -> by
instruction. The only thing that still checks the answer is validate() (and only
if the oracle is enabled).
"""
from __future__ import annotations

PRODUCT_LATTICE = """\
There are exactly six dataset products, one per cell of this lattice:

               daily            monthly           yearly
   county      county_daily     county_monthly    county_yearly
   state       state_daily      state_monthly     state_yearly

Each product is named "<spatial>_<temporal>" and lives at data/<product>.csv.
Aggregation only ever moves to a COARSER grain:
   - temporal:  daily -> monthly -> yearly   (same spatial grain)
   - spatial:   county -> state              (same temporal grain)"""

CONSTRAINTS = """\
Two hard constraints on the DAG you build:

  1. Monotonic aggregation (smaller -> larger only):
       spatial:  county -> state             (never state -> county)
       temporal: daily -> monthly -> yearly  (never the reverse, never daily -> yearly directly)

  2. Temporal before spatial:
       Build the temporal chain at the source spatial grain first, then
       fan out spatially. e.g. for entry_point=county_daily, state_monthly
       must be produced as county_monthly -> state_monthly, NOT as
       state_daily -> state_monthly."""

SCRIPT_DOCS = """\
Three aggregation scripts are available in scripts/ — and ONLY these.
Each script reads one CSV and writes one CSV, both via --input and --output:

  scripts/agg_daily2monthly.py  --input <daily.csv>   --output <monthly.csv>
      Aggregates a *_daily dataset to *_monthly (same spatial grain).

  scripts/agg_monthly2yearly.py --input <monthly.csv> --output <yearly.csv>
      Aggregates a *_monthly dataset to *_yearly (same spatial grain).

  scripts/agg_county2state.py   --input <county_*.csv> --output <state_*.csv>
      Aggregates a county_* dataset to the corresponding state_* dataset
      (same temporal grain).

You may NOT invent new scripts or write aggregation logic yourself."""

SNAKEFILE_EXAMPLE = """\
A Snakefile is a Python-syntax file describing rules. The first rule
(conventionally `rule all`) declares the final targets via `input:`.
Each downstream rule declares its `input:`, `output:`, and a `shell:`
command that consumes input and produces output. Snakemake then resolves
the DAG.

Skeleton (illustrative — NOT for this entry point):

    rule all:
        input:
            "data/county_monthly.csv",
            "data/state_daily.csv",

    rule county_daily_to_county_monthly:
        input:
            "data/county_daily.csv"
        output:
            "data/county_monthly.csv"
        shell:
            "python scripts/agg_daily2monthly.py --input {input} --output {output}"

All your output paths must follow the convention `data/<product>.csv`."""

TOOL_USAGE = """\
You have two tools:

  write_snakefile(content: str)
      Overwrites the Snakefile in the project root.

  validate()
      Runs `snakemake --cores 1 --dry-run` and reports whether your
      Snakefile is acceptable. Returns a string starting with "OK." on
      success or "FAIL." otherwise.

Loop pattern:
  1. Work out the full set of products reachable from the entry point, and
     which scripts connect them.
  2. Call write_snakefile(...) with your Snakefile content.
  3. Call validate().
  4. If the result starts with "OK.", you are done — stop.
  5. If it starts with "FAIL.", read the diagnostic, fix the Snakefile,
     and go back to step 2. Stop after at most a few iterations even if
     you cannot fix the error; report what you found."""


def build_task_prompt(entry_point: str) -> str:
    """Build the scaffold for MVP2.

    Note the signature: it takes only the *entry point*, NOT a precomputed
    Dag. The agent is never told the expected output set — it must derive it
    from PRODUCT_LATTICE + CONSTRAINTS below.
    """
    return f"""\
You are configuring a Snakemake workflow.

ENTRY POINT
-----------
The user has placed a single input CSV at:

    data/{entry_point}.csv

You may assume this file exists and is valid input.

YOUR JOB
--------
Starting from the entry point, your Snakefile must produce EVERY product that
is reachable from it by aggregation under the rules below — no more, and no
fewer. The exact set is NOT given to you: you must work out which products are
reachable and which scripts connect them.

PRODUCT LATTICE
---------------
{PRODUCT_LATTICE}

CONSTRAINTS
-----------
{CONSTRAINTS}

AVAILABLE SCRIPTS
-----------------
{SCRIPT_DOCS}

SNAKEFILE FORMAT
----------------
{SNAKEFILE_EXAMPLE}

TOOLS AND LOOP
--------------
{TOOL_USAGE}

Begin by enumerating, out loud, the products reachable from {entry_point} and
the edges between them. Then write the Snakefile and validate.
"""
