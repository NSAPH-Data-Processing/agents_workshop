# 06 — Building Agentic Data Flows from Open Components

This document inventories the **open-source components** available in 2026
for building an agentic data flow, compares them to commercial
equivalents, locates two specific projects the user asked about
(**smolagents** and **Pydantic AI**), and ends with a concrete shopping
list for *"if I wanted to build an open data flow, what would I pipe
together?"*

It continues from [`04_ecosystem.md`](04_ecosystem.md) (who builds at each
layer) and [`05_traditional_tools.md`](05_traditional_tools.md) (which
traditional tools we expect to reuse).

---

## 1. The layered picture, with open vs. commercial side-by-side

| Layer | Open-source options | Commercial / managed counterpart |
|---|---|---|
| **Base model (weights)** | Llama (Meta), Qwen (Alibaba), DeepSeek V3/R1, Mistral, Gemma (Google), OLMo (Allen AI) | Claude (Anthropic), GPT (OpenAI), Gemini (Google), Grok (xAI) |
| **Inference / model serving** | vLLM, Ollama, llama.cpp, Text Generation Inference (TGI), SGLang | Anthropic API, OpenAI API, AWS Bedrock, Vertex AI, Azure AI Foundry, Together, Fireworks, Groq |
| **Agent framework (harness)** | LangGraph, LlamaIndex, **Pydantic AI**, **smolagents**, CrewAI, AutoGen, DSPy, Mastra, Letta, Haystack, Google ADK, OpenAI Agents SDK (open part) | Anthropic Managed Agents, OpenAI Assistants, AWS Bedrock Agents, Vertex AI Agent Builder, Microsoft Copilot Studio |
| **Tool layer (MCP servers)** | The MCP ecosystem (open spec, many open servers: filesystem, GitHub, Postgres, Slack, etc.) | Vendor-managed MCP / tool catalogs from each big platform |
| **Vector store / retrieval** | pgvector, Qdrant, Weaviate, Milvus, Chroma, LanceDB | Pinecone, Vespa Cloud, Anthropic / OpenAI managed retrieval |
| **Workflow orchestration** | Airflow, Dagster, Prefect, Temporal (OSS core) | Astronomer (Airflow), Dagster+, Prefect Cloud, Temporal Cloud |
| **Guardrails** | Guardrails AI (open core), NeMo Guardrails (NVIDIA), Llama Guard | Lakera, Protect AI, Cloud-vendor content safety APIs (Azure AI Content Safety, AWS Bedrock Guardrails) |
| **Observability / tracing** | Langfuse, Phoenix (Arize), OpenLLMetry, Pydantic Logfire (open core) | LangSmith, Helicone, Braintrust, Datadog LLM Observability |
| **Evals** | DeepEval, Promptfoo, Ragas, OpenAI evals (open core) | Braintrust, Galileo, Patronus, Vellum |
| **Skill packaging** | Open `agentskills.io` spec, GitHub-hosted skill repos | Anthropic Skill store, vendor marketplaces (SkillsMP, etc.) |

Two things to notice:

1. **Every layer has competitive open-source options.** A fully open
   agentic data flow is feasible in 2026 in a way it was not even 18
   months ago.
2. **The same vendors often play in both columns.** Anthropic publishes
   the open MCP and Skills specs but also runs a managed Skill store;
   Pydantic ships the open Pydantic AI framework but also runs Pydantic
   Logfire as a hosted product; HuggingFace ships smolagents and the Hub
   simultaneously. *Open core + hosted service* is the dominant business
   model.

---

## 2. Open vs. commercial — what you trade

This is more nuanced than "open is cheaper":

| Concern | Open-source path | Commercial / managed path |
|---|---|---|
| **Up-front cost** | Lower (no licence fee, no per-call markup) | Higher (per-token, per-seat, per-call) |
| **Total cost** | Engineering hours dominate (GPUs, ops, evals, on-call) | Predictable billing, less ops effort |
| **Performance ceiling** | Best open models trail best closed by ~6–12 months on hard benchmarks; near-parity on common tasks | Highest frontier capabilities first |
| **Data residency / sovereignty** | You control where weights and data live | Depends on vendor's region / contract / DPA |
| **Lock-in** | Low (you can move) | Variable: model lock-in (low if you use standard APIs) vs. harness lock-in (high in managed agent platforms) |
| **Speed to ship** | Slower (you assemble the stack) | Faster (more is done for you) |
| **Auditability** | High (you can inspect every layer) | Lower (vendor opacity) |
| **Compliance posture** | Depends on the team's discipline | Often easier (vendor handles SOC 2, HIPAA, FedRAMP) |

For a university / research environment, the *open* path tends to look
attractive because of data residency, IRB / research-data concerns, and
the ability to host on existing HPC infrastructure. For a typical
business unit, the commercial path tends to look attractive because of
speed and lower ops burden. Most real systems are hybrid: open model on
a managed inference platform, open harness with a managed observability
backend, etc.

