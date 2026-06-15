# Configuring AI Agents for Data Workflows — Speaker Script

**Format:** Harvard IT Summit · 12-minute talk · slides 3–12 of
`slides/agentic_data_flows - Google Slides.pdf`, then live demo.

**One-sentence thesis:** *An agent is just `LLM + harness`; building a data flow
is a short recipe of decisions about that equation — and the decisions, not the
model, are where your data sovereignty lives.*

**What changed in this version (Step 10).** Teammate feedback: the talk didn't
read as a *recipe of implementation decisions* — the decisions all piled up at
the end. Fix: four **decision transition slides** (`D1`–`D4`), each a single
question, inserted right before the concept block that answers it. Every concept
block now opens with the decision it serves; slide 12 becomes the recap. Exact
text for the four new slides is at the bottom of this file.

**The recipe — the four decisions, in the order a builder actually makes them:**

1. **D1 — Do I need an agent at all, or is one LLM call enough?**
2. **D2 — Which model do I build on, and must it run on my hardware?**
3. **D3 — Do I host the model, the harness, or both — how much of the stack stays in my environment?**
4. **D4 — Which tools do I expose, and how much leeway do I give the agent?**

**Pacing (≈12:00 total).** Times are targets, not scripts to read word-for-word.
Transition slides are fast — pose the question, click. If you fall behind,
compress slides 6–7 (open/closed, storage) and 9 (hosting table) — reference,
not argument.

| slide | topic | budget | running |
|---|---|---|---|
| 2 | Who we are | 0:40 | 0:40 |
| 3 | Takeaways + outline | 0:30 | 1:10 |
| **D1** | **Decision: agent or one call?** | 0:15 | 1:25 |
| 4 | Agent's anatomy | 1:25 | 2:50 |
| **D2** | **Decision: which model?** | 0:15 | 3:05 |
| 5 | Pre / post-training | 0:45 | 3:50 |
| 6 | Open vs closed weights | 0:25 | 4:15 |
| 7 | How an LLM is stored | 0:25 | 4:40 |
| **D3** | **Decision: host the model, harness, or both?** | 0:15 | 4:55 |
| 8 | Inference & serving | 1:20 | 6:15 |
| 9 | Who hosts what | 0:50 | 7:05 |
| **D4** | **Decision: which tools, how much leeway?** | 0:15 | 7:20 |
| 10 | Harness / scaffolding / skills | 1:05 | 8:25 |
| 11 | Tools & guardrails | 0:55 | 9:20 |
| 12 | The recipe, recapped | 1:05 | 10:25 |
| 13+ | Demo handoff | 1:10 | 11:35 |

---

## Slide 2 — The NSAPH Data Team  *(0:40)*

> Who we are. What we do.

- We're the data team at NSAPH — we build research data pipelines: environmental
  and health data, moved from messy sources into clean, reproducible,
  analysis-ready datasets.
- That's the lens for this whole talk. When I say "agentic data flow," I don't
  mean a chatbot — I mean **the work my team does every day, but with an agent
  driving the pipeline.**
- Goal for the next twelve minutes: take the anatomy of an agent apart **as a
  set of decisions you have to make**, then show you one we built.

---

## Slide 3 — Key Takeaways + Outline  *(0:30)*

> Takeaways: (1) understand the anatomy of an AI agent; (2) make implementation
> decisions when building an agentic workflow.

- Two things to leave with: **the anatomy of an agent**, and **the decisions you
  have to make** to build one for a data flow.
- I'm going to give you those decisions as a **recipe — four questions.** Each
  time I put a question on the screen, the next few slides are the knowledge you
  need to answer it.
- Keep one equation in your head the whole time: **Agent = LLM + harness.**

---

## D1 (transition) — "Do I need an agent at all — or is one LLM call enough?"  *(0:15)*

> Single question slide. Insert before slide 4.

