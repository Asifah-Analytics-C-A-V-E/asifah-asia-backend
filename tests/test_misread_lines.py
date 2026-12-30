"""Run: python tests/test_misread_lines.py   (no network, no Redis)

Two lines did not match the headline behind them (Dec 30 2026):
- "An attack hit Balochistan" came from "Six terrorists killed in separate operations in Balochistan",
  an army raid. An attack by gunmen or a Baloch group still reads as an attack.
- "North Korea launched a missile this week" came from "two North Korean missile units on combat alert"
  and from Russia's use of missiles bought from the North. A launch needs a launch word.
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


def baloch(t):
    return m.vector_cooccurrence('pakistan', arts(t))[1]['vectors']['balochistan']['rule']


def dprk_rules(t):
    a = m.read_actors('japan', arts(t)).get('dprk_threat', {})
    return {e.get('rule') for e in a.get('examples', [])}


print('Balochistan: an army raid is no attack')
for t in ('Six terrorists killed in separate operations in Balochistan', 'Security forces kill five militants in intelligence-based operation in Sibi, Balochistan',
          'Troops kill four terrorists in operation against militants in Kech, Balochistan'):
    check('not an attack: ' + t, baloch(t) == 'baloch_attack', False)
for t in ('Gunmen kill 11 coal miners in southwestern Pakistan', 'Militants attack security post in Kharan, Balochistan, killing four soldiers',
          'BLA attack kills 10 soldiers in Balochistan'):
    check('still an attack: ' + t, baloch(t), 'baloch_attack')
for t in ('Terrorists attack police station in Quetta, 12 officers and 5 terrorists killed in firefight',
          'Gunmen storm bank in Balochistan, security forces kill 7 attackers', 'Seven soldiers, 10 militants killed in Balochistan attack',
          'Suicide bomber hits convoy in Balochistan; troops kill three attackers', 'Blast kills 9 in Quetta during operation against militants'):
    check('an attack the army answered is still an attack: ' + t, baloch(t), 'baloch_attack')

print('\nJapan: a missile launch needs a launch word')
for t in ('Kim Jong Un announces two North Korean missile units on combat alert', 'Kim says two North Korean missile units will enter combat alert in January',
          'Russia continues to deploy North Korean missiles it already received'):
    check('no launch: ' + t, 'missile_launch' in dprk_rules(t) or 'missile_at_japan' in dprk_rules(t), False)
for t in ('North Korea fires ballistic missile, South Korea says', 'North Korea launches short-range missiles off east coast'):
    check('a launch: ' + t, 'missile_launch' in dprk_rules(t), True)
for t in ('North Korea fires ballistic missile, Seoul says it will respond', 'North Korea test-fires ICBM that could reach US',
          'North Korea launches missiles as Russia talks loom', 'North Korea conducts missile test',
          'N. Korea fires several short-range ballistic missiles into sea'):
    check('a launch, whatever else the title says: ' + t, 'missile_launch' in dprk_rules(t) or 'missile_at_japan' in dprk_rules(t), True)

print('\n%s' % ('ALL PASS' if not FAILS else '%d FAIL' % len(FAILS)))
sys.exit(1 if FAILS else 0)