---

## 3. Locating smolagents and Pydantic AI

The user specifically asked where these two fall. Both are
**agent-framework / harness** components, but they sit in very different
parts of that space.

### 3.1 smolagents (Hugging Face)

- **What it is:** a minimal (~1,000 LOC core) open-source agent framework
  from Hugging Face whose distinctive feature is that the agent emits
  **Python code** as its action, rather than JSON tool calls.
- **Layer:** harness — specifically a *small, opinionated* harness. It
  expects a sandboxed code-execution environment (E2B, Modal, Docker,
  Pyodide+Deno) to run those Python actions safely.
- **Model relationship:** model-agnostic. Works with any model via the
  Hub, transformers, Ollama, LiteLLM (which fronts Anthropic, OpenAI,
  Gemini, Mistral, etc.).
- **Strengths:**
  - Code-as-action gives the agent the full Python ecosystem as its tool
    surface. No need to wrap each function as a JSON tool.
  - Benchmarks (e.g., GAIA) show code agents using ~30% fewer steps than
    JSON-tool agents.
  - The codebase is small enough to read end-to-end. Good for teaching
    and for trusted-base custom builds.
- **Limitations:**
  - Less infrastructure than LangGraph for complex multi-agent state
    machines, durable workflows, or human-in-the-loop checkpoints.
  - Security relies on the sandbox: a sloppy sandbox = a code-executing
    agent in your environment.
- **When to pick it:** small teams, code-heavy data tasks, research /
  prototyping, situations where the data flow benefits from being able
  to call any Python library.

### 3.2 Pydantic AI (Pydantic)

- **What it is:** a type-safe, Python-first open-source agent framework
  from the Pydantic team. Builds on the same Pydantic library used
  pervasively for data validation in modern Python.
- **Layer:** harness — a *production-oriented*, typed, broader-surface
  harness.
- **Model relationship:** model-agnostic. Supports OpenAI, Anthropic,
  Gemini, DeepSeek, Grok, Cohere, Mistral, Perplexity, Bedrock, Vertex,
  Azure, Ollama, LiteLLM, Groq, OpenRouter, Together, Fireworks.
- **Strengths:**
  - Type safety throughout: tool inputs/outputs are Pydantic models,
    surfaced to the IDE and to evals.
  - Native MCP, A2A (agent-to-agent), and UI event-stream support.
  - "Durable agents" feature — agents survive transient failures and
    restarts; designed for long-running, human-in-the-loop workflows.
  - Tight integration with Pydantic Logfire (OpenTelemetry-based
    observability).
  - Composable capabilities that bundle tools, hooks, instructions, and
    model settings (its own version of "skills").
- **Limitations:**
  - More structure than smolagents — you write more Pydantic models,
    more types, more boilerplate.
  - Smaller community than LangChain/LangGraph (though growing fast and
    well-regarded for production use).
- **When to pick it:** production data systems, teams already using
  Pydantic, type-conscious Python shops, situations where reliability
  and observability matter more than minimal code size.

### 3.3 How they compare

| Dimension | smolagents | Pydantic AI |
|---|---|---|
| Philosophy | Minimal, code-as-action | Typed, composable, production-grade |
| Tool model | Run Python in a sandbox | Typed Pydantic tools + MCP |
| Multi-agent | Basic (managed by the developer) | Built-in patterns + A2A |
| Durability / HITL | Limited | First-class |
| Observability | DIY / bring your own | Tight Logfire integration |
| Sweet spot | Research, prototyping, code-heavy tasks | Production data agents, regulated environments |
| Lines of code in core | ~1,000 | Substantially larger; more features |

These two are **complementary, not competitors.** smolagents teaches the
core ideas in a readable codebase; Pydantic AI is the kind of harness
you'd actually deploy a long-running, audited agentic data flow on.

---

## 4. A shopping list: "if I wanted to build an *open* agentic data flow"

A concrete, defensible 2026 stack composed entirely of open-source
components. Each row says *what to pick first*; alternatives are listed.

