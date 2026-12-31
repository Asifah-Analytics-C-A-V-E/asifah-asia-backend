"""Run: python tests/test_baloch_forces_op.py   (no network, no Redis)

When the lead report on the Balochistan line is the army's own operation, the reason says so.
"Security forces successfully ambushed militants in Sibi" (Dec 31 2026) read as "An attack hit Balochistan".
A real attack still leads when there is one.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import level_reasons as lr  # noqa: E402

FAILS = []


def check(name, got, want):
    ok = got == want
    print('%s  %s  (got %r, want %r)' % ('PASS' if ok else 'FAIL', name[:100], got, want))
    if not ok:
        FAILS.append(name)


def raw(items):
    ev = [{'level': 3, 'outlet': o, 'title': t, 'trigger': 'baloch_attack', 'rule': 'baloch_attack', 'url': 'https://x.example/%d' % i}
          for i, (t, o) in enumerate(items)]
    return {'evidence': ev, 'vector_matches': {'balochistan_insurgency': ev}, 'theatre_level': 3, 'top_articles': []}


SIBI = ("Sibi District, Balochistan \u2014 Security forces successfully ambushed militants in Sibi, according to state-affiliated sour",
        'telegram @insurgent_zone')
ATTACK = ('Gunmen kill five soldiers in attack on convoy in Balochistan', 'dawn')
OPS = 'Security forces fought militants in Balochistan, in southwest Pakistan, this week.'
HIT = 'An attack hit Balochistan, in southwest Pakistan, this week.'

check('live Dec 31: the Sibi operation alone', lr.build('pakistan', raw([SIBI]), 3, 'Pakistan').get('reason'), OPS)
check('a real attack alone', lr.build('pakistan', raw([ATTACK]), 3, 'Pakistan').get('reason'), HIT)
check('a real attack leads before the operation', lr.build('pakistan', raw([SIBI, ATTACK]), 3, 'Pakistan').get('reason'), HIT)

for t, want in [(SIBI[0], True), ('Troops kill 8 terrorists in Balochistan', True), ('Police arrest 3 militants in Quetta', True),
                ('Militants ambush security forces convoy in Kech, killing 5 soldiers', False), ('Gunmen kill 4 police officers in Turbat', False),
                ('BLA says over 23 Pakistani soldiers killed in Sarlat', False)]:
    check('army operation? ' + t, bool(lr._FORCES_OP.search(t)), want)

print('\nALL PASS' if not FAILS else '\n%d FAILED' % len(FAILS))
sys.exit(1 if FAILS else 0)
