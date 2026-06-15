# MVP — Component Walkthrough

This file describes what every piece of the MVP does and *why it lives
where it lives*. It is the bridge between the concept docs in the parent
folder (`01`–`07`) and the actual running code. The presentation can
walk it top-to-bottom as a live demo: each section maps to a concept
already established in the slides.

The agent's task: **given one of six aggregation products as an entry
point, write a `Snakefile` that produces all reachable downstream
products and prove it with `snakemake --dry-run`.**

The code lives in [`mvp/`](mvp/); throughout this document, code-file
names like `dag.py`, `tools.py`, etc. refer to files under that
directory. The full homework spec is in
[`ref/agents_homework.pdf`](ref/agents_homework.pdf).

---

## 1. The big picture

```
       ┌──────────────────────── agent.py ────────────────────────┐
       │                                                          │
   CLI │   --entry_point county_daily                             │
       │                                                          │
       │   1. compute_dag(entry_point)    ──── pure Python ───▶   │   dag.py
       │      → expected_outputs, edges          (DETERMINISTIC)  │
       │                                                          │
       │   2. seed data/{entry_point}.csv if missing              │   data/
       │                                                          │
       │   3. build_task_prompt(dag)      ──── string ────────▶   │   prompts.py
       │                                                          │
       │   4. CodeAgent(tools=[write_snakefile, validate],        │   smolagents
       │                model=LiteLLM(claude-haiku-4-5))          │   (harness)
       │                                                          │
       │   5. agent.run(task)                                     │
       │      ┌──────────────────────────────┐                    │
       │      │   plan → write_snakefile()   │  ──▶ Snakefile     │   tools.py
       │      │            ▼                 │                    │
       │      │       validate()             │  ──▶ subprocess    │   validate.py
       │      │            ▼                 │      snakemake     │
       │      │   OK?  → stop                │      --dry-run     │
       │      │   FAIL? → re-plan, loop      │                    │
       │      └──────────────────────────────┘                    │
       └──────────────────────────────────────────────────────────┘
```

The full agent loop is what we called an *agentic data flow* in
[`01_agentic_data_flows.md`](01_agentic_data_flows.md) — specifically
reading #2 ("agents that drive data flows"): the LLM decides the shape of
the workflow, the precomputed DAG constrains *what* it must produce, and a
real data tool (Snakemake) ratifies the result.

---

## 2. File-by-file

### `dag.py` — predetermined scaffold (guardrail by construction)

A ~80-line pure-Python module that, given an entry point, computes:

- the set of products that *must* be produced (`expected_outputs`),
- the edges of the canonical DAG (`(source, target, script)` triples),
- a single canonical interpretation of the two homework constraints
  (monotonic; temporal-before-spatial).

It is computed **once, with no planning loop**, and handed to the model —
so it is **scaffold**, and as a constraint it is the **guardrail by
construction** from [`03_guardrails_tools.md`](03_guardrails_tools.md)
§3.4. The agent never gets to disagree with the DAG about *what* the right
outputs are — the DAG is the spec, and the agent's only job is to translate
it into valid Snakemake syntax. (The word "plan" is reserved for the
agent's *action plan* — read DAG → write Snakefile → validate — which is
why this module is `dag.py`, not `plan.py`.)

Why pure Python and not part of the LLM's reasoning? Because this is the
kind of constraint a deterministic function expresses perfectly and an
LLM expresses unreliably. Reserving the LLM for the genuinely fuzzy part
(Snakefile authoring) is the same principle laid out in
[`05_traditional_tools.md`](05_traditional_tools.md) §6: *"agents
do not need new abstractions; they need the old ones to be
well-organised."*

Verify it independently:

```bash
.venv/bin/python dag.py
```

This prints the expected DAG for every one of the six entry points.

### `prompts.py` — the scaffold

The task prompt the agent reads on its first turn. This is the
**scaffold** from [`02_key_concepts.md`](02_key_concepts.md) §5 —
*what the model sees*, as opposed to *how it runs*.

It contains:

