# legwork

Save your Claude Code weekly limit. Your top model makes the calls, Opus does the legwork. One worker agent and one skill hand the heavy work to Opus subagents. Its all plain text you can read in a minute. No hooks, no scripts, nothing running in the background.

## What it does

- Your main model keeps the thinking: planning, review, the final answer
- Heavy self-contained work like features, refactors, broad research and long docs goes to an Opus subagent instead of running inline

## Whats inside

| Piece | What it does |
|---|---|
| `opus-worker` agent | A generic worker pinned to Opus. Any session can hand it a self-contained task |
| `delegate` skill | The delegation rule: when to hand work to Opus and how to brief the worker |

## How to use it

Install the plugin and work as usual. Claude sees the worker and the skill in every session, and both tell it to hand heavy tasks to Opus.

That is a nudge, not a guarantee. The skill only loads when Claude decides a task matches it. To have the rule on in every session, which is how I run it, ask Claude once: "add the legwork rule to my CLAUDE.md".

## Real numbers

In my four best sessions the top model wrote 15% of the output tokens and Opus workers wrote 85%. Across four months of my own use, 136 sessions, Opus workers wrote 66% of the output. These were measured with the rule kept in my CLAUDE.md, so it was on in every session.

Output token share is not weekly limit saved. That depends on how your plan weighs each model.

The full tables, the method and a script to measure your own split are in the GitHub repo: [github.com/aminafara123/legwork](https://github.com/aminafara123/legwork).

## Where it works

Claude Code: the terminal, the Code tab of the Claude desktop app and VS Code. Regular Claude chat loads the skill but skips agents, so there is no Opus worker to hand anything to there. Cowork loads agents, but I have not tested legwork there yet.

## FAQ

**Does the rule always fire?**
Its an instruction the model follows, not a hard router. Nothing enforces it, and quick two minute edits stay inline on purpose.

**Does this reduce my token usage?**
It shifts it, which is the point. The heavy spend moves to Opus and the main model only reads worker reports, so its usage drops rather than disappears. What that saves depends on how your plan meters each model. Watch /usage for a week before trusting any number.

## About

Al Amin Bashir Afara, Dubai · [github.com/aminafara123](https://github.com/aminafara123) · [linkedin.com/in/aminafara](https://www.linkedin.com/in/aminafara)
