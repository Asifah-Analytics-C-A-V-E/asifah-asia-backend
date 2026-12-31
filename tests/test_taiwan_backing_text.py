"""Run: python tests/test_taiwan_backing_text.py   (no network, no Redis)

The coalition signal says what US backing did this week, and keeps its level, category and rank."""
import os, sys
for k in ('UPSTASH_REDIS_URL', 'UPSTASH_REDIS_TOKEN', 'UPSTASH_REDIS_REST_URL', 'UPSTASH_REDIS_REST_TOKEN'):
    os.environ.pop(k, None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
import taiwan_signal_interpreter as I

fails = 0
for label, want in (('Weaker', 'US backing weaker'), ('Mixed', 'US backing mixed'), ('Stronger', 'Coalition strong'), (None, 'US and Taiwan defense active')):
    data = {'overall_level': 3, 'so_what': {'deterrence_strength': 3, 'inbound_pressure': 3}, 'actors': {'us_partnership': {'level': 3}, 'roc_defense': {'level': 3}},
            'taiwan_watch': {'lines': [{'id': 'us_backing', 'label': label}]} if label else None}
    got = [s for s in I.build_top_signals(data) if s['category'] == 'coalition_strong']
    ok = len(got) == 1 and want in got[0]['short_text'] and (got[0]['level'], got[0]['priority']) == (3, 6)
    fails += not ok
    print('ok  ' if ok else 'FAIL', label, '->', got and got[0]['short_text'])
print('\n%d failed' % fails)
sys.exit(1 if fails else 0)