- the entry-point input path (a contract the agent can rely on),
- the **exact** list of expected outputs (the DAG's verdict),
- the three scripts available, with their argument signatures,
- the two hard constraints,
- a small Snakefile skeleton example,
- the tools and the loop pattern.

What it deliberately does *not* contain:

- the edges. We tell the agent which products to produce and which
  scripts exist; figuring out which script connects which pair of
  products is the LLM's actual cognitive task.

The split — *planner produces the targets, LLM figures out the rules* —
is what makes this a real agent demo and not a templating exercise.

### `tools.py` — the action surface

Two `@tool`-decorated functions. That's the entire surface the LLM can
touch:

| Tool | Signature | Effect |
|---|---|---|
| `write_snakefile` | `(content: str) -> str` | Overwrites `./Snakefile` with `content`. Returns a short confirmation. |
| `validate` | `() -> str` | Runs `snakemake --cores 1 --dry-run`, parses its planned outputs, compares to the DAG's expected set. Returns a string starting with `OK.` or `FAIL.` plus diagnostic. |

A narrow tool inventory is itself a guardrail
([`03_guardrails_tools.md`](03_guardrails_tools.md) §2.3): the
agent cannot delete files, install packages, hit the network, or run
arbitrary shell commands. The only thing it can *do* in the world is
overwrite one specific file and ask Snakemake whether it's right.

`validate()` deliberately bundles dry-run + parsing + comparison into one
tool call. This is the iterative repair loop's heartbeat: a single
high-signal verdict the agent can branch on.

### `validate.py` — the dry-run harness

Pure-Python wrapper around `subprocess.run(["snakemake", "--cores", "1",
"--dry-run"])` plus a small regex parser for the `output:` lines
Snakemake emits.

This is the **by-enforcement guardrail** half of the system. The planner
says *what should be true*; `validate.py` checks *what is actually true*
by running the real Snakemake binary. The two together form the
generate-validate loop the
[abstract](ref/abstract.md) calls out as a transferable pattern.

### `scripts/` — the traditional-tool layer

Three small pandas scripts:

- `agg_daily2monthly.py`
- `agg_monthly2yearly.py`
- `agg_county2state.py`

Each reads one CSV via `--input`, writes one CSV via `--output`,
group-by-aggregates `value`. These are the *only* things the Snakefile is
allowed to invoke. They are the boring, well-organised traditional
tooling from [`05_traditional_tools.md`](05_traditional_tools.md):
clear names, standard CLI conventions, explicit schemas.

In the homework variant, these scripts are provided and frozen; the
agent must use them as-is. Here we ship working implementations so the
demo can also execute end-to-end with `snakemake --cores 1` if you want
to.

### `agent.py` — the harness entry point

The main script. Does five things, in order:

1. **Parses CLI.** `--entry_point` is mandatory; `--model` defaults to
   `anthropic/claude-haiku-4-5` (overridable via env `MVP_MODEL`).
2. **Computes the DAG.** Calls `dag.compute_dag(entry_point)` and
   prints what it found so the demo audience can see the deterministic
   piece.
3. **Seeds the entry input.** If `data/{entry_point}.csv` doesn't exist,
   writes a tiny schema-correct fixture so `snakemake --dry-run` can
   complete its DAG resolution. This is harness-level setup; the agent
   doesn't see it.
4. **Wires the agent.** Builds the smolagents `CodeAgent` with the two
   tools and a `LiteLLMModel`. This is the *harness* in the sense of
   [`02_key_concepts.md`](02_key_concepts.md) §4 — orchestration,
   tool wiring, model selection.
5. **Runs `agent.run(task)`.** Hands control to the LLM. The agent then
   writes a Snakefile, calls `validate()`, reads the verdict, and loops
   until it sees `OK.` or hits `--max_steps`.

### `requirements.txt`

```
smolagents>=1.0    # the agent harness (HF; ~1k LOC core)
litellm>=1.50      # model-agnostic backend used by smolagents
snakemake>=8.0     # the workflow language being generated
pandas>=2.0        # used inside the scripts/
```

Pinned for reproducibility per
[`05_traditional_tools.md`](05_traditional_tools.md) §3.7. The
lockfile *is itself* a by-construction guardrail: the agent can't
hallucinate a different snakemake CLI.

---

## 3. Mapping to the concept docs

| MVP component | Concept docs |
|---|---|
| `LiteLLMModel(claude-haiku-4-5)` | `02 §2` (LLM), `04` (ecosystem layer), `07` (inference) |
| `CodeAgent` from smolagents | `02 §3–4` (agent + harness), `06 §3.1` (where smolagents falls) |
| `prompts.py` | `02 §5` (scaffold), `05 §4` (agent-facing docs as scaffold) |
| `tools.py` (two `@tool`s) | `03 §2` (tools), `02 §6` (skills — *not used here*, deliberately) |
| `dag.py` (predetermined DAG, scaffold) | `03 §3.4` (by-construction guardrail), `05 §3.5` (declarative workflow languages as guardrails) |
| `validate.py` (dry-run + parse) | `03 §3.1` (output / behavioural guardrail), `03 §3.4` (by-enforcement guardrail) |
| `scripts/` (pandas CLIs with `--input`/`--output`) | `05 §3` (traditional tools: schemas, naming, CLI conventions) |
| `requirements.txt` (pinned versions) | `05 §3.7` (reproducibility as guardrail) |
| `agent.py` runs `snakemake --cores 1 --dry-run` | `01` (agentic data flow, reading #1: agents-as-steps inside a declarative skeleton) |

What we deliberately *don't* use here:

- **Skills** (`02 §6`). The MVP is small enough that a single task prompt
  beats a Skill bundle. In a larger system this is exactly where a
  "write-a-pipeline" skill would live.
- **Reasoning / thinking modes** (`07 §7.5`). Claude Haiku 4.5 with low
  temperature handles this task without an extended thinking budget; the
  thinking cost wouldn't earn its keep.
- **Vector stores / MCP**. The tool surface is small enough to enumerate
  directly. If the agent needed access to organisational documents, MCP
  would be the right place to add it.

---

## 4. The repair loop in slow motion

What the audience should see, on a typical `county_daily` run:

```
[harness] entry_point        = county_daily
[harness] expected outputs   = [data/county_monthly.csv, data/county_yearly.csv,
                                data/state_daily.csv, data/state_monthly.csv,
                                data/state_yearly.csv]
[harness] expected edges     :
[harness]   county_daily   --[scripts/agg_daily2monthly.py]--> county_monthly
[harness]   county_monthly --[scripts/agg_monthly2yearly.py]--> county_yearly
[harness]   county_daily   --[scripts/agg_county2state.py]--> state_daily
[harness]   county_monthly --[scripts/agg_county2state.py]--> state_monthly
[harness]   county_yearly  --[scripts/agg_county2state.py]--> state_yearly
[harness] seeded entry input = data/county_daily.csv
[harness] handing off to agent (model=anthropic/claude-haiku-4-5)...

# smolagents prints its own thoughts/tool calls here. A typical trace:
#   Thought: I need to map each expected output to a script. ...
#   Code: write_snakefile("rule all: ...")    → "Wrote Snakefile (...)"
#   Code: validate()                          → "OK. ..." or "FAIL. ..."
#   (if FAIL) Thought: state_monthly is missing because I routed through state_daily; fix
#   Code: write_snakefile(...)
#   Code: validate()                          → "OK. ..."
#   Final answer: Snakefile is ready.

[harness] agent finished. Final report: ...
[harness] Snakefile written to .mvp/Snakefile
```

Most entry points converge in 1–2 iterations because the DAG gives
the agent the answer key for *what* to produce. The agent is doing real
LLM work — choosing which script connects which pair of products,
writing valid Snakemake syntax — but inside a tight, well-defined sandbox.

---

## 5. Verifying without an API key

The deterministic pieces of the MVP can be exercised without ever
calling an LLM. All shell snippets below assume you are inside the
`mvp/` directory:

```bash
cd mvp

# 1. The DAG
.venv/bin/python dag.py

# 2. The dry-run validator, against a hand-written Snakefile
echo 'rule all:
    input: "data/state_yearly.csv"

rule c2s:
    input:  "data/county_yearly.csv"
    output: "data/state_yearly.csv"
    shell:  "python scripts/agg_county2state.py --input {input} --output {output}"
' > Snakefile

.venv/bin/python -c "
import tools
from agent import _seed_entry_input
_seed_entry_input('county_yearly')
tools.set_entry_point('county_yearly')
print(tools.validate())
"
# → OK. ...
```

The full agent loop needs an API key. With `ANTHROPIC_API_KEY` set:

```bash
cd mvp
.venv/bin/python agent.py --entry_point county_daily
```

---

## 6. What this demonstrates for the presentation

The MVP is a deliberately small system that nonetheless touches every
concept introduced in the earlier documents:

- **Agentic data flow** (`01`): a real one, reading #2 — the agent
  constructs the DAG.
- **LLM / agent / harness / scaffold / skill** (`02`): each clearly
  identifiable in the file layout.
- **Tools vs guardrails, by-construction vs by-enforcement** (`03`): the
  planner *is* a guardrail; so are the Snakemake grammar and the dry-run
  parser. The agent has exactly two tools.
- **Ecosystem layers** (`04`): a stack assembled top-down — Claude
  Haiku at the model layer, smolagents at the harness layer, our `agent.py`
  + `prompts.py` at the scaffolding layer. None of it is touching
  pretraining or post-training.
- **Traditional tools** (`05`): the Snakefile itself, the pandas CLIs,
  the lockfile, the directory conventions, the `--input` / `--output`
  flags — all reused, none reinvented.
- **Open components** (`06`): every piece in the stack is open source
  (smolagents, LiteLLM, Snakemake, pandas); only the model is hosted.
- **Inference** (`07`): the static parts of the prompt (constraints,
  script docs, Snakefile example) are cacheable; the DAG output is
  not. A real deployment would lift this into a cached prefix.

> Build the cheap deterministic guardrails first (planner, Snakemake
> grammar, dry-run). Hand the LLM exactly the part that isn't
> deterministic. Let it loop against a hard verdict. **That is the
> pattern; everything else is variations.**
