#!/usr/bin/env python3
"""How your Claude Code output splits between the main model and its subagents.

Usage: python3 usage_stats.py [EXTRA_ROOT ...] [--since YYYY-MM-DD]

Reads the transcripts in $CLAUDE_CONFIG_DIR/projects (or ~/.claude/projects) plus
any folders given. Read only: writes no files, sends nothing, prints counts only.

What it counts (dates are UTC):
1) Assistant replies. One API response is written as several lines that share a
   message id. Each id counts once across all files, with the largest
   output_tokens seen for it. Lines with model "<synthetic>" are skipped.
2) Files under <session>/subagents/ are subagent work, the rest is the
   orchestrator (the session's main model). Fork agents copy their parent's
   messages, so an id found in several files belongs to a non-fork file first,
   then a subagent file, then the lowest spawnDepth, then the earliest file.
3) A task is an Agent or Task tool call by the orchestrator, linked to its
   subagent file by the toolUseId in that agent's .meta.json. It ran on the
   model family with the most output in that subagent file.
4) A session's orchestrator model is the family with the most orchestrator output.
"""
import argparse
import collections
import datetime
import json
import os

KNOWN_FAMILIES = ('opus', 'sonnet', 'haiku', 'fable', 'mythos')
SPAWN_TOOLS = ('Agent', 'Task')
MIN_BEST_TOKENS = 500000


def family(model):
    m = (model or 'unknown').lower()
    return next((f for f in KNOWN_FAMILIES if f in m), m)


def scan(job):
    """Read one transcript. Keeps message ids, models, token counts and timestamps only."""
    path, is_sub = job
    msgs, spawns, meta = {}, {}, {}  # msgs: id -> [model, output_tokens, first timestamp]
    if is_sub:
        try:
            with open(path[:-len('.jsonl')] + '.meta.json', encoding='utf-8') as fh:
                m = json.load(fh)
            meta = {k: m.get(k) for k in ('isFork', 'spawnDepth', 'toolUseId')}
        except (OSError, ValueError, AttributeError):
            pass
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            for line in fh:
                if '"assistant"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                m = d.get('message') if isinstance(d, dict) and d.get('type') == 'assistant' else None
                if not isinstance(m, dict) or not m.get('id') or m.get('model') == '<synthetic>':
                    continue
                out = (m.get('usage') or {}).get('output_tokens') or 0
                ts = d.get('timestamp') or ''
                e = msgs.setdefault(m['id'], [m.get('model'), 0, ts])
                e[1] = max(e[1], out)
                e[2] = min(filter(None, (e[2], ts)), default='')
                for c in m.get('content') or []:
                    if isinstance(c, dict) and c.get('type') == 'tool_use' and c.get('name') in SPAWN_TOOLS:
                        spawns.setdefault(c.get('id'), m['id'])
    except OSError:
        pass
    return msgs, spawns, meta


def find_files(roots):
    """[(path, is_subagent, session key)] for every .jsonl under the roots, each real file once."""
    jobs, seen = [], set()
    for ri, root in enumerate(roots):
        for dp, _, fns in os.walk(root):
            for fn in fns:
                p = os.path.join(dp, fn)
                if not fn.endswith('.jsonl') or os.path.realpath(p) in seen:
                    continue
                seen.add(os.path.realpath(p))
                parts = os.path.relpath(p, root).split(os.sep)
                is_sub = 'subagents' in parts  # session key: root, project folder, session id
                key = parts[:parts.index('subagents')] if is_sub else parts[:-1] + [fn[:-len('.jsonl')]]
                jobs.append((p, is_sub, (ri,) + tuple(key)))
    jobs.sort(key=lambda j: -os.path.getsize(j[0]))  # big files first spreads the work
    return jobs


def scan_all(jobs):
    args = [(p, sub) for p, sub, _ in jobs]
    if len(args) > 20:
        try:
            import multiprocessing
            with multiprocessing.Pool(min(os.cpu_count() or 1, 16)) as pool:
                return pool.map(scan, args, chunksize=1)
        except Exception:
            pass  # no process pool on this system, read in one process instead
    return [scan(a) for a in args]


def collect(roots, since=''):
    jobs = find_files(roots)
    files = scan_all(jobs)

    def rank(i):  # lower rank owns a message id held by several files
        msgs, _, meta = files[i]
        first = min((e[2] for e in msgs.values() if e[2]), default='9')
        return (bool(meta.get('isFork')), not jobs[i][1], meta.get('spawnDepth') or 1, first, jobs[i][0])
    ranks = [rank(i) for i in range(len(files))]

    owned = {}  # message id -> [model, output_tokens, first timestamp, owning file]
    for i, (msgs, _, _) in enumerate(files):
        for mid, (model, out, ts) in msgs.items():
            g = owned.get(mid)
            if g is None:
                owned[mid] = [model, out, ts, i]
                continue
            g[1] = max(g[1], out)
            g[2] = min(filter(None, (g[2], ts)), default='')
            if ranks[i] < ranks[g[3]]:
                g[3] = i

    file_out = collections.defaultdict(collections.Counter)  # all dates, gives the model a subagent ran on
    for model, out, ts, i in owned.values():
        file_out[i][family(model)] += out
    agent_for_task = {f[2]['toolUseId']: i for i, f in enumerate(files) if f[2].get('toolUseId')}

    who = collections.Counter()  # (role, family) -> output tokens
    sess = collections.defaultdict(lambda: {'orch': collections.Counter(), 'sub': collections.Counter(),
                                            'days': set(), 'opus_tasks': 0})
    days = set()
    for model, out, ts, i in owned.values():
        if since and ts < since:
            continue
        role = 'sub' if jobs[i][1] else 'orch'
        who[(role, family(model))] += out
        s = sess[jobs[i][2]]
        s[role][family(model)] += out
        if ts:
            s['days'].add(ts[:10])
            days.add(ts[:10])
    if not sess:
        return None

    spawns, tasks = {}, collections.Counter()  # spawns: tool call id -> message id
    for f in files:
        spawns.update(f[1])
    for tid, mid in spawns.items():
        model, _, ts, owner = owned[mid]
        if jobs[owner][1] or (since and ts < since):
            continue  # issued by a subagent, or before --since
        a = agent_for_task.get(tid)
        ran_on = file_out[a].most_common(1)[0][0] if a is not None and file_out[a] else None
        tasks['total'] += 1
        if ran_on == 'opus':
            tasks['opus'] += 1
            sess[jobs[owner][2]]['opus_tasks'] += 1
        else:
            tasks['same' if ran_on == family(model) else 'other'] += 1

    rows = []
    for s in sess.values():
        orch = sum(s['orch'].values())
        ofam = s['orch'].most_common(1)[0][0] if orch else None
        rows.append({'total': orch + sum(s['sub'].values()), 'orch': orch, 'opus': s['sub']['opus'],
                     'same': s['sub'][ofam] if ofam else 0, 'days': len(s['days']), 'tasks': s['opus_tasks'], 'ofam': ofam})
    return {'files': len(jobs), 'sessions': len(sess), 'total': sum(who.values()), 'who': who, 'tasks': tasks,
            'rows': rows, 'first': min(days, default='?'), 'last': max(days, default='?')}


def num(n):
    return '{:,}'.format(n)


def pct(a, b):
    return '%.1f%%' % (100.0 * a / b) if b else '0.0%'


def render(s):
    tot = s['total']
    L = ['**Claude Code output, %s to %s:** %s sessions, %s transcript files read, %s output tokens.'
         % (s['first'], s['last'], num(s['sessions']), num(s['files']), num(tot)),
         '', '### Who wrote the output', '', '| Writer | Model | Output tokens | Share |', '|---|---|---:|---:|']
    for (role, fam), out in sorted(s['who'].items(), key=lambda kv: (kv[0][0] != 'orch', -kv[1], kv[0][1])):
        if out:
            L.append('| %s | %s | %s | %s |' % ('Orchestrator' if role == 'orch' else 'Subagents', fam, num(out), pct(out, tot)))
    t = s['tasks']
    L += ['', '### Tasks handed to subagents', '', '| Tasks | Count |', '|---|---:|',
          '| Total | %s |' % num(t['total']), '| Ran on Opus | %s |' % num(t['opus']),
          "| Ran on the orchestrator's own model (not Opus) | %s |" % num(t['same']),
          '| Ran on another model, or no transcript found | %s |' % num(t['other'])]

    # A session led by Opus itself hands Opus work to Opus, which moves nothing, so it is left out.
    best = [r for r in s['rows'] if r['total'] >= MIN_BEST_TOKENS and r['tasks'] > 0 and r['ofam'] != 'opus']
    best = sorted(best, key=lambda r: (-r['opus'] / r['total'], -r['total']))[:4]
    L += ['', '### Best sessions', '', 'Top 4 by Opus worker share, among sessions with at least %s output tokens '
          'and at least one task that ran on Opus. Sessions led by Opus itself are left out.' % num(MIN_BEST_TOKENS), '']
    if best:
        L += ['| Session | Days | Output tokens | Orchestrator % | Opus workers % | Tasks sent to Opus |',
              '|---:|---:|---:|---:|---:|---:|']
        for n, r in enumerate(best, 1):
            L.append('| %d | %d | %s | %s | %s | %d |' % (n, r['days'], num(r['total']), pct(r['orch'], r['total']),
                                                         pct(r['opus'], r['total']), r['tasks']))
        if len(best) > 1:
            sm = {k: sum(r[k] for r in best) for k in ('days', 'total', 'orch', 'opus', 'tasks')}
            L.append('| **%s** | **%d** | **%s** | **%s** | **%s** | **%d** |' % (
                {2: 'Both', 3: 'All three', 4: 'All four'}[len(best)], sm['days'], num(sm['total']), pct(sm['orch'], sm['total']),
                pct(sm['opus'], sm['total']), sm['tasks']))
    else:
        L.append('No session qualifies yet.')

    nw = [r for r in s['rows'] if r['tasks'] > 0 and r['same'] < 0.01 * r['total']]
    nw_tot = sum(r['total'] for r in nw)
    L += ['', "Sessions where no worker ran on the orchestrator's model: %s sessions, %s output tokens, %s written by Opus workers."
          % (num(len(nw)), num(nw_tot), pct(sum(r['opus'] for r in nw), nw_tot)),
          '', '- These are output tokens only. Input and cache tokens are not counted.',
          '- Token share is not the same as weekly limit saved. That depends on how your plan weighs each model.',
          "- Claude Code's own background calls are not written to transcripts, so they are missing here."]
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser(description='Show how Claude Code output splits between the main model and subagents.')
    ap.add_argument('roots', nargs='*', help='extra transcript folders to read')
    ap.add_argument('--since', type=datetime.date.fromisoformat, help='count only replies on or after this UTC date (YYYY-MM-DD)')
    a = ap.parse_args()
    a.since = a.since.isoformat() if a.since else ''
    cfg = os.environ.get('CLAUDE_CONFIG_DIR')
    base = os.path.expanduser(cfg) if cfg else os.path.join(os.path.expanduser('~'), '.claude')
    looked, roots = [], []
    for r in [os.path.join(base, 'projects')] + a.roots:
        r = os.path.realpath(os.path.expanduser(r))
        if r not in looked:
            looked.append(r)
            if os.path.isdir(r):
                roots.append(r)
    s = collect(roots, a.since)
    if not s:
        print('No Claude Code transcripts with output found in %s%s.'
              % (', '.join(looked), ' since ' + a.since if a.since else ''))
        return
    print(render(s))


if __name__ == '__main__':
    main()
