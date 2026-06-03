# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with content in this folder.

If there is a need to install software for claude to work, prefer python libraries over other options.

If a python package is required at any point, create an environment specific for this folder and a create a requirements.txt file.

## Project Overview
I need to prepare a presentation on Agentic Data Flows.

We will work on it step by step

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