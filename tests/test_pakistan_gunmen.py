"""Run: python tests/test_pakistan_gunmen.py   (no network, no Redis)

"Gunmen kill 11 coal miners in southwestern Pakistan" read as nothing: the rule knew neither "kill" nor
that place. The attackers have to do it, so an army raid stays out. A Baloch group's own claim is told as
a claim, gives L3 at most, and needs two sources that are not the group's own channels. One agency's text
on three sites is one source.
"""
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import asia_signal_matcher as m  # noqa: E402
import confirmed_act as ca  # noqa: E402
import level_reasons as lr  # noqa: E402

FAILS = []


def check(name, got, want):
    ok = got == want
    print('%s  %s  (got %r, want %r)' % ('PASS' if ok else 'FAIL', name[:120], got, want))
    if not ok:
        FAILS.append(name)


def arts(items):
    now = datetime.now(timezone.utc).isoformat()
    return [{'title': '%s - %s' % (t, o), 'source': {'name': o}, 'description': t, 'publishedAt': now, 'url': 'https://x%d.example/a' % i}
            for i, (o, t) in enumerate(items)]


def line(items, vector='balochistan'):
    v = m.vector_cooccurrence('pakistan', arts(items))[1]['vectors'][vector]
    return v['level'], v['rule']


def two(t):
    return line([('Dawn', t), ('AP', t)])


# Real headlines of 2024 to 2026 come first in each list.
FACTS = """Gunmen kill 11 coal miners in southwestern Pakistan
Gunmen kill 20 miners in an attack in southwest Pakistan ahead of an Asian security summit
Gunmen kill 21 coal miners in attack in Balochistan, assailants unknown
Gunmen kill seven bus passengers in southwest Pakistan
Militants Kill 37 People In Pakistan's Restive Balochistan Province
Gunmen kill dozens of people taken from vehicles in Pakistan's restive Baluchistan province
Pakistan Says 11 Killed in Balochistan Coastal Attack Claimed by Separatists
Unidentified gunmen shoot dead five labourers in Turbat, Balochistan
Armed men kidnap and kill 4 workers in Balochistan
Pakistan army says militants kill 7 in Balochistan
BLA attack kills 11 soldiers in Pakistan
BLA fighters kill 12 soldiers in Balochistan ambush
BLF ambush on army convoy leaves six soldiers dead
Blast kills 20 in Quetta, BLA claims responsibility
BLA hijacks train in Pakistan, soldiers killed""".split('\n')
CLAIMS = """BLA claims responsibility for 19 attacks across Balochistan, says 35 Pakistani personnel killed
Baloch Liberation Army claims series of attacks on Pakistan forces
BLA claims 65 coordinated attacks on Pakistani forces in 4 days
The Balochistan Liberation Front (BLF) has claimed responsibility for an attack on a police vehicle in the Yakmach area
BRG Claims Responsibility for Multiple Attacks Across Sindh and Balochistan
Balochistan: BLA claims 25 Pakistani soldiers killed in two attacks, vows to expand highway blockades
35 Pakistani soldiers killed in 19 attacks, says BLA
BLA says it killed 10 soldiers in Kech
Baloch separatists claim attack on convoy in Pakistan""".split('\n')
NEITHER = """Security forces kill 20 terrorists in intelligence-based operations in Balochistan's Harnai and Kech: ISPR
Security forces kill 16 terrorists in Balochistan operations: ISPR
Balochistan Coal Mines Kill 91 Workers in 2026
Father-son duo shot dead in Quetta
Police kill robbery suspect in Quetta
Floods kill nine workers in Balochistan
Troops fighting militants kill 10 in Balochistan
FDA accepts BLA for heart attack drug
FDA extends BLA review after Pakistan plant attack
BRG report says attack surface grows
BLF marathon runners dead tired
BLA says talks with Pakistan possible
BLA says Pakistani forces killed ten civilians in Balochistan
Gunmen kill five police in Iran's Sistan-Baluchistan""".split('\n')
for t in FACTS:
    check('attack: ' + t, two(t), (3, 'baloch_attack'))
GROUP = ('BLA', 'BLA', 'BLA', 'BLF', 'BRG', 'BLA', 'BLA', 'BLA', 'Baloch separatists')
for g, t in zip(GROUP, CLAIMS):
    other = g + ' say fighters attacked an army post in Pakistan at night'
    check('claim: ' + t, line([('Dawn', t), ('AP', other)]), (3, 'baloch_claim'))
    check('one text on two sites: ' + t, two(t)[0], 2)
