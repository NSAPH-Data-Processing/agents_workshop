# MVP — Agent-Generated Snakemake Workflow

A small `smolagents` agent that, given one of six dataset products as an
entry point, generates a `Snakefile` describing the rest of the
aggregation pipeline and validates it with `snakemake --dry-run`. If the
dry-run reports the wrong set of outputs (or fails outright), the agent
reads the diagnostic and rewrites the Snakefile until it stabilises.

Built as the live-demo MVP for the Harvard IT Summit presentation on
*Configuring AI Agents for Data Workflows*. See
[`../08_mvp.md`](../08_mvp.md) for a component-by-component walkthrough
and the mapping back to the concept docs in the parent folder.

## Quick start

```bash
# from this directory
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

export ANTHROPIC_API_KEY=sk-ant-...   # or set up another LiteLLM provider

.venv/bin/python agent.py --entry_point county_daily
```

By default the agent uses `anthropic/claude-haiku-4-5` via LiteLLM. Pass
`--model` (or set `MVP_MODEL`) to use anything LiteLLM supports
(`openai/gpt-...`, `gemini/...`, `ollama/...`, etc.).

## CLI

```
python agent.py --entry_point {county_daily | county_monthly | county_yearly
                              | state_daily  | state_monthly  | state_yearly}
                [--model <litellm-model-id>]
                [--max_steps N]
```

## Approach (one paragraph)

The set of products reachable from any entry point — and the edges that
connect them — is fully determined by two constraints (monotonic
aggregation; temporal before spatial). That is a deterministic
function, so it is computed in pure Python (`dag.py`) and the agent is
told only *what* to produce, not *how*. The LLM's job is to translate
that spec into a valid Snakefile that wires the three provided scripts
together correctly. A `validate()` tool runs `snakemake --cores 1
--dry-run`, parses its `output:` lines, and reports whether the planned
DAG matches the expected outputs. The agent loops until `validate()`
returns `OK.` or `max_steps` is reached.

This split — predetermined **DAG** + LLM-driven Snakefile authoring +
dry-run validation loop — is the same pattern documented in
[`../03_guardrails_tools.md`](../03_guardrails_tools.md) §3.4, and the two
guardrail kinds fall on either side of the loop: the DAG (`dag.py`) is
predetermined **scaffold** (a guardrail *by construction* — there is no
planning loop), the dry-run validator is **harness** (a guardrail *by
enforcement* — the validation loop), and the agent operates in the bounded
space they define. (The agent's *action plan* — read DAG, write Snakefile,
validate — lives in the harness; that is why the spec module is `dag.py`,
not `plan.py`.)

## Files

| File | Role |
|---|---|
| `agent.py` | Main entry point. Computes the DAG, seeds a placeholder input CSV if needed, wires up the smolagents `CodeAgent`, runs the loop. |
| `dag.py` | Deterministic spec — the expected aggregation DAG — for the six-product lattice, computed once (no planning loop). Scaffold — a guardrail *by construction*. |
| `prompts.py` | Builds the task prompt the agent reads. The scaffold layer. |
| `tools.py` | Two `@tool`-decorated functions: `write_snakefile` and `validate`. The agent's action surface. |
| `validate.py` | Runs `snakemake --dry-run`, parses its output, compares with expected outputs. |
| `scripts/` | The three aggregation scripts (`agg_*.py`) the Snakefile is required to use. |
| `data/` | Input CSVs (entry point) and Snakefile outputs (other products). |

## Notes / limitations

- The actual aggregation scripts in `scripts/` are working pandas
  implementations sufficient for the demo. In the homework variant, the
  scripts would be provided.
- `data/{entry_point}.csv` is auto-seeded with a tiny schema-correct
  fixture if missing, so `snakemake --dry-run` can complete its DAG
  resolution. Replace it with real data before running the workflow for
  real (`snakemake --cores 1`).
- The agent loop is capped at `--max_steps` (default 8). Most entry
  points converge in 1–2 iterations.
