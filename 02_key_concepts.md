# 02 — Key Concepts: LLM, Agent, Harness, Scaffolding, Skills

The presentation talks about *agentic data flows* (see
[`01_agentic_data_flows.md`](01_agentic_data_flows.md)). To do that well we
need to be precise about a second cluster of terms that are often used
loosely and sometimes interchangeably:

- **LLM** — the underlying model
- **Agent** — the system that uses the model to act
- **Harness** — the execution layer around the model
- **Scaffolding** — the behaviour-shaping layer around the model
- **Skills** — modular, reusable capability packages the agent can load

Practitioners disagree on the edges of these terms, and vendor marketing
blurs them further. This document picks the most defensible definitions
(based on Anthropic, HuggingFace, MongoDB, and LangChain writing as of 2026)
and shows how the pieces fit together.

---

## 1. The one-line summary

> **LLM + Scaffold + Harness = Agent. Skills are pluggable capability
> packages an agent can load on demand.**

Everything below unpacks that sentence.

---

## 2. LLM — the model

An **LLM (large language model)** is a trained neural network that maps text
input to text output. Examples: Claude (Opus, Sonnet, Haiku), GPT-4/5, Gemini,
Llama, Qwen.

Important properties of the *bare model*:

- **Stateless.** It has no memory between API calls.
- **No loop.** It produces one response and stops.
- **No external access.** It cannot read files, call APIs, or browse the
  web on its own.
- **Probabilistic.** The same prompt can produce different outputs.

By itself, an LLM is a *text completion function*. It is not yet an agent,
and it cannot do anything in the world. To make it useful for multi-step
work — investigating a bug, filling out a report, running a data pipeline —
you have to put a system around it. That system is the agent.

---

## 3. Agent — the model running in a loop

An **agent** is an LLM placed inside a control loop that lets it observe,
decide, act, and observe again until a goal is reached.

A common minimal loop is:

```
   ┌──────── goal / new input ────────┐
   │                                  │
   ▼                                  │
  plan  ──►  pick tool  ──►  execute tool  ──►  observe result
   ▲                                                       │
   └─────────── revise plan with new info ◄────────────────┘
```

So the agent is *not* just the model — it is the **model + the surrounding
machinery that turns single-turn text generation into a closed loop with
tools, memory, and state.**

The Anthropic *Building Effective Agents* writeup makes a finer-grained
distinction that's worth keeping in mind:

- **Workflow:** the LLM is called inside *predefined* code paths a human
  wrote. The control flow is fixed; the LLM only fills in reasoning at known
  steps.
- **Agent:** the LLM *itself decides* the sequence of steps and tool calls.
  The control flow is emergent.

The word "agent" in industry usage covers both, but knowing which one you
actually have matters for design, evals, and safety.

---

## 4. Harness — how the agent runs

The **harness** is the execution layer around the model. It's the code that
*actually runs the loop*. LangChain's working definition (Vivek Trivedi) is
useful here:

> "Every piece of code, configuration, and execution logic that isn't the
> model itself."

A widely cited MongoDB breakdown lists **six components** that any serious
harness has to provide:

| Component | What it does |
|---|---|
| **Orchestration & tool use** | The engine that *runs the loop* — call the model, read its decision, dispatch the chosen tool, feed the result back, decide whether to continue or stop. Bridges the model's *text* ("call `run_sql` with these args") to *actual execution*, and enforces termination (max iterations, goal-met checks) so it can't loop forever. Owns the operational plumbing of calling tools: connectivity, retries, rate limits, timeouts, and sandboxing of model-generated code. |
| **State & persistence** | The execution bookkeeping of a *single run*, saved durably: where in the plan we are, which steps are done, intermediate outputs, and **checkpoints** so a long run can **resume after a crash** instead of restarting from zero. *Mechanical*, not semantic. |
| **Memory** | What the agent *knows over time*. **Working memory** = the context curated for the current turn (bounded by the context window). **Long-term memory** = facts kept across runs — **episodic** ("what happened before") and **semantic / entity** ("this customer is EU-resident"), usually backed by a vector store. *Memory ≠ context window:* the window is the scratchpad; memory is the store the harness pages in and out of it. |
| **Security & governance** | *What the agent is allowed to do, on whose behalf.* **Identity propagation** (the agent acts *as* a scoped identity, not a god account), **permission scoping** (least privilege — read `staging`, not `prod`), and **audit logs** (immutable record of who did what, when). Needed precisely because an agent picks its actions *at runtime*, so you can't pre-review them — you constrain and record instead. Home of the **guardrails** in `03`. |
| **Observability** | The **trace** — an inspectable timeline of what the agent *actually did*: the prompt sent, the model's reasoning/plan, each tool call (args + result), tokens and latency per call, and the outcome. How you debug a system whose control flow you didn't write. Tools: LangSmith, Langfuse, Arize Phoenix, OpenTelemetry. |
| **Evals** | Out-of-band tests that *score* the agent against success criteria — the agent's version of a test suite + CI. You can't `assertEqual` a non-deterministic system, so evals use a **dataset** of tasks + **graders** (deterministic checks, LLM-as-judge, human review) + **metrics** (success rate, schema-validity, tokens/task, regressions). How you know a prompt change or model upgrade made things *better*, not secretly worse — and the basis for deciding a system is safe to deploy. |

