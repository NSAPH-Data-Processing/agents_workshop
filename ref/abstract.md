Configuring AI Agents for Data Workflows: A Live Demo From Spec → Validated Pipeline


1) Goal / purpose of the session


Demonstrate how to configure an AI agent as a reliable “workflow builder” tool for data processing work: providing it a task spec, wiring in the right tools (file generation + command execution), and setting up a tight validation loop.


The concrete task that is used for the demo example consists of creating an Agent that writes a script, specifically a Snakemake script or Snakefile  and confirms correctness running a dry-run before anyone runs real jobs; the transferable value is the agent configuration pattern.


2) Topics / themes that will be addressed (tool/agent-focused)

Agent setup for data engineering tasks: defining the agent’s job, data management boundaries, and success criteria (what “done” means).

Tooling configuration:

script writing or code templating (e.g., generating a Snakefile)

running CLI commands as validation steps (e.g., snakemake --dry-run)

Prompting patterns that make agents dependable (clear output contracts, explicit constraints, and guardrails against “creative” behavior).

Iterative repair loop design: generate → validate → interpret errors → fix → re-validate until stable.

How to generalize the approach to your own domain specs (swapping the example spec for your team’s real workflow requirements).

3) Learning objectives / takeaways


Participants will be able to:

Implement an AI agent to produce structured, testable outputs (not just narrative advice) for data processing tasks.

Leave with a reusable template for applying the same agent configuration pattern to other internal data workflow problems.

4) Audience skills / prerequisites (intermediate)


To get the most out of the demo, attendees should have:

Comfort with basic coding and command line.

Familiarity with the concept of data pipelines.

Curiosity and interest in learning more about agents!