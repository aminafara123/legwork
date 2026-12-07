#!/usr/bin/env python3
"""Self-check for usage_stats.py on a tiny fake transcript tree. Prints ok."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usage_stats  # noqa: E402


def reply(mid, model, out, ts, content=()):
    return {'type': 'assistant', 'timestamp': ts,
            'message': {'id': mid, 'model': model, 'usage': {'output_tokens': out}, 'content': list(content)}}


def write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r, separators=(',', ':')) + '\n')


with tempfile.TemporaryDirectory() as root:
    spawn = {'type': 'tool_use', 'id': 'tu1', 'name': 'Agent', 'input': {}}
    main_rows = [reply('m1', 'claude-fable-9', 1, '2026-01-01T10:00:00Z'),        # one response, three lines
                 reply('m1', 'claude-fable-9', 5, '2026-01-01T10:00:01Z', [spawn]),
                 reply('m1', 'claude-fable-9', 9, '2026-01-01T10:00:02Z'),
                 reply('s1', '<synthetic>', 1000, '2026-01-01T10:00:03Z'),        # skipped
                 {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'tu1'}]}}]
    write(os.path.join(root, 'proj', 'sess1.jsonl'), main_rows)
    sub = os.path.join(root, 'proj', 'sess1', 'subagents')
    write(os.path.join(sub, 'agent-a1.jsonl'), [reply('m2', 'claude-opus-9', 100, '2026-01-02T09:00:00Z')])
    with open(os.path.join(sub, 'agent-a1.meta.json'), 'w', encoding='utf-8') as fh:
        json.dump({'toolUseId': 'tu1', 'agentType': 'general-purpose'}, fh)
    # a fork copies its parent's reply: it must still count once, for the parent
    write(os.path.join(sub, 'agent-f1.jsonl'), main_rows[2:3])
    with open(os.path.join(sub, 'agent-f1.meta.json'), 'w', encoding='utf-8') as fh:
        json.dump({'isFork': True}, fh)

    s = usage_stats.collect([root])
    assert s['files'] == 3 and s['sessions'] == 1, s
    assert s['total'] == 109, s['total']
    assert s['who'] == {('orch', 'fable'): 9, ('sub', 'opus'): 100}, s['who']
    assert dict(s['tasks']) == {'total': 1, 'opus': 1}, s['tasks']
    assert s['rows'] == [{'total': 109, 'orch': 9, 'opus': 100, 'same': 0, 'days': 2, 'tasks': 1, 'ofam': 'fable'}], s['rows']
    assert (s['first'], s['last']) == ('2026-01-01', '2026-01-02')
    assert usage_stats.collect([root], since='2026-01-02')['total'] == 100
    assert usage_stats.family('claude-mythos-1') == 'mythos' and usage_stats.family('new-model-7') == 'new-model-7'
    text = usage_stats.render(s)
    assert 'proj' not in text and 'sess1' not in text and '109 output tokens' in text, text

with tempfile.TemporaryDirectory() as empty:
    assert usage_stats.collect([empty]) is None

print('ok')