Three useful framings sit on top of this list:

- **Grouped by purpose:** orchestration makes the agent *act*; state makes
  runs *durable*; memory makes it *informed*; governance makes it *safe*;
  observability is *for the engineer*; evals are *for the ship decision*.
- **Contrast pairs that are easy to confuse:** orchestration vs. state (*run
  the loop* vs. *survive a crash*); memory vs. state (*semantic facts* vs.
  *mechanical checkpoint*); governance vs. observability (*audit "allowed?"*
  vs. *trace "what happened?"*).
- **Mapped to the MVP:** `validate.py` is the **evals** component; the
  `smolagents` loop is **orchestration**; `03`'s guardrails live under
  **security & governance**.

The deliberate point of the harness framing is to make clear that **the LLM
is the smallest part of an agent system.** Most engineering effort goes into
the harness, not the model. (The analogy people draw is to Google's 2015
"Hidden Technical Debt in ML Systems" diagram, where the actual ML code is a
tiny box in a vast sea of infrastructure.)

In practice you don't usually build a harness from scratch — you adopt one:

- **General agent frameworks:** LangGraph, LlamaIndex Workflows, CrewAI,
  AutoGen, Pydantic AI
- **Coding agents (specialised harnesses):** Claude Code, Cursor, Aider,
  Codex CLI
- **Managed runtimes:** Anthropic Managed Agents, OpenAI Assistants, AWS
  Bedrock Agents

Choosing a harness is one of the most consequential architectural decisions
in an agentic system.

---

## 5. Scaffolding — what the model sees

**Scaffolding** is the layer that shapes how the model *perceives* its task
and its environment. Where the harness is concerned with *how the loop
runs*, the scaffold is concerned with *what the model sees on each turn*.

The scaffold includes:

- The **system prompt** (role, goals, constraints, style)
- **Tool descriptions / specifications** (names, parameters, when to call)
- **Context management** (what gets included, summarised, or dropped from
  the working context)
- **Output parsing** (how the model's free-form text is turned into
  structured actions)
- **Examples and few-shot demonstrations** baked into the prompt

Where harness and scaffold meet:

| | Scaffold | Harness |
|---|---|---|
| **Question it answers** | What does the model see? | How does the loop run? |
| **Layer** | Prompt + context + tool specs | Code + infrastructure |
| **Changed by** | Prompt engineers / skill authors | Platform / agent engineers |
| **Failure mode if bad** | Model misunderstands the task | Loop crashes, leaks, or hangs |

The terms are *often used interchangeably*, and HuggingFace's agent glossary
explicitly notes this. For the presentation, the cleanest line to draw is:

- **Scaffold = the prompt-side stack** (what the model reads)
- **Harness = the runtime-side stack** (what runs the model)

Both are essential. Neither replaces the other.

---

## 6. Skills — modular, reusable capabilities

