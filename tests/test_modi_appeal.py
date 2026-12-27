"""Tests for modi_appeal.py: an appeal to his own states is not a threat, a real threat still counts."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import modi_appeal  # noqa: E402

EN = 'pm modi calls on'
NOT_A_THREAT = [
    # The two real headlines of Dec 27 2026.
    'PM Modi calls on States to tap into opportunities from recent FTAs',
    'PM Modi calls on states to tap into opportunities from recent free trade agreements - Mint',
    'PM Modi calls on states to boost exports as US tariffs bite',
    'PM Modi calls on exporters to use the UK trade deal',
    'PM Modi calls on industry to invest in chips and compete with China',
    'PM Modi calls on citizens to vote in record numbers',
    'PM Modi calls on youth to end drug abuse',
    'PM Modi calls on farmers to cut use of chemical fertiliser',
    'PM Modi calls on states to cut red tape and end trade curbs between states',
    'PM Modi calls on states to hold border trade fairs',
    'PM Modi calls on President Droupadi Murmu',
    'PM Modi calls on Chinese President Xi Jinping in Kazan',
    'PM Modi calls on world to adopt yoga',
    'PM Modi calls on global investors to join India growth story',
    'PM Modi calls on China to deepen trade ties',
    'PM Modi calls on people to buy local for Diwali',
    'PM Modi calls on states to adopt FTAs. Pakistan attack kills five near border.',
]
A_THREAT = [
    'PM Modi calls on Pakistan to stop backing terror or lose all trade',
    'PM Modi calls on Pakistan to hand over the Pahalgam gunmen',
    'PM Modi calls on China to end rare earth export curbs or face tariffs',
    'PM Modi calls on China to pull back from Depsang',
    'PM Modi calls on Beijing to stop dumping steel, warns of duties',
    'PM Modi calls on world to isolate Pakistan over terror',
    'PM Modi calls on G20 to act against cross-border terrorism',
    'PM Modi calls on both sides to agree a ceasefire',
    'PM Modi calls on Bangladesh to curb attacks on Hindus',
    'PM Modi calls on states to hold civil defence drills',
    'PM Modi calls on citizens to boycott Turkish goods',
    'PM Modi calls on Indians to stop buying Chinese goods',
    'PM Modi calls on citizens to avoid buying gold for a year',
    'PM Modi calls on nation to prepare for war',
    'PM Modi calls on Indians to postpone foreign travel to save dollars',
]


def check(name, got, want):
    print('%s %s: got %r want %r' % ('PASS' if got == want else 'FAIL', name, got, want))
    return got == want


def _level(headline):
    """The level the India tracker gives Modi's own line when two outlets carry it."""
    import rhetoric_tracker_india as india
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    arts = [{'title': headline, 'description': '', 'url': 'https://%s.example/%d' % (o, i), 'publishedAt': now,
             'source': {'name': o}} for i, o in enumerate(('The Hindu', 'Mint'))]
    got = india._score_actor('pmo', arts)
    return max([a['level'] for a in got['top_articles']] or [0])


def main():
    ok = True
    for h in NOT_A_THREAT:
        ok &= check(h, modi_appeal.counts(EN, h.lower()), False)
    for h in A_THREAT:
        ok &= check(h, modi_appeal.counts(EN, h.lower()), True)
    ok &= check('other lines are left alone', modi_appeal.counts('modi warns china', 'modi warns china'), True)
    ok &= check('hindi: appeal to vote', modi_appeal.counts('मोदी ने अपील', 'पीएम मोदी ने अपील की, मतदान करें'), False)
    ok &= check('hindi: appeal on terror from Pakistan',
                modi_appeal.counts('मोदी ने अपील', 'पाकिस्तान के आतंक पर पीएम मोदी ने अपील की'), True)

    ok &= check('tracker: free trade appeal', _level(NOT_A_THREAT[0]), 1)
    ok &= check('tracker: Pakistan appeal', _level(A_THREAT[0]), 3)
    ok &= check('tracker: China appeal', _level(A_THREAT[2]), 3)
    ok &= check('tracker: gold appeal', _level(A_THREAT[12]), 3)
    ok &= check('tracker: Modi warns China over trade', _level('PM Modi warns China over trade dumping'), 4)
    ok &= check('tracker: Modi warns Pakistan on trade', _level('PM Modi warns Pakistan: no trade until terror ends'), 4)
    print('ALL PASS' if ok else 'SOME FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
