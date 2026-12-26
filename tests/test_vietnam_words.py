"""Run: python tests/test_vietnam_words.py   (no network, no Redis)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
import asia_signal_matcher as A

bad = 0


def check(ok, name):
    global bad
    if not ok:
        bad += 1
        print('FAIL', name)


def econ(title, country='vietnam', lane='economic_pressure'):
    n = A.norm(title)
    return A.fire_rules(n, A.PROFILES[country][lane], n)[0]


check(econ('Vietnam plays important role in promoting Mekong-Lancang cooperation: Chinese professor') == 0, '"important" is not an import')
check(econ('China halts imports of Vietnam lobster') == 3, 'halted imports')
check(econ('China bans import of Vietnam durian') == 3, 'banned import')
check(econ('Chinese importers drop Vietnam durian') == 3, 'importers')
check(econ('China weighs importance of trade as pressure on Japan grows', 'china', 'economic_coercion') == 2, 'trade pressure still counts')

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rhetoric_tracker_vietnam.py'), encoding='utf-8').read()
start = src.index('CPV_STATE_TRIGGERS = {')
box = {}
exec(src[start:src.index('\n}\n', start) + 3], box)


def state(text):
    n = text.lower()
    return next((lv for lv in (5, 4, 3, 2, 1) if any(A.phrase_in(p, n) for p in box['CPV_STATE_TRIGGERS'][lv])), 0)


check(state('To Lam urges party to prevent wastefulness') == 1, "the leader's name alone")
check(state('To Lam: Vietnam sovereignty at sea is not negotiable') == 3, 'the leader on sovereignty')
check(state('Vietnam rejects China claim, To Lam says') == 4, 'a rejected claim')
print('ALL PASS' if not bad else '%d FAIL' % bad)
sys.exit(1 if bad else 0)
