"""The reason for the Philippines' level comes from what set it: politics at home stops at L2.
Run: python tests/test_philippines_reason.py. No network."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import level_reasons
import rhetoric_tracker_philippines as ph

COURT = {'title': 'What Sara Duterte\u2019s Impeachment Conviction Means for the Future of Philippine Politics', 'source': 'Time Magazine'}
SEA = [{'title': 'US, China trade barbs over water cannon attack on PCG', 'source': 'Manila Standard'},
       {'title': 'China Coast Guard fires water cannon, sideswipes Philippine vessel', 'source': 'Rappler'}]


def reason(level, articles):
    return level_reasons.build('philippines', {'top_articles': articles, 'level_explainer': {'headline': SEA[0]['title'], 'outlet': 'Manila Standard'}},
                               level, 'The Philippines')


fails = 0
for what, good, got in [
    ('L3: the attack at sea, not the conviction', lambda g: g['reason'].startswith('Chinese ships used a water cannon') and 'water cannon' in g['headline'], reason(3, [COURT] + SEA)),
    ('L3 with no sea headline saved: still not the conviction', lambda g: 'Duterte' not in g['text'], reason(3, [COURT])),
    ('L2: the conviction may be the reason', lambda g: 'convicted in her impeachment trial' in g['reason'], reason(2, [COURT])),
]:
    ok = bool(good(got))
    fails += not ok
    print('[%s] %s: %s' % ('PASS' if ok else 'FAIL', what, got['text']))
for (theatre, actor), cap in level_reasons._STOPS_AT.items():
    ok = ph.ACTOR_LEVEL_CAP[actor] == cap
    fails += not ok
    print('[%s] the same limit as in the tracker: %s L%d' % ('PASS' if ok else 'FAIL', actor, cap))
sys.exit(bool(fails))
