# 03 — Guardrails and Tools for Agents

This document continues from [`02_key_concepts.md`](02_key_concepts.md). There
we defined the LLM, agent, harness, scaffold, and skills. Two more terms
appear constantly in writing about agentic systems and are easy to confuse:

- **Tools** — what the agent *can do*.
- **Guardrails** — what the agent *isn't allowed to do, and how we know*.

They are not opposites; they are complementary. Every agent of any
consequence has both.

---

## 1. The one-line summary

> **Tools expand the agent's action surface. Guardrails constrain it.
> Together they define what the agent can actually do in the world.**

A practical way to hold this in your head:

- Tools answer: *"How does the agent reach outside the model?"*
- Guardrails answer: *"How do we keep the agent inside the lines?"*

---

## 2. Tools — what the agent can do

A **tool** is a discrete capability the agent can invoke — a function with
a name, a description, an input schema, and a return value.

Concretely, the agent loop looks like:

```
   model output:  "I should call search_web with query='Q1 revenue 2026'"
        ▼
   harness:       runs search_web("Q1 revenue 2026") in a sandboxed
                  environment, gets back a JSON result
        ▼
   model input:   the JSON result is appended to the conversation; the
                  model uses it to decide the next step
```

### 2.1 Categories of tools

| Category | Examples |
|---|---|
| **Filesystem / local** | Read a file, write a file, list a directory, run a script |
| **Shell / code execution** | Run `bash`, run Python in a sandbox, execute SQL |
| **Web** | Web search, fetch a URL, scrape a page |
| **Data / database** | Query a warehouse, call an internal REST API, read a Kafka topic |
| **Productivity / SaaS** | Gmail, Calendar, Slack, Drive, Jira, Linear, GitHub |
| **Domain-specific** | Submit a grant form, generate a PowerPoint deck, send a payment |
| **Meta-tools** | Spawn a sub-agent, delegate a task, schedule a job |

### 2.2 How tools are exposed to the model

There are two prevailing patterns in 2026:

- **Native function calling.** The model is trained to emit a structured
  tool call (JSON or special tokens). The harness intercepts the call,
  runs the function, and feeds the result back. Every major model provider
  supports this (Claude, GPT, Gemini, Llama, Qwen, Gemma 4 with dedicated
  function-calling tokens).
- **MCP (Model Context Protocol).** An open standard from Anthropic
  (now widely adopted) where tools live in *MCP servers* — separate
  processes the harness connects to. An MCP server advertises its tools'
  schemas; the harness exposes them to the model as if they were native.
  Think of it as USB-C for agent tools: the same agent can plug into a
  Slack MCP, a Postgres MCP, a Drive MCP without bespoke integration code.

Function calling is the *mechanism* by which a model emits a tool call;
MCP is the *protocol* by which the harness discovers and connects to
external tools. They are complementary, not alternatives.

### 2.3 What makes a tool good (or bad)

The single most under-appreciated fact about tools is that **the model
chooses which tool to call based primarily on the tool's name and
description.** A tool with a vague or misleading description will be
called at the wrong time, or not at all. Recent research literally calls
existing MCP tool descriptions "smelly" — the analogue of code smells for
function descriptions.

Good tools tend to:

- Do one thing, with a clear name.
- Have a short, specific description that says *what it does* and *when to
  use it*.
- Return structured, useful results — not raw blobs the model has to
  re-parse.
- Fail loudly with informative error messages.

---

## 3. Guardrails — what the agent isn't allowed to do

A **guardrail** is anything in the agent system that keeps the agent
inside the lines. The narrowest, most-commonly-used definition is **a
runtime check that sits in front of, around, or behind an agent's actions
and blocks, rewrites, or escalates** behaviour that violates policy.
There is also a broader sense in which any structural property of the
system that makes an unwanted action impossible (a sandbox with no
network, a permission never granted, a tool never registered) acts as a
guardrail. §3.4 unpacks that distinction.

Guardrails are not the same as model alignment (training the model to be
helpful and harmless). Alignment lives in the weights; guardrails live in
the system around the model. You need both, and you cannot substitute one
for the other.

### 3.1 Categories of guardrails

