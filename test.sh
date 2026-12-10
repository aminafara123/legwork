#!/usr/bin/env bash
# Smoke check: the pieces exist, parse, and say what they must say.
set -e
cd "$(dirname "$0")"
node --check install.js
node --check opus.js
grep -q "^model: opus" agents/opus-worker.md
grep -q "^name: opus-worker" agents/opus-worker.md
grep -qF "# Opus delegation" rules/delegation.md
node -e "const p = require('./package.json'); if (!p.bin.opus || !p.bin.legwork) process.exit(1)"
# Plugin pieces: valid JSON, an allowed name, one version everywhere, and a hook
# that does nothing but read the rule file.
node - <<'JS'
const m = require('./.claude-plugin/plugin.json');
const k = require('./.claude-plugin/marketplace.json');
const h = require('./hooks/hooks.json');
const p = require('./package.json');
const cmd = h.hooks.SessionStart[0].hooks[0].command;
if (/^(claude|anthropic)/.test(m.name)) process.exit(1);
if (m.version !== p.version || k.plugins[0].name !== m.name) process.exit(1);
if (cmd !== 'cat "${CLAUDE_PLUGIN_ROOT}/rules/delegation.md"') process.exit(1);
JS
grep -q "^name: stats" skills/stats/SKILL.md
if command -v python3 >/dev/null; then python3 skills/stats/scripts/test_usage_stats.py >/dev/null; fi
# Install twice into a throwaway config folder: files land there, rule added once.
tmp=$(mktemp -d)
CLAUDE_CONFIG_DIR="$tmp" node install.js >/dev/null
CLAUDE_CONFIG_DIR="$tmp" node install.js >/dev/null
test -f "$tmp/agents/opus-worker.md"
test "$(grep -c '^# Opus delegation' "$tmp/CLAUDE.md")" = 1
rm -rf "$tmp"
# directory/ is the hook-free, script-free copy submitted to Anthropic's plugin directory.
cmp agents/opus-worker.md directory/agents/opus-worker.md
cmp LICENSE directory/LICENSE
node -e "const a = require('./.claude-plugin/plugin.json'), b = require('./directory/.claude-plugin/plugin.json'); if (a.name !== b.name || a.version !== b.version) process.exit(1)"
node -e "const f = require('fs'); if (!f.readFileSync('directory/skills/delegate/SKILL.md', 'utf8').includes(f.readFileSync('rules/delegation.md', 'utf8').trim())) process.exit(1)"
test -z "$(find directory -type f ! -name '*.md' ! -name '*.json' ! -name '*.png' ! -name LICENSE)"
test ! -e directory/hooks
echo ok