| Layer | Pick | Alternatives |
|---|---|---|
| **Base model** | Qwen 3 or Llama 4 (Instruct + tool-use variants) | DeepSeek V3 (reasoning), Mistral, Gemma 3, OLMo (fully open) |
| **Inference serving** | vLLM (on your GPUs) or Ollama (for dev / single-node) | TGI, SGLang, llama.cpp |
| **Agent framework (harness)** | **Pydantic AI** (production) or **smolagents** (prototype / code-first) | LangGraph (most ecosystem), LlamaIndex (retrieval-heavy), CrewAI (multi-agent roles), DSPy (optimised prompting) |
| **Tool layer** | MCP servers — filesystem, Postgres, GitHub, Slack, your own | Native function-calling tools in the framework |
| **Orchestration backbone** | Dagster (asset-oriented) or Prefect (flow-oriented) | Airflow (most ubiquitous), Temporal (durable workflows) |
| **Vector / retrieval** | pgvector (if you already run Postgres) or Qdrant | Weaviate, Milvus, Chroma, LanceDB |
| **Semantic / metric layer** | dbt (with model contracts) + Cube or the dbt Semantic Layer | Manual SQL views + documented schemas |
| **Guardrails** | NeMo Guardrails or Guardrails AI; Llama Guard for content classification | Cloud content-safety APIs (if mixing in commercial) |
| **Observability** | Langfuse or Phoenix (Arize) | Pydantic Logfire (open core; managed for the hosted side) |
| **Evals** | Promptfoo (CLI / CI-friendly) and DeepEval (Python) | Ragas (RAG-specific), OpenAI evals |
| **Skills** | Author skills against the `agentskills.io` open standard, store in a git repo | — |
| **Sandbox for code execution** | E2B (open API) or Docker; Pyodide+Deno for browser-level sandboxing | Modal, Blaxel |
| **Identity / authz** | OIDC + your existing IdP, scoped per-agent | — |

### A reference flow

Concretely, here's how those pieces wire together in a research-data
context (the audience the Harvard IT Summit is likely closest to):

```
   ┌──────────────────────────────────────────────────────────────┐
   │  Dagster pipeline (deterministic backbone)                    │
   │                                                               │
   │   ingest ──► clean ──► [ AGENT STEP ] ──► load ──► report     │
   │                              │                                │
   │                              ▼                                │
   │  ┌─────────────────────────────────────────────────────┐      │
   │  │  Pydantic AI agent                                  │      │
   │  │    model:  Qwen 3 served by vLLM (on-prem GPUs)     │      │
   │  │    tools:  MCP (Postgres, filesystem, internal API) │      │
   │  │    skills: agentskills.io packs in a git repo       │      │
   │  │  Guardrails:  NeMo (input/output)  +  RBAC checks   │      │
   │  │  Observability: Langfuse traces every step          │      │
   │  └─────────────────────────────────────────────────────┘      │
   │                                                               │
   └──────────────────────────────────────────────────────────────┘
                                │
                                ▼
                Evals (Promptfoo, DeepEval) gate deploy
```

Every component in this diagram is open source. Every component except
the model has a viable commercial counterpart if you want to outsource a
specific layer.

---

## 5. Implications for *agentic data flows*

A few clean takeaways for the presentation:

1. **You can build a fully open agentic data flow in 2026.** This was not
   really true in 2024 and was only partly true in 2025. The open-source
   stack is now production-viable end-to-end.
2. **The decision is rarely "open vs. closed" — it is "which layer do I
   want to outsource?"** Most real systems mix: open model + managed
   inference; open harness + managed observability; etc.
3. **smolagents and Pydantic AI are both useful — for different things.**
   smolagents is a small, sharp tool for code-heavy agentic tasks and
   for teaching. Pydantic AI is a production framework for typed,
   durable, observable data agents.
4. **The interesting open standards to bet on** are MCP (tools) and
   `agentskills.io` (skills). They reduce lock-in regardless of which
   model / harness / vendor you end up with.
5. **The traditional-tool layer** (`05_traditional_tools.md`) is *more*
   important when you go open, not less. You no longer have a vendor
   abstracting orchestration / schemas / observability away — you own
   them.

A slide-ready framing:

> Building an agentic data flow is, in 2026, mostly *integration*: take
> an open model, a typed harness, your existing data stack, an MCP tool
> layer, a guardrail framework, and an observability backend, and wire
> them together. The pieces all exist. The work is choosing which ones,
> and making them legible to each other.

---

## Sources

- [smolagents — Hugging Face Docs](https://huggingface.co/docs/smolagents/index)
- [Introducing smolagents — Hugging Face Blog](https://huggingface.co/blog/smolagents)
- [smolagents GitHub repo](https://github.com/huggingface/smolagents)
- [Pydantic AI — Pydantic Docs](https://ai.pydantic.dev/)
- [Pydantic AI GitHub repo](https://github.com/pydantic/pydantic-ai)
- [The best open source frameworks for building AI agents in 2026 — Firecrawl](https://www.firecrawl.dev/blog/best-open-source-agent-frameworks)
- [Open-Source AI Agent Frameworks 2026: Complete Developer Comparison Guide — FinClip](https://super-apps.ai/blogs/open-source-ai-agent-frameworks-2026-complete-developer-comparison-guide)
- [Open Source vs. Commercial Agent Platforms — Agentplace](https://agentplace.io/blog/article-98-open-source-commercial-comparison)
- [Open-Source vs Commercial LLMs: The Complete Guide (2026) — SitePoint](https://www.sitepoint.com/opensource-vs-commercial-llms-the-complete-guide-2026/)
- [Agent Skills open standard — agentskills.io](https://agentskills.io)
- [Model Context Protocol — OpenAI Agents SDK docs](https://openai.github.io/openai-agents-python/mcp/)
