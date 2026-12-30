"""India's reason states its type of pressure, for the GPI map, and nothing else changes.
Run: python tests/test_india_type.py. No network."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asia_signal_matcher as m
import level_reasons as lr

AXES = {'kinetic', 'economic', 'diplomatic', 'humanitarian', 'governance'}
# Every rule and every line of India's tracker has a type, so a new one cannot be forgotten.
rules = {r['name'] if isinstance(r, dict) else r[0] for rs in m.INDIA_VECTORS.values() for r in rs}
assert rules == set(lr._TYPES['india']['rules']), rules ^ set(lr._TYPES['india']['rules'])
src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rhetoric_tracker_india.py'), encoding='utf-8').read()
for actor in lr._TYPES['india']['actors']:
    assert "    '%s': {" % actor in src, actor
assert set(lr._TYPES['india']['rules'].values()) | set(lr._TYPES['india']['actors'].values()) <= AXES
print('ok  every India rule and line has a type')


def raw(titles=(), **actors):
    return {'top_articles': [{'title': t, 'source': o} for t, o in titles], 'level_explainer': {'headline': 'A story', 'outlet': 'Mint'},
            'actors': {k: {'level': v} for k, v in actors.items()}}


# The live headlines of Dec 30 2026.
LIVE = [('Fewer troops at LAC, but Beijing\u2019s Arunachal claim, support to Pakistan cloud India-China thaw\u2014Pentagon - ThePrint', 'The Print'),
        ('Arunachal claim, Tibet dam, Pak support \u2018undercut\u2019 China\u2019s India outreach: Pentagon report', 'Times of India'),
        ('Queering the India-Pakistan Border - TheWire.in', 'The Wire')]
CASES = [
    ('live, Dec 30 2026', 2, raw(LIVE, adversary_crossreads=2), 'diplomatic'),
    ('Dec 28 2026: no story stands out', 2, raw(adversary_crossreads=2, pmo=1), 'diplomatic'),
    ('fire across the line', 4, raw([('Pakistan shelling along Line of Control kills two in Poonch', 'The Hindu')], adversary_crossreads=4), 'kinetic'),
    ('US tariffs', 3, raw([('Trump puts new 50% tariffs on India', 'Reuters')], adversary_crossreads=3), 'economic'),
    ('politics at home', 2, raw(opposition=2), 'governance'),
    ('nothing at L2', 2, raw(pmo=1), None),
    ('below L2', 1, raw(LIVE, adversary_crossreads=1), None),
    ('L0', 0, raw(), None),
    ('odd data', 2, {'actors': {'pmo': 'x', 'mea': {'level': 'high'}}}, None),
]
for what, level, data, want in CASES:
    got = lr.build('india', data, level, 'India')
    assert got['level'] == level and got.get('pressure_type') == want, (what, got)
    print('ok  %-34s %-10s %s' % (what, want, got['reason'][:70]))

# The text is the same as without the type, and no other country gets the new field.
types, lr._TYPES = lr._TYPES, {}
plain = {w: lr.build('india', d, lv, 'India') for w, lv, d, _ in CASES}
lr._TYPES = types
for w, lv, d, _ in CASES:
    got = lr.build('india', d, lv, 'India')
    got.pop('pressure_type', None)
    assert got == plain[w], w
for other in ('china', 'pakistan', 'japan', 'philippines', 'vietnam', 'taiwan', 'dprk', 'afghanistan', 'south_korea', 'australia'):
    assert 'pressure_type' not in lr.build(other, raw(LIVE, adversary_crossreads=2), 2, other), other
print('ok  no word of the reason changes, and no other country gets the field')
