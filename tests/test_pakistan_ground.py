"""Run: python tests/test_pakistan_ground.py   (no network, no Redis)

"Pakistan sends ground troops into Afghanistan" read as nothing on both pages. It is L5 on Pakistan's own
ladder and at least L4 on Afghanistan's, when two outlets report it as done.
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


def arts(title, outlets):
    now = datetime.now(timezone.utc).isoformat()
    return [{'title': '%s - %s' % (title, o), 'source': {'name': o}, 'description': title, 'publishedAt': now, 'url': 'https://x%d.example/a' % i}
            for i, o in enumerate(outlets)]


def rule(title, outlets=('Reuters', 'AFP')):
    v = m.vector_cooccurrence('pakistan', arts(title, outlets))[1]['vectors']['afghanistan_border']
    return v['level'], v['rule'] == 'pakistan_ground'


YES = ['Pakistan sends ground troops into Afghanistan', 'Pakistani troops cross into Afghanistan after deadly attack', "Pakistan's army enters eastern Afghanistan",
       'Pakistani forces push into Nangarhar as fighting widens', 'Pakistan invades Afghanistan', 'Pakistan launches ground offensive in Afghanistan',
       'Pakistani tanks roll into Kandahar province', 'Pakistani soldiers cross the border into Afghanistan, Taliban say', 'Pakistani army seizes Spin Boldak',
       'Pakistan deploys thousands of troops inside Afghanistan', 'Pakistan begins major ground operation inside Afghan territory']
NO = ['Pakistan could send ground troops into Afghanistan', 'Pakistan threatens to invade Afghanistan', 'Pakistan denies its troops entered Afghanistan',
      'Pakistan to send troops into Afghanistan, minister says', 'Will Pakistan invade Afghanistan?', 'Pakistani troops withdraw after they entered Afghanistan',
      'Afghan refugees cross into Pakistan', 'Afghan fighters cross into Pakistan', 'Pakistan sends aid trucks into Afghanistan', 'Pakistan has no plans to invade Afghanistan',
      'Pakistan sends forces to Balochistan', 'Pakistani trucks enter Afghanistan as Torkham reopens', 'Pakistan army moves troops to Afghan border',
      'Pakistan enters Afghanistan talks in Doha', 'Pakistan captures Afghan fighters near Bannu', 'Pakistan deploys more troops along Afghan border',
      'Pakistan enter Afghanistan series as favourites, cricket preview']
for t in YES:
    check('L5 on Pakistan: ' + t, rule(t), (5, True))
    check('L4 on Afghanistan: ' + t, m.fire_rules(m.norm(t), m.PROFILES['afghanistan']['pakistan_state'], m.norm(t))[:2], (4, 'pakistan_ground'))
for t in NO:
    check('not a ground attack: ' + t, rule(t)[1], False)
check('one outlet is not enough for L5', rule(YES[0], ('Reuters',))[0] <= 2, True)

print('ALL PASS' if not FAILS else '%d FAILED' % len(FAILS))
sys.exit(bool(FAILS))
