"""Run: python tests/test_japan_missiles.py   (no network, no Redis)

Japan's North Korea line (Dec 30 2026):
- L4 needs a missile that reaches Japan's waters (its EEZ), its airspace or its land. "North Korea launches missile,
  Japan says" names Japan only as the source, and a landing in the Sea of Japan outside the EEZ is a launch, L3.
- A plan, a warning, a threat or a drill against missiles is no launch.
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


def arts(t):
    now = datetime.now(timezone.utc).isoformat()
    return [{'title': '%s - %s' % (t, o), 'source': {'name': o}, 'description': t, 'publishedAt': now, 'url': 'https://x%d.example/a' % i}
            for i, o in enumerate(('Reuters', 'AP'))]


def dprk(t):
    a = m.read_actors('japan', arts(t)).get('dprk_threat', {})
    return a.get('level', 0), {e.get('rule') for e in a.get('examples', [])}


print('L4: a missile reaches Japan')
for t in ('North Korean missile flies over Japan, J-Alert tells residents to take cover', 'North Korea fires ICBM that lands inside Japan\'s EEZ',
          'North Korean ballistic missile fell in Japan\'s exclusive economic zone, Tokyo says', 'North Korea launches missile over Hokkaido'):
    check('L4: ' + t, dprk(t)[0], 4)

print('\nL3: a launch that does not reach Japan')
for t in ('North Korea launches missile, Japan says', 'North Korea fires ballistic missile into Sea of Japan',
          'North Korean missile fell outside Japan\'s EEZ, Tokyo says', 'N. Korea fires several short-range ballistic missiles into sea',
          'North Korea fires ballistic missile, Seoul says it will respond'):
    check('L3: ' + t, dprk(t)[0], 3)

print('\nA plan, a warning, a threat or a drill is no launch')
for t in ('Seoul warns North Korea may launch missile soon', 'North Korea plans to launch satellite rocket',
          'North Korea says it will fire missiles if provoked', 'South Korea launches drill against North Korean missiles',
          'Kim Jong Un announces two North Korean missile units on combat alert'):
    lvl, rules = dprk(t)
    check('no launch: ' + t, bool(rules & {'missile_launch', 'missile_at_japan'}), False)

print('\n%s' % ('ALL PASS' if not FAILS else '%d FAIL' % len(FAILS)))
sys.exit(1 if FAILS else 0)