**Skills** are a more recent concept (Anthropic's "Agent Skills", launched
2025, now an [open standard](https://agentskills.io)). They are the most
concrete and most easily over-hyped of these terms, so it's worth being
precise.

A **Skill** is a directory on the filesystem containing:

- A required `SKILL.md` file with YAML frontmatter (`name`, `description`)
  and a body of instructions
- Optional additional Markdown files (deeper reference / sub-workflows)
- Optional scripts (Python, Bash) the agent can run
- Optional resources (templates, schemas, examples)

What makes Skills *Skills* — and not just "a folder of stuff" — is **progressive
disclosure** via a three-level loading model:

| Level | When loaded | Token cost | Content |
|---|---|---|---|
| **1. Metadata** | Always, at startup | ~100 tokens / skill | `name` + `description` from YAML frontmatter |
| **2. Instructions** | When the skill is triggered | Under ~5k tokens | The body of `SKILL.md` |
| **3. Resources / code** | Only when explicitly referenced | Effectively unlimited | Bundled files, scripts, reference docs |

The agent sees every skill's *description* up front (cheap) and only pulls in
the full instructions or bundled files when a task matches. Scripts execute
in a sandbox and only their *output* enters the context — the script code
itself never does. This makes Skills cheap to install in bulk and economical
to use selectively.

**Skill vs tool** (an important distinction):

- A **tool** is a single function the agent can call. (`search_web(query)`,
  `read_file(path)`.)
- A **skill** is a *package* — instructions, possibly several tools or
  scripts, and reference material — bundled around a goal. ("Investigate a
  failing CI run." "Generate a PowerPoint from this data.")

A skill *can* expose tools, but a skill is more than a tool: it's an
opinionated workflow plus its supporting material, loaded on demand.

**Where Skills run today:**

- claude.ai (pre-built Office/PDF skills + user-uploaded custom skills)
- Claude API (pre-built + custom via the Skills API endpoints)
- Claude Code (filesystem-based custom skills in `~/.claude/skills/` or
  `.claude/skills/`)
- Other agent platforms via the open `agentskills.io` standard

---

## 7. How the pieces fit together

A useful mental model is concentric layers:

```
           ┌─────────────────────────────────────────────┐
           │   SKILLS (capability packages, on-demand)   │
           │  ┌───────────────────────────────────────┐  │
           │  │      HARNESS  (loop + infra)          │  │
           │  │   ┌─────────────────────────────┐     │  │
           │  │   │  SCAFFOLD  (prompt + tools) │     │  │
           │  │   │     ┌──────────────┐        │     │  │
           │  │   │     │     LLM      │        │     │  │
           │  │   │     └──────────────┘        │     │  │
           │  │   └─────────────────────────────┘     │  │
           │  └───────────────────────────────────────┘  │
           │              =  AGENT                       │
           └─────────────────────────────────────────────┘
```

Read inside-out:

1. The **LLM** generates text.
2. The **scaffold** controls what the LLM sees each turn (prompt, tool
   specs, context).
3. The **harness** runs the loop, calls tools, handles memory, security, and
   observability — turning the scaffolded LLM into an **agent**.
4. **Skills** are pluggable bundles that extend what the agent can do
   without bloating the base scaffold; the harness loads them progressively
   as tasks demand.

---

## 8. Why this matters for *agentic data flows*

Connecting back to [`01_agentic_data_flows.md`](01_agentic_data_flows.md):
each of these terms shows up at a different point in an agentic data flow,
and confusing them blurs the architecture.

- The **LLM** is the reasoning component inside one pipeline step. Choice of
  model affects cost, latency, and reliability of that step — but says
  almost nothing about pipeline architecture.
- The **agent** is the pipeline (or pipeline step) that takes a goal and
  decides how to act. "We added an agent" is an architectural claim; "we
  added an LLM call" is not.
- The **harness** is what gives the agent the properties data engineers
  expect from any production system: state, retries, observability, audit,
  evals. *A data flow without these isn't production-ready, no matter how
  good the model is.*
- The **scaffold** is where domain knowledge enters the pipeline — what the
  agent knows about your data, your schemas, your policies. This is what
  the 2026 data-engineering literature increasingly calls "context
  engineering."
- **Skills** are the natural unit for packaging *organisational* knowledge
  for an agentic data flow: "how we do quarterly close", "how we triage a
  pipeline failure", "how we anonymise a research dataset". They are the
  point where institutional know-how meets the agent.

A clear way to put this for the presentation:

> When we talk about agentic data flows, we are usually not arguing about
> the LLM. We are arguing about the harness (can we operate it?), the
> scaffold (does it understand our domain?), and the skills (have we
> captured how we actually work?).

---

## Sources

- [Building Effective Agents — Anthropic](https://www.anthropic.com/engineering/building-effective-agents)
- [Agent Skills — Claude API Docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [Equipping agents for the real world with Agent Skills — Anthropic Engineering](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)
- [Harness, Scaffold, and the AI Agent Terms Worth Getting Right — Hugging Face](https://huggingface.co/blog/agent-glossary)
- [The Agent Harness: Why the LLM Is the Smallest Part of Your Agent System — MongoDB](https://www.mongodb.com/company/blog/technical/agent-harness-why-llm-is-smallest-part-of-your-agent-system)
- [Your harness, your memory — LangChain](https://www.langchain.com/blog/your-harness-your-memory)
- [Components of a Coding Agent — Sebastian Raschka](https://magazine.sebastianraschka.com/p/components-of-a-coding-agent)
- [Agent Skills open standard — agentskills.io](https://agentskills.io)
