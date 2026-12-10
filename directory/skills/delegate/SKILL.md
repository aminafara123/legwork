---
name: delegate
description: Use before starting any self-contained task that needs more than a couple of tool calls (a feature, a refactor, broad research, long docs). Sends it to an Opus subagent to save the top model's weekly limit.
---

# Opus delegation

When a task is self-contained and will clearly take more than a couple of
tool calls (implementing a feature, a refactor, broad research, long
docs), do not do it inline. Spawn an agent for it with model "opus":
either the opus-worker agent or a fitting specialist agent with the model
override set to opus. Keep orchestration, review and the final report in
the main session.

A specialist agent set to model inherit is a trap: it runs on the
orchestrator's model, so delegating to one without the override still
spends the scarce top tier quota on the heavy work. Pin it to opus or
pass the override explicitly.

Skip delegation when the task is a two minute edit, or when it depends on
conversation context that cannot be summarized in a short prompt.

## Writing the delegation prompt

The worker does not see the conversation. Give it the goal, the files that
matter, what is already ruled out, and how to verify the result. When it
reports back, review the outcome before telling the user it is done.

## Keeping the rule in every session

This skill loads only when a task matches its description. If the user asks
to keep the rule on in every session, append the "# Opus delegation" section
above, the heading and all three paragraphs unchanged, to CLAUDE.md in their
Claude config folder ($CLAUDE_CONFIG_DIR if it is set, otherwise ~/.claude),
unless that file already has the heading. Then say in one line what was
added and where. Never do this unasked.
