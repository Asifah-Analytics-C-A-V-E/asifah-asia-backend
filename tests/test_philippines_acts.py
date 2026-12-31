"""Run: python tests/test_philippines_acts.py   (no network, no Redis)

The Philippines' L3 at sea needs an act, reported by two outlets: blocking, swarming, a dangerous move.
Patrols and Chinese ships seen at a shoal stay at L2 (decided Dec 30 2026). L4 and L5 keep their rules.
"""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import asia_signal_matcher as m  # noqa: E402

FAILS = []


def check(name, got, want):
    ok = got == want
    print('%s  %s  (got %r, want %r)' % ('PASS' if ok else 'FAIL', name[:120], got, want))
    if not ok:
        FAILS.append(name)


def arts(t, outlets=('Reuters', 'AP')):
    now = datetime.now(timezone.utc).isoformat()
    return [{'title': '%s - %s' % (t, o), 'source': {'name': o}, 'description': t, 'publishedAt': now, 'url': 'https://x%d.example/a' % i}
            for i, o in enumerate(outlets)]


def sea(t, outlets=('Reuters', 'AP')):
    return m.read_actors('philippines', arts(t, outlets)).get('china_scs_pressure', {}).get('level', 0)


print('Patrols and ships seen stay at L2')
for t in ('China Coast Guard highlights routine patrols at Sabina Shoal, underscoring presence in disputed waters',
          "China's navy and coast guard both patrolled Scarborough Shoal on the same day",
          'AFP counts 13 Chinese vessels in four West Philippine Sea features, down from 26 before Christmas',
          'Chinese ships spotted near Scarborough Shoal', 'Chinese coast guard vessels spotted off the Philippines'):
    check('L2: ' + t, sea(t), 2)
check('no higher than L2: China says it patrolled Scarborough', sea('China Says Its Military, Coast Guard Patrolled Disputed Scarborough Shoal') <= 2, True)

print('\nAn act on two outlets is L3; ramming, water cannon and blocking keep L4')
for t in ('Chinese vessels swarm Philippine-held Thitu Island', 'Chinese jet makes unsafe intercept of Philippine plane over Scarborough',
          'Chinese ship cuts across bow of Philippine coast guard vessel at Scarborough',
          'Chinese coast guard prevents Filipino fishermen from entering Scarborough Shoal',
          'Chinese ship comes within metres of Philippine vessel in West Philippine Sea',
          'Chinese vessels surround BRP Teresa Magbanua near Escoda Shoal',
          'Chinese coast guard ships box in Philippine patrol boat at Scarborough',
          'Chinese militia boats corner Filipino fishermen near Sabina Shoal',
          'Chinese coast guard blocks Philippine resupply mission to Second Thomas Shoal',
          "Philippines accuses Chinese boats of 'dangerous' actions in high-seas medevac"):
    check('L3: ' + t, sea(t), 3)
for t in ('Chinese coast guard rams Philippine vessel near Second Thomas Shoal', 'China Coast Guard fires water cannon at Philippine boat at Scarborough',
          'Chinese coast guard blocked Philippine resupply boats at Second Thomas Shoal'):
    check('L4 kept: ' + t, sea(t), 4)

print('\nThe Philippines acting, words about past acts, and shadowing alone stay at L2')
for t in ('Philippines drives away Chinese research vessel from its waters', "Marcos slams China's aggressive actions in West Philippine Sea",
          "Philippines says China's dangerous actions will not deter resupply", 'Philippines, US hold sail near Scarborough as Chinese navy shadows',
          'China Coast Guard shadows Philippine patrol boat near Second Thomas Shoal'):
    check('L2: ' + t, sea(t), 2)

print('\nOne outlet is not enough for L3')
for t in ('Chinese vessels swarm Philippine-held Thitu Island', "Philippines accuses Chinese boats of 'dangerous' actions in high-seas medevac"):
    check('one outlet, L2: ' + t, sea(t, ('Reuters',)), 2)

print('\nL5 keeps its rule')
check('L5: a Filipino killed', sea('Filipino fisherman killed after Chinese vessel rams boat near Scarborough'), 5)

print('\n%s' % ('ALL PASS' if not FAILS else '%d FAIL' % len(FAILS)))
sys.exit(1 if FAILS else 0)