for t in NEITHER:
    check('neither: ' + t, two(t)[0] <= 2, True)

C = CLAIMS[0]
check('one outlet with a claim', line([('AP', C)])[0], 2)
check("the group's own channels alone", line([('Hakkal Media', C), ('Telegram @BLA_Official', C)])[0], 2)
OWN_WORDS = 'BLA says it hit 19 army targets and killed 35 soldiers in Balochistan'
check("the group's own channel and one outlet", line([('Hakkal Media', OWN_WORDS), ('AP', C)])[0], 2)
check('five sites with one text: L2', line([(o, C) for o in ('AP', 'Dawn', 'AFP', 'Reuters', 'DW')])[0], 2)
NEAR = 'BLA claims responsibility for 19 attacks across Balochistan; says 35 Pakistani personnel were killed'
check('nearly the same text: L2', line([('AP', C), ('Dawn', NEAR), ('DW', C)])[0], 2)
check('two sources in their own words: L3', line([('AP', C), ('Dawn', NEAR), ('Reuters', OWN_WORDS)]), (3, 'baloch_claim'))
check('one outlet with two texts: L2', line([('AP', C), ('AP', OWN_WORDS)])[0], 2)
check('eight sources: L3 at most', line([('Site %d' % i, w + ' in Pakistan, BLA claims' if i > 1 else w) for i, w in enumerate(
    [C, OWN_WORDS] + ['Army post number %d burned at %s' % (n, x) for n, x in ((3, 'dawn'), (4, 'noon'))])])[0], 3)
check('two groups, one source each: L2', line([('AP', C), ('Dawn', CLAIMS[4])])[0], 2)
check('one reported attack and one claim: L2', line([('AP', C), ('Dawn', FACTS[0])])[0], 2)
check('two sites with one text on a real attack: L3, as before', two(FACTS[0])[0], 3)

# A claim never confirms an act for the shared level rule. The tracker leaves claims out before it asks.
claims = arts([(o, C) for o in ('AP', 'Dawn', 'Reuters')])
check('without the filter it would', bool(ca.find(claims, 'pakistan')), True)
check('with the filter it does not', ca.find([a for a in claims if not m.a_claim(m.norm(m.headline_of(a)))], 'pakistan'), None)
src = open(os.path.join(os.path.dirname(__file__), '..', 'rhetoric_tracker_pakistan.py'), encoding='utf8').read()
check('the tracker has the filter', bool(re.search(r"level_gate\.apply\(result, 'pakistan'.*?a_claim", src, re.S)), True)


def reason(items, level=3):
    ex = m.vector_cooccurrence('pakistan', arts(items))[1]['vectors']['balochistan']['examples']
    return lr.build('pakistan', {'vector_matches': {'balochistan_insurgency': ex}}, level, 'Pakistan')


check('one text on two sites gives no reason', 'armed Baloch group' in reason([('AP', C), ('Dawn', C)])['reason'], False)
r = reason([('AP', C), ('Dawn', OWN_WORDS)])
check('the page says who claims it', 'says that it carried out attacks' in r['reason'] and 'own claim' in r['reason'], True)
check('the page does not tell a claim as fact', 'An attack hit' in r['reason'], False)
r = reason([('AP', FACTS[0]), ('Dawn', FACTS[0]), ('Reuters', C), ('AFP', OWN_WORDS)])
check('a reported attack comes before a claim', r['reason'].startswith('An attack hit Balochistan'), True)

# Khyber Pakhtunkhwa: the same word order.
check('Gunmen kill five in Bannu', line([('Dawn', 'Gunmen kill five in Bannu'), ('AP', 'Militants kill five in Bannu')], 'afghanistan_border')[0], 3)
check('an army raid with "kill" in Bannu', line([(o, 'Security forces kill two in Bannu operation') for o in ('Dawn', 'AP')], 'afghanistan_border')[0] <= 2, True)

# Dec 28 2026: one outlet reported attacks (L2). The claim of Dec 25 is one text on three sites, so the line stays.
LIVE = [('Telegram @Insurgent_Zone', CLAIMS[3]), ('Telegram @Insurgent_Zone', 'Security forces and militants clash in Sibi, Balochistan, one soldier killed')]
check('before', line(LIVE)[0], 2)
check('after: still L2', line(LIVE + [('The Hans India', C), ('Morung Express', C), ('Social News XYZ', C)])[0], 2)

print()
print('ALL PASS' if not FAILS else '%d FAILED: %s' % (len(FAILS), '\n  '.join(FAILS)))
sys.exit(1 if FAILS else 0)