- First decision, and the cheapest one to get right: **does this job even need an
  agent?** Most "AI in data science" is *not* an agent — it's one prompt, one
  answer. You only reach for an agent when the work needs **decisions made at
  runtime.** Let's see what that machinery actually is.

---

## Slide 4 — An Agent's Anatomy  *(1:25)*  ⭐ core — *answers D1*

> Nested circles: LLM base model → harness (execution layer) → scaffolding
> (domain layer). Outer ring: plan → act → observe → revise. Right:
> **Agent = LLM + harness**.

- An agent isn't one thing — it's **layers nested around a model**. Read it
  inside-out.
- **Centre — the LLM.** By itself it's just a text-completion function:
  stateless, no loop, no memory, can't read a file or call an API. Powerful, but
  inert. *(That inert version is the "one LLM call" from D1.)*
- **Wrap it in a harness** — the execution layer, the red boundary — and it comes
  alive. The harness is *everything that isn't the model*: the loop that drives
  **plan → act → observe → revise** until the goal is met, plus state, memory,
  security, observability. **That loop is the agent; the model alone is not.**
- **Around that, scaffolding** — the domain layer, the prompt-side stack: what
  the model *sees* each turn — system prompt, tool descriptions, context,
  examples. *The plan is informed by the scaffolding.*
