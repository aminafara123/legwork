# legwork

Save your Claude Code weekly limit. Your top model makes the calls, Opus does the legwork. This plugin makes your top tier model delegate the heavy work to Opus subagents automatically. One agent, one rule, one hook. No server, nothing running in the background, and the part that changes how Claude works is two short files you can read in a minute.

In my four best sessions the top model wrote 15% of the output tokens and Opus workers wrote 85%. See [Real numbers](#real-numbers).

## The problem

Claude Code meters its top tier models with tight weekly usage limits. If your best model types every line of code itself, the cap goes fast. Claude Code can already spawn subagents on any model, and Opus handles implementation work very well. The capability sits there unused because nothing makes it the default. Thats the whole gap this kit closes.

## What it does

- Your orchestrating model keeps the thinking: planning, review, the final answer
- Heavy self-contained work like features, refactors, broad research and long docs gets spawned as an Opus subagent instead of running inline
- `/legwork:stats` measures your own split between the top model and Opus workers, from the session transcripts on your machine

## Real numbers

Measured on 2026-12-07 from my own Claude Code transcripts, August 9 to December 7, 2026. Counts are output tokens, each API response counted once. The top model is the top tier model running the session.

### My four best sessions

| Session | Days | Output tokens | Top model | Opus workers | Tasks sent to Opus | Lines added |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 1.12M | 11% | 88% | 12 | 4,559 |
| 2 | 1 | 0.74M | 14% | 86% | 10 | 3,156 |
| 3 | 6 | 4.06M | 16% | 84% | 66 | 31,122 |
| 4 | 3 | 3.73M | 16% | 84% | 30 | 9,898 |
| **All four** | **12** | **9.65M** | **15%** | **85%** | **118** | **48,735** |

The median task in these sessions ran 56 tool calls and 23 minutes inside its Opus worker.

### Wider numbers

- Every session where no worker ran on the top model: 19 sessions, 52.4M output tokens, 76% written by Opus workers.
- Everything over four months: 136 sessions, 130.4M output tokens, 959 tasks sent to Opus. Opus workers wrote 66% of the output and added 377,926 of the 470,487 lines. This includes the weeks before the kit and sessions where I ran workers on the top model on purpose.
- Before the kit, in August and September, the top model wrote all 3.05M output tokens, about half directly and half through subagents on the same model. From October on, Opus workers wrote 63% to 75% each month.

### What these numbers do not show

1) Output token share is not weekly limit saved. That depends on how your plan weighs each model. Watch /usage for a week.
2) Input tokens are not counted. The orchestrator still reads every worker report.
3) Background Haiku calls do not appear in the transcripts, so they are missing here.
4) Lines added come from Edit and Write calls and include docs.
5) One person, my own projects. Your share depends on how much of your work is heavy enough to hand off.

To measure your own, type `/legwork:stats`. It runs `skills/stats/scripts/usage_stats.py`, which reads the transcripts on your machine and prints counts only, no chat text. The token and task numbers above follow the same counting rules.

## Whats inside

| Piece | What it does |
|---|---|
| `rules/delegation.md` | The delegation rule, sixteen lines. It tells the orchestrator to route heavy work to Opus subagents |
| `hooks/hooks.json` | One hook: a plain `cat` of the rule when a session starts, so the rule is in every session. No script behind it |
| `agents/opus-worker.md` | A generic worker agent pinned to `model: opus`. Any session can hand it a self-contained task |
| `skills/stats/` | The `/legwork:stats` skill. A Python script that reads your local transcripts and prints counts, nothing else. Needs Python 3 |
| `opus.js` | Optional `opus` terminal command. No args opens an interactive Opus session, args become a one shot prompt |
| `directory/` | The copy submitted to Anthropic's plugin directory: the worker and the rule as a skill. The directory takes no hooks or scripts from individual developers, so this copy has neither |

## Quick start

Inside Claude Code, type:

```
/plugin marketplace add aminafara123/legwork
/plugin install legwork@legwork
```

Pick "Install for you". Thats the whole install: the rule and the worker are active in every new session. In the Claude desktop app, open the Code tab, press + and choose Add plugins.

Then see your own numbers at any time:

```
/legwork:stats
```

Prefer no plugin? From a copy of this repo, `node install.js` copies the agent and appends the rule to your `CLAUDE.md` instead, in `~/.claude` or in `$CLAUDE_CONFIG_DIR` if you have one set. `npm i -g .` adds the optional `opus` terminal command, and `./test.sh` checks the pieces.

With the `opus` command, from the terminal:

```bash
opus                                          # interactive Opus session
opus "write a regex that matches ISO dates"   # one shot, prints the answer and exits
```

Inside a Claude Code session running a top tier model:

```
> refactor the report parser and add tests

⏺ Agent(opus-worker) · implementing parser refactor with tests

⏺ The worker refactored parse_report into three small functions and
  added test_parser.py, 6 asserts, all passing. The orchestrator
  session spent its own tokens only on this summary.
```

The session above is demo data. The mechanism is exactly what the kit installs. Measured numbers are in [Real numbers](#real-numbers).

## Why youd want it

- **The scarce quota goes further.** Top tier tokens get spent on steering and judgement, Opus tokens get spent on typing.
- **It routes the agents you already have.** If you run a pack of specialist agents, the rule tells the orchestrator to spawn them with the Opus override, so they all become Opus workers without editing a single file of theirs.
- **Nothing to trust blindly.** No binaries, no API keys, no wrapper sitting between you and Claude. Standard documented Claude Code features underneath, and every line of the kit is readable in one sitting.
- **Reversible in a minute.** Uninstall the plugin and it is gone. None of your own files were touched.

## FAQ

**Does this reduce my token usage?**
It shifts it, which is the point. The heavy spend moves to Opus and the orchestrator only reads worker reports, so its usage drops rather than disappears. What that saves in practice depends on how your plan meters each model. Watch /usage for a week before trusting any number.

**I already have specialist agents installed. Do I need the opus-worker?**
The rule routes your specialists too. The worker is just the generic target for tasks that dont fit any of them.

**Is this a hack or against the terms?**
No. Pinning a model in an agent definition and overriding the model per spawned agent are normal Claude Code features. This kit is configuration for them, nothing more.

**What happens when Anthropic updates Opus?**
The `opus` alias resolves to the latest Opus model, so the kit follows along with no changes.

**Does it work in the regular Claude chat app?**
No. It works where Claude Code runs: the terminal, the Code tab of the Claude desktop app and VS Code. Regular chat on the web, desktop and phone loads a plugin's skills but skips its agents and hooks, so there is no Opus worker to hand anything to. Cowork does load agents and hooks, but I have not tested legwork there yet.

**Does the rule always fire?**
Its an instruction the model follows, not a hard router. In practice models follow it well, but nothing enforces it, and quick two minute edits stay inline on purpose.

## About

Al Amin Bashir Afara, Dubai · [github.com/aminafara123](https://github.com/aminafara123) · [linkedin.com/in/aminafara](https://www.linkedin.com/in/aminafara)