| Category | What it checks | Example |
|---|---|---|
| **Input** | Prompts before they reach the model | Detect a prompt-injection attempt in a retrieved document; strip PII from a customer message before it enters context |
| **Output** | Model responses before they leave | Hallucination detection ("is this number grounded in a cited source?"); brand-voice / profanity filters; refusal if response would leak a secret |
| **Behavioural** | What actions the agent is about to take | Block `rm -rf`; require approval before sending an external email; cap spend on a paid API |
| **Authorization / scope** | Which resources the agent may touch *as which user* | The agent acts under user A's identity; it may not query user B's data; it may not write outside `/tmp` |
| **Rate & cost limits** | How often, how much | Maximum 100 tool calls / run; max $5 in API spend / task; max 30 minutes wall-clock |
| **Human-in-the-loop** | High-stakes actions | "About to wire money / drop a table / publish a tweet — get human approval first" |
| **Kill switch** | The whole agent | Operator can halt all running agents instantly; safe rollback to a known-good state |

A widely cited four-element framework (used in 2026 enterprise governance
writing) summarises this as: **Permission, Approval, Audit Trail, Kill
Switch.**

### 3.2 Concrete examples

- **Financial services.** A retail bank's customer-service agent must never
  quote an interest rate that isn't in the official policy document.
  Output guardrail: every numerical rate the model emits is checked
  against a retrieval over the policy corpus; if no grounding is found,
  the response is blocked and the conversation is escalated.
- **Code-writing agents.** Generated code runs in a network-isolated
  sandbox with no access to credentials. Behavioural guardrail: even if
  the model "decides" to `curl` an exfiltration endpoint, the sandbox
  cannot reach it.
- **Research data agents.** An agent that summarises participant data
  cannot include PII in its output. Input guardrail strips identifiers
  before retrieval; output guardrail re-checks the final summary.
- **Procurement / payments.** Any purchase above $X requires a human
  approval click before the `submit_order` tool actually fires. The
  guardrail is a wrapper around the tool, not a hope that the model will
  comply.
- **Public-facing chat.** Prompt-injection guardrail scans retrieved web
  pages for "ignore previous instructions" patterns and either rewrites or
  refuses to load them into context.

### 3.3 Where guardrails live (deterministic vs model-based)

Guardrails come in two flavours, and serious systems use both:

- **Deterministic guardrails:** regular expressions, allowlists / blocklists,
  schema validation, permission checks, sandbox boundaries. Fast, cheap,
  auditable. Cannot understand nuance.
- **Model-based guardrails:** smaller specialised models that classify
  inputs and outputs (toxicity, PII, prompt injection, factuality). More
  flexible. More expensive. Can themselves be wrong.

A reasonable default is: deterministic guardrails on anything *expressible*
as a rule (permissions, schemas, blocklists, spend caps), and model-based
guardrails on anything that requires semantic judgement (hallucination,
prompt injection, policy violation in free text).

### 3.4 By construction vs by enforcement

The deterministic vs. model-based axis in §3.3 is about *implementation
technology*. There is a second, orthogonal axis worth pulling out: **when
does the guardrail act?**

- **Guardrails by enforcement.** A runtime check observes an action and
  blocks, rewrites, or escalates it. The PII filter, the rate limit, the
  HITL approval gate, the hallucination classifier — these sit *in the
  loop* and watch every relevant input / output / action. This is the
  narrow definition we opened §3 with.
- **Guardrails by construction.** A structural property of the system
  makes the unwanted action *impossible in the first place*. The agent
  doesn't need to be checked because it cannot do the bad thing. The
  sandbox has no network. The OIDC scope grants no write access to that
  bucket. The declarative DAG only schedules nodes that exist. The typed
  schema rejects malformed payloads before they reach a tool. The agent
  was never given a `delete_all` tool to begin with.

Both are guardrails in the sense of "things that keep the agent inside
the lines." But they look very different in code: enforcement guardrails
are explicit checks the harness runs; by-construction guardrails are
properties of how the surrounding system is built. **The cleanest
guardrail is usually not a runtime check but a tool that can't be
misused.**

This matters for two reasons:

