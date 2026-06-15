# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with content in this folder.

If there is a need to install software for claude to work, prefer python libraries over other options.

If a python package is required at any point, create an environment specific for this folder and a create a requirements.txt file.

## Project Overview
I need to prepare a presentation on Agentic Data Flows.

We will work on it step by step. 

### Step 1: High level understanding of the term agentic data flows
I want to make sure I am using the right terms first. Please write in an md how are the terms data flow and agentic workflows utilized. You can name the md 01_agentic_data_flows.md.

### Step 2: High level understanding of LLM, agent, harnesses, scaffolding, skills
Please make sense of the differences between LLM, agent, harnesses, scaffolding, skills. Add it to 02_key_concepts.md.

### Step 3: High level understanding of guardrails and tools for agents
Please make sense of the differences between guardrails and tools for agents, add examples. Try answering how they relate to harnesses, scaffolding and skills. Add it to 03_guardrails_tools.md.

### Step 4: Pretraining, posttrainig vs harnesses, scaffolding 
Where is the line between pretraining, post-training, harnesses and scaffolding? Which players in the AI ecosystem are involved in each. Add to 04_ecosystem.md

### Step 5: traditional tools vs tools for agents
Agents can use traditional tools, like existing workflow languages, existing python packages, existing cli commands. How does traditional config, naming conventions, schemas, folder structure, workflow languages, packages, etc come into play in Agentic Workflows? Add into 05_traditional_tools.md

### Step 5.1: Zero-shot and prompt engineering
Create a 05.1_zero-shot_prompts.md file explaining data science tasks that perform LLM API calls but are not agents.

### Step 6: Building by reusing open components
Describe open components for agents and compare with commercial ones. Answer where does smolagents fall? where does Pydantic AI fall? Say I wanted to build an open data flow, which open source components do I need to pipe? Add to 06_open_data_flows.md

### Step 7: Inference
I do not understand the inference part. What does it entail. write it down in 07_inference.md

### Step 8: MVP
Let's create and mvp for the agentic data flow that I have in mind. Let's do this by resolving the homework in ref/agents_homework.pdf. In this case the agent is in charge of generating data pipelines. The agent we build should reside in an mvp/folder. An mvp.md file will describe each component, as in "open LLM x", "inference from x", "harness with smolagents", "scaffolding based on data pipeline and reproducibility good practices "config, naming convention, data standards, etc". 

### Step 9: Build the storyline
Look at slides 3-12 in slides/agentic_data_flows - Google Slides.pdf
To do so use python to rasterize the pdf slides first:

```
from pdf2image import convert_from_path
pages = convert_from_path("input.pdf", dpi=150)
for i, page in enumerate(pages):
    page.save(f"slide-{i+1}.png", "PNG")
```

Then use the knowledge that we put together in the previous steps (which is written in the md's) to write the script for the presentation. Feel free to update story_line.md. I have 10 minutes to present.

### Step 10: improve the storyline
I got feedback from my teammates and they believe that it is not clear how we are rpoviding a recipe of which decisions need to be made for implementation. We agreed that an improved version, would include some transition slides that contain an implemetnation decision question, which is followed by concepts that are presented. Can you suggest, where to incorporate those transition slides and which questions guide the script?

### Step 11: MVP2 — loosen the guardrail (let the LLM derive the DAG)
Build an `mvp2/` variant of the agent that removes the *by-construction* guardrail. Instead of `dag.py` computing the exact expected outputs and showing them to the model, the prompt only describes the *pattern* the DAG must follow (the county/state × daily/monthly/yearly lattice plus the monotonic and temporal-before-spatial constraints), and the LLM must derive the product set and the edges itself. `dag.py` stays but is now a *hidden validation oracle* — the model never reads it — so the same file that was scaffold in the MVP becomes pure by-enforcement harness (the consumer changed, so the role flips). Keep `validate()` checking against the true DAG (this is "Option A"). Add a `--no-oracle` flag that drops even that ground truth so `validate()` can only confirm the Snakefile *resolves*, not that it is *correct* — illustrating what happens when leeway is dialed all the way up. This is the D4 ("how much leeway do I give the agent?") contrast for the talk: same task, two points on the agentic spectrum.