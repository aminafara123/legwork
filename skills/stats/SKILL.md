---
name: stats
description: Shows how your Claude Code output tokens split between the main model and Opus workers, measured from the session transcripts on this computer.
---

# Usage stats

1) Run the bundled script:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/usage_stats.py"
   ```

   If `python3` is not found, run the same command with `python`. If neither exists, tell the user this needs Python 3 and stop.
   If the user names a start date, add `--since YYYY-MM-DD`. If they name another transcript folder, add its path.
2) Show the report exactly as the script printed it. Do not reformat, round, or trim it.
3) After it, add at most two sentences reading it, using only numbers the report shows.

Never estimate, recompute, or fill in a number the script did not print. If the script fails or prints no data, say so and show its message.