1. **You can't get either one from the other.** Enforcement guardrails
   catch what construction misses; construction guardrails handle the
   high-volume baseline cheaply. Production systems need both.
2. **Most of the by-construction layer is *traditional tooling*.**
   Typed schemas, declarative workflows, scoped permissions, sandboxes,
   narrow tool inventories, *and the full stack of reproducibility
   practices* (pinned versions, containers, data versioning, provenance
   logs) — these all act as guardrails *by being what they are*, without
   anyone writing an explicit "block if X" check. This is the through-line
   picked up in [`05_traditional_tools.md`](05_traditional_tools.md), and
   reproducibility specifically in `05` §3.7.

A consequence is that the **tools vs. guardrails** split in §4 below is
softer than the table makes it look. It's a split between *goals*
(capability vs. constraint), not between disjoint *components*. A single
well-designed tool can be both.

---

## 4. Tools vs guardrails — the cleanest distinction

| | Tools | Guardrails |
|---|---|---|
| **Purpose** | Extend what the agent *can* do | Constrain what the agent *may* do |
| **Direction of effect** | Additive (capability) | Subtractive (restriction) |
| **Owner** | Usually the engineer building the feature | Usually security / governance / compliance |
| **When invoked** | When the model decides to call them | On every relevant input / action / output, whether the model asked or not |
| **Failure mode if missing** | Agent can't do useful work | Agent does useful work, then does harmful work |
| **Failure mode if wrong** | Agent uses the wrong tool or none at all | False positives (annoying) or false negatives (incidents) |

A useful sanity check: **a "guardrail" that the agent can disable by
talking its way past it is not actually a guardrail.** A real guardrail
either makes the bad action impossible (by construction) or actively
intercepts it (by enforcement). "Please don't do X" in the system prompt
is a *hint*; a deterministic check in the harness that refuses to execute
X is an *enforcement guardrail*; a sandbox with no network access so the
agent *can't* exfiltrate data is a *by-construction guardrail*.

One important caveat to the table above: it splits **goals** (capability
vs. constraint), not **components**. Through the by-construction lens
from §3.4, a single well-designed tool can be both — its existence adds
capability, and its narrow scope / typed schema / sandbox / permission
boundary constrains what the agent can do with it. Tools and guardrails
are not disjoint stacks; they are two angles on the same system.

---

## 5. How tools and guardrails relate to harness, scaffold, and skills

This is where the picture from [`02_key_concepts.md`](02_key_concepts.md)
becomes useful. Tools and guardrails don't live in any single layer —
they're spread across all three.

### 5.1 Tools across the layers

| Layer | Tool-related concern |
|---|---|
| **Scaffold** | The *description* of each tool that the model sees (name, when to use, parameters). This is what determines whether the model calls the tool at the right moment. |
| **Harness** | The *execution* of the tool — running the function, sandboxing it, returning the result, handling errors, applying rate limits. |
| **Skill** | A skill *bundles* a set of tools (and the workflow for using them) around a goal. "Generate a PowerPoint" is a skill; the underlying `read_template`, `write_slide`, `save_pptx` are tools. |

So: a tool's *appearance* lives in the scaffold; its *implementation* lives
in the harness; its *grouping into reusable workflows* lives in skills.

### 5.2 Guardrails across the layers

| Layer | Guardrail-related concern |
|---|---|
| **Scaffold** | "Soft" guardrails: the system prompt says "never quote rates without citing a policy doc", "always confirm destructive actions". These are *hints*, not enforcement. |
| **Harness** | The real, enforced guardrails: input/output filters, permission checks, sandboxing, rate limits, human-in-the-loop gates, audit logs, kill switches. **This is where production guardrails actually live.** |
| **Skill** | A skill may *require* certain guardrails to be present, or may itself contain validation steps (e.g., "before saving the report, run `validate.py`"). |

The MongoDB harness model from [`02_key_concepts.md`](02_key_concepts.md)
makes this explicit: **security & governance is one of the six required
components of any serious harness.** That component *is* the guardrail
layer.

### 5.3 Putting it together

A simplified picture of a tool call going through a guarded agent:

```
   user goal
      ▼
   ┌─────────────────────────────────────────────┐
   │  Scaffold: system prompt + tool descriptions │   ← (also: soft guardrail hints)
   └─────────────────────────────────────────────┘
      ▼
   ┌─────────────────────────────────────────────┐
   │  LLM emits a tool call                      │
   └─────────────────────────────────────────────┘
      ▼
   ┌─────────────────────────────────────────────┐
   │  Harness:                                   │
   │    1. INPUT GUARDRAIL  (allowed?)           │
   │    2. AUTHZ GUARDRAIL  (this user, this     │
   │                         resource?)          │
   │    3. EXECUTE TOOL     (sandboxed)          │
   │    4. OUTPUT GUARDRAIL (result safe to      │
   │                         return?)            │
   │    5. AUDIT LOG                             │
   └─────────────────────────────────────────────┘
      ▼
   result back to model — loop continues
```

Skills sit on top of all of this: they package particular *combinations* of
tools, prompts, and (sometimes) validation steps that the agent can pull
in on demand.

---

## 6. Why this matters for *agentic data flows*

For a presentation on agentic data flows, the tools/guardrails distinction
is where the *operational reality* of the system lives:

- **Tools determine what the data flow can touch.** If your agent has a
  `query_warehouse` tool but no `write_warehouse` tool, the worst case is
  bounded. Tool inventory is a real architectural decision, not an
  implementation detail.
- **Guardrails determine what your data flow can do when things go wrong.**
  Agents will misroute, hallucinate, and occasionally try to do something
  catastrophic. The question for any agentic data flow is not "will the
  agent misbehave?" but "what happens when it does?". The answer is the
  guardrail layer.
- **Skills are the natural unit for *bundling tools with their
  guardrails*.** "Run the quarterly close" skill ships with both the
  tools it needs *and* the validation / approval steps that must wrap
  them. This is what makes skills a more interesting building block than
  raw tools for institutional workflows.

A useful slide-ready framing:

> An LLM is a brain in a jar. An agent is the brain plus a body. **Tools
> are the hands. Guardrails are the seat belt, the speed limiter, and the
> kill switch.** A presentation on agentic data flows is, in large part,
> a presentation about which hands you give the agent and which limits
> you wire around them.

---

## Sources

- [Tool Calling Explained: The Core of AI Agents — Composio](https://composio.dev/content/ai-agent-tool-calling-guide)
- [MCP vs Function Calling: 7 Key Differences — Obot AI](https://obot.ai/resources/learning-center/mcp-vs-function-calling/)
- [Model Context Protocol (MCP) — OpenAI Agents SDK](https://openai.github.io/openai-agents-python/mcp/)
- [When to use MCP vs API vs Function/Tool call in your AI Agent — JamWithAI](https://jamwithai.substack.com/p/when-to-use-mcp-vs-api-vs-functiontool)
- [MCP Tool Descriptions Are Smelly! (arXiv preprint)](https://arxiv.org/html/2602.14878v1)
- [What Is an AI Guardrail? — FutureAGI](https://futureagi.com/glossary/guardrail/)
- [Guardrail Design in the AI Agent Era — QueryPie (Part 1)](https://www.querypie.com/features/documentation/white-paper/28/ai-agent-guardrails-governance-2026)
- [Guardrail Design in the AI Agent Era — QueryPie (Part 2: Implementation)](https://www.querypie.com/features/documentation/white-paper/29/ai-agent-guardrails-governance-2026-implementation)
- [The Complete AI Guardrails Implementation Guide for 2026 — Maxim AI](https://www.getmaxim.ai/articles/the-complete-ai-guardrails-implementation-guide-for-2026/)
- [AI Agent Risks & Guardrails: 2026 Enterprise Security Guide — Atlan](https://atlan.com/know/ai-agent-risks-guardrails/)
- [8 Best AI Agent Guardrails Solutions in 2026 — Galileo](https://galileo.ai/blog/best-ai-agent-guardrails-solutions)
- [The Agent Harness: Why the LLM Is the Smallest Part of Your Agent System — MongoDB](https://www.mongodb.com/company/blog/technical/agent-harness-why-llm-is-smallest-part-of-your-agent-system)