- Reaching across the layers: **tools** (the agent's hands) and **skills**
  (pluggable capabilities).
- **A quick way to hold all four in your head:** the **LLM is the brain** (it
  reasons — but remembers nothing on its own), the **scaffolding is the eyes**
  (what it sees each turn), the **harness is the body, nervous system, and
  memory** (drives the loop, holds state, carries out actions), and the **tools
  are the hands** (act on the world). Note where memory lives — in the body, not
  the brain. *(Tempting shortcut to resist: "harness = hands." The hands are the
  tools; the harness is everything that moves them.)*
- **So the answer to D1:** need a runtime loop of decisions? Build the harness —
  that's an agent. Don't? You want a single call, and you can skip most of this
  talk. The model is the *smallest* part either way: **Agent = LLM + harness.**

---

## D2 (transition) — "Which model do I build on — and must it run on my hardware?"  *(0:15)*

> Single question slide. Insert before slide 5.

- You've decided you need an agent. Decision two: **which model goes in the
  centre — and does it have to run on hardware you control?** To answer that you
  need to know where models come from, and what you're actually choosing between.

---

## Slide 5 — LLMs: Pre-training and Post-training  *(0:45)*  *— answers D2*

> Two arrows: Pre-training → Post-training.

- Where does the model come from? Two stages, both write to the weights, and
  **you do neither** — you *pick* a model someone else trained.
- **Pre-training** builds the *base model*: a massive transformer trained on
  trillions of tokens. It learns exactly one skill — **predict the next token.**
  Sets the ceiling; most expensive step in the stack.
- **Post-training** fine-tunes that base into something useful: instruction
  following (SFT), alignment (what it refuses), reasoning — the model's **default
  behaviour, baked into the weights.**
- Hold this contrast: post-training shapes behaviour **in the weights**; the
  harness and scaffold shape behaviour **at runtime, from outside.** Picking a
  model is picking its defaults.

---

## Slide 6 — Open vs Closed Weights  *(0:25)*  *— answers D2*

> Table: Open (Meta–LLaMA, Mistral, Alibaba–Qwen, Databricks–DBRX) vs Closed
> (OpenAI GPT-5, Anthropic Claude, Google Gemini).

- This is the heart of D2. Two families:
- **Closed weights** — GPT, Claude, Gemini — live behind an API. Highest
  capability, zero ops, but the weights never leave the vendor.
- **Open weights** — LLaMA, Mistral, Qwen, DBRX — you can download and run them
  **on your own hardware.**
- That's the hinge: **open weights are what let the model run inside your
  environment instead of someone else's.** Hold that thought — D3 cashes it in.

---

## Slide 7 — How is an LLM stored?  *(0:25)*  *— answers D2*

> Table: model.safetensors / config.json / tokenizer.json + real safetensors
> metadata snippet (EleutherAI pythia-70m).

- Quick demystifier so "run it yourself" isn't scary: a trained model is **just a
  folder of files.** `model.safetensors` = weights; `config.json` =
  architecture; `tokenizer.json` = how text becomes tokens.
- Two notes: the format **doesn't tell you** if a model is pre- or post-trained —
  only the weight *values* differ. And this folder is exactly what the next layer,
  **serving**, loads onto a GPU.

---

## D3 (transition) — "Do I host the model, the harness, or both?"  *(0:15)*

> Single question slide. Insert before slide 8.

- This is the decision the whole talk is built around, and it's a real lever
  *you* pull: an agent has two halves — model serving and harness — and you
  choose **how much of that stack stays in your environment.** Three answers on
  the menu: host neither, host the harness, or host both. To make the call you
  need to see how the two halves connect — so let me show you the mechanism, then
  the menu.

---

## Slide 8 — LLM Inference and serving  *(1:20)*  ⭐ core — *the mechanism behind D3 (concept tour)*

> Heart: GPU + model, tokens in → tokens out. Left: three serving locations.
> Right: harness vs single-turn calls, both on-prem/on-device.

- Two words people blur; they name different things.
- **Inference** is the *act* — the heart of the diagram: **GPU + model, tokens in
  → tokens out.** One forward pass. That's all the model ever does.
- **Serving** is the *infrastructure* around it: loads the weights, keeps them
  resident, batches requests, exposes **one API endpoint.** Same engine, three
  places to serve it — **managed cloud API** (Anthropic, OpenAI), **self-hosted**
  on your GPUs or a laptop (vLLM, Ollama), or an **integrated platform** that
  hands you a whole agent.
- **Right side — who calls that endpoint?** Two consumers, and this is the spine:
  - **Single-turn calls** — the LLM-as-a-function baseline (this was D1's "no").
    Text classification, summarization, entity resolution, labeling, embeddings,
    basic RAG. No harness, not an agent.
  - **A harness** — code that calls the endpoint *in a loop*, with tools and
    memory. *That's* the agent.
- The answer to D3 starts here: both callers run **on your side of the API.** The
  harness and the serving are **decoupled** — so the model can be remote while the
  harness stays home. Next slide makes that a menu.

---

## Slide 9 — Who hosts the LLM vs the harness?  *(0:50)*  *— answers D3 (the menu)*

> Table: Tool | LLM | Harness — Claude (ChatGPT), Claude Code, AWS Bedrock,
> Bedrock Agents, Ollama + smolagents.

- Because the halves decouple, **D3 becomes a menu.** Read the table top to
  bottom — more of the stack moves into *your* environment at each row:
- **Claude / ChatGPT** — model *and* harness vendor-hosted. You bring the prompt.
- **Claude Code** — vendor model, but the **harness runs on your machine** —
  reads *your* files, runs *your* commands.
- **Bedrock** — model on AWS, harness yours. **Bedrock Agents** — both AWS-managed.
- **Ollama + smolagents** — **both on your machine.** Nothing leaves.
- **The answer to D3:** as you go down, the data and credentials follow the
  harness into your environment. A data flow with sensitive data lives in the
  lower rows — *that's the lever you pull.*

---

## D4 (transition) — "Which tools do I expose, and how much leeway do I give the agent?"  *(0:15)*

> Single question slide. Insert before slide 10.

- Last decision, and it's where most of your engineering goes: you've got a model
  and you know where it runs — now **what can the agent actually do, and how
  tightly do you box it in?** That means looking inside the harness.

---

## Slide 10 — Harness, Scaffolding and Skills  *(1:05)*  *— answers D4*

> Cube (act/plan/revise/observe). Tables: Harness = execution layer;
> Scaffolding = domain layer. Plus Skills.

- Zoom into the harness — the part you actually build.
- **Harness = execution layer = runtime stack.** Its jobs: **tool orchestration**
  (the plumbing of tool calls), **state** (one run) and **memory** (across runs),
  **observability** (traces of what it did), **evaluation** (scores against
  success criteria), **governance** (security constraints).
- **Scaffolding = domain layer = prompt stack** — what the model sees: **tool
  descriptions** (argument/parameter/workflow specs), **context** (what's
  included or dropped), **examples** (few-shot).
- **Skills** — modular, reusable capabilities the agent pulls in at runtime.
- The half of D4 this answers: **harness = the machinery that runs; scaffolding =
  the words the model reads.** Next slide is the other half — the tools and the
  leeway.

---

## Slide 11 — Tools and Guardrails  *(0:55)*  *— answers D4*

> Left: tool types (filesystem, shell/code, web, data/DB, productivity) + "MCP is
> the protocol." Right: guardrails by enforcement vs by construction.

- **Tools** = how the agent acts: read/write files, run a script or SQL in a
  sandbox, search the web, query a warehouse, hit Slack or GitHub. **MCP is the
  *protocol*** — the standard way a harness discovers and connects to them. Speak
  MCP once, reach a whole ecosystem.
- **Guardrails** = the "how much leeway" half of D4, two flavours:
  - **By enforcement** — a runtime check observes an action and **blocks,
    rewrites, or escalates** it.
  - **By construction** — you make bad moves *impossible*: schemas, workflow
    languages, naming conventions. **This is where traditional data tooling does
    the heavy lifting** — a strict schema is a guardrail you got for free.
- **The answer to D4:** expose the fewest tools that do the job, and prefer
  construction over enforcement — the more legible and constrained the
  environment, the less the agent can go wrong.

---

## Slide 12 — The Recipe, recapped  *(1:05)*  ⭐ bridge to demo

> Re-label this slide from "Implementation Decisions" to **"The Recipe."** Keep
> the open-source-options table and the two quotes. Re-cast the three original
> bullet-questions as the four decisions D1–D4, each with the open-source answer.

- That's the whole recipe — the four decisions, and for an *open* build, what you
  pipe to answer each:
  - **D1 — agent or one call?** → if agent, an **agent framework (harness)**:
    LangGraph, LlamaIndex, **Pydantic AI**, **smolagents**, CrewAI, AutoGen.
  - **D2 — which model?** → open weights you can host (LLaMA, Mistral, Qwen).
  - **D3 — host the model, harness, or both?** → **serving** you can self-host:
    vLLM, Ollama, llama.cpp, TGI, SGLang — your GPUs or your laptop.
  - **D4 — which tools, how much leeway?** → the **MCP** tool ecosystem +
    guardrails by construction (schemas, workflow languages).
- Two lines to land before the demo:
  - *"Agents become useful in proportion to how legible their environment is."*
  - *"Most of the value in an agentic data flow comes from existing tools used
    well, not from new agent-specific tooling."*
- So the job isn't exotic — it's **good data engineering, made legible to an
  agent.** Here's one where we made all four choices.

---

## Slide 13+ — Demo handoff: Research Data Processing Pipeline  *(1:10)*

> Title: "Practical Mini Example: Research Data Processing Pipeline." Live MVP in
> `mvp/`. This is the recipe with its four answers chosen.

- The agent's job: given one dataset product as an entry point, **author the
  `Snakefile`** that aggregates it into the rest of the products — and keep
  rewriting it until `snakemake --dry-run` says the DAG is correct.
- Walk it back through the four decisions:
  - **D1 — agent, yes.** It can't be one call: the agent has to read validator
    errors and revise — a runtime loop.
  - **D2 — which model.** Interchangeable behind a LiteLLM call. Default
    `claude-haiku-4-5`; **swap `--model ollama/...` and the same harness runs on
    open weights on my laptop.**
  - **D3 — host which halves.** I host the **harness** — smolagents `CodeAgent`
    on my machine (slide 9's lower rows) — and let the model be remote. The
    harness and the data stay home; only the inference call leaves.
  - **D4 — tools and leeway.** Two tools only — `write_snakefile`, `validate`.
    The leeway is boxed on both sides of the loop: the **precomputed DAG**
    (`dag.py`) is predetermined **scaffold** (computed once — no planning loop —
    so the agent never decides *what* to build, only *how*; a guardrail *by
    construction*), and **`snakemake --dry-run`** is the **validation loop** the
    agent must pass each turn (a guardrail *by enforcement*). The agent's only
    *plan* is the action plan — read the DAG, write the Snakefile, validate.
    Construction = predetermined; enforcement = in the loop.
- Watch the loop: write Snakefile → validator rejects → read diagnostic →
  rewrite. **plan → act → observe → revise**, live. The model never sees the
  data. Let's run it.

### Optional A/B beat — turning the D4 dial (`mvp2/`)  *(+0:45, if time / for Q&A)*

- Same task, guardrail loosened. In `mvp2/` I delete the precomputed DAG from
  the prompt and instead describe only the **pattern** (the lattice + the two
  rules) — the LLM has to **derive the product set itself**. The *what* decision
  moves from code into the agent.
- The elegant part: **`dag.py` doesn't change, but its role flips.** In the MVP
  the model read its output (scaffold); here it's used *only* by the validator
  (harness). Same file, different consumer — the role follows the consumer.
- Then one more notch: `--no-oracle` drops the validator's ground truth too. Now
  `validate()` can only say "the Snakefile *resolves*," not "it's *correct*" —
  the agent can stop on a valid-but-wrong pipeline and the system won't know.
- That's the whole D4 dial in three settings: **construction + enforcement
  (MVP)** → **enforcement only (`mvp2`)** → **neither (`mvp2 --no-oracle`)**.
  The lesson lands: *leeway you can't verify is leeway you probably don't want.*

---

## NEW SLIDES — exact text to drop into Google Slides

> Four near-empty transition slides. Big centered question = title line; small
> grey subtitle underneath. Keep them sparse on purpose — they're a beat, not a
> content slide. Footer to match the deck: `Harvard IT Summit - Agentic Data Flows`.

**D1 — insert before slide 4 (Agent's Anatomy)**
- Title: **Decision 1 — Do I need an agent at all?**
- Subtitle: *…or is one LLM call enough? (runtime decisions vs. a single prompt)*

**D2 — insert before slide 5 (Pre/Post-training)**
- Title: **Decision 2 — Which model do I build on?**
- Subtitle: *…and must it run on my hardware? (capability vs. control)*

**D3 — insert before slide 8 (Inference and serving)**
- Title: **Decision 3 — Do I host the model, the harness, or both?**
- Subtitle: *…how much of the stack stays in my environment?*

**D4 — insert before slide 10 (Harness, Scaffolding and Skills)**
- Title: **Decision 4 — Which tools, and how much leeway?**
- Subtitle: *…what can the agent do, and how tightly do I box it in?*

> Optional polish: on slide 12, show all four questions again as a checklist with
> the demo's answer beside each — it visually closes the loop the four transition
> slides opened.

---

## Appendix — if asked / if time

- **Why not just use ChatGPT?** In ChatGPT the harness is the vendor's, so your
  data goes to the vendor (D3, top row). Owning the harness means **sensitive
  data, credentials, and audit logs stay in your environment; only the inference
  call leaves** — and with open weights, not even that.
- **Is single-turn "not real AI"?** It's the right tool for fixed tasks
  (classification, extraction). Add a harness only when the task needs *runtime
  decisions* — that's D1, the line between a function call and an agent.
- **Background reading** lives in `01`–`08` md files; the MVP is in `mvp/`
  (`README.md`, `agent.py`, `dag.py`, `tools.py`, `validate.py`).
