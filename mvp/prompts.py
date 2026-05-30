"""Task prompt for the smolagents agent.

This is the *scaffold* (see ../02_key_concepts.md §5): everything the
model reads each turn that isn't the harness or the tools themselves.

We deliberately do NOT tell the agent which script connects which two
products. That edge inference is the LLM's job. We do tell it:
  - the entry point (input it can rely on existing)
  - the exact list of expected outputs (the by-construction guardrail)
  - the three scripts available and what each one does
  - the two aggregation constraints
  - the validation rubric ("done" = validate() returns OK.)
"""
from __future__ import annotations

from plan import Plan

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

All your output paths must follow the convention `data/{product}.csv`."""

TOOL_USAGE = """\
You have two tools:

  write_snakefile(content: str)
      Overwrites the Snakefile in the project root.

  validate()
      Runs `snakemake --cores 1 --dry-run` and checks that the planned
      outputs exactly match the expected set. Returns a string starting
      with "OK." on success or "FAIL." otherwise.

Loop pattern:
  1. Reason about which scripts connect which products.
  2. Call write_snakefile(...) with your Snakefile content.
  3. Call validate().
  4. If the result starts with "OK.", you are done — stop.
  5. If it starts with "FAIL.", read the diagnostic, fix the Snakefile,
     and go back to step 2. Stop after at most a few iterations even if
     you cannot fix the error; report what you found."""


def build_task_prompt(plan: Plan) -> str:
    expected_listing = "\n".join(f"  - {p}" for p in plan.expected_outputs)
    return f"""\
You are configuring a Snakemake workflow.

ENTRY POINT
-----------
The user has placed a single input CSV at:

    {plan.entry_input}

You may assume this file exists and is valid input.

EXPECTED OUTPUTS
----------------
Your Snakefile must produce EXACTLY this set of output files, no more
and no fewer:

{expected_listing}

(If this list is empty, the entry point is already at the top of the
aggregation lattice and the Snakefile should declare `rule all` with no
inputs.)

AVAILABLE SCRIPTS
-----------------
{SCRIPT_DOCS}

CONSTRAINTS
-----------
{CONSTRAINTS}

SNAKEFILE FORMAT
----------------
{SNAKEFILE_EXAMPLE}

TOOLS AND LOOP
--------------
{TOOL_USAGE}

Start by reasoning about which scripts connect the entry point to each
expected output. Then write the Snakefile and validate.
"""
