"""Dead ISIS-K militants in a raid are no ISIS-K attack on Afghanistan (army_toll.py, Dec 28 2026).
"40 ISIS-K militants killed in army raid" read L4. A Pakistani strike inside Afghanistan is still L4, whoever it kills.
The same for the armed groups in Mindanao. In north-west Pakistan an attack that kills ten or more people is L4.
Run: python tests/test_army_toll.py. No network."""
import contextlib
import io
import os
import sys
from datetime import datetime, timezone

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
with contextlib.redirect_stdout(io.StringIO()):
    import asia_signal_matcher as S

FAILS = []


def check(name, got, want):
    ok = got == want
    print('%s  %s  (got %r, want %r)' % ('PASS' if ok else 'FAIL', name[:120], got, want))
    if not ok:
        FAILS.append(name)


def top(t):
    n = S.norm(t)
    return max(S.fire_rules(n, rules, n)[0] for rules in S.PROFILES['afghanistan'].values())


for t in ('40 ISIS-K militants killed in army raid in Nangarhar', 'Taliban claim to have killed 9 ISIS-K fighters', 'ISIS-K commander killed in Kabul raid',
          'Two ISIS-K members killed in Kabul raid', 'Taliban troops in Nangarhar repel attack, 40 ISIS-K militants killed'):
    check(t, top(t) < 4, True)
for t in ('ISIS-K attack kills 12 in Kabul', 'ISIS-K claims Kabul bombing', 'ISIS-K gunmen killed 12 in Kabul mosque', '12 killed by ISIS-K militants in Kabul',
          'ISIS-K militants killed three Chinese workers in Kabul', '40 ISIS-K militants and 12 soldiers killed in Nangarhar clash',
          "Pakistan Strikes TTP Training Camps in Afghanistan's Paktika, over 21 Terrorists Killed", 'Pakistan airstrikes in Afghanistan kill 40 ISIS-K militants'):
    check(t, top(t), 4)



def line(rules, t):
    n = S.norm(t)
    return S.fire_rules(n, rules, n)[0]


MINDANAO = S.PROFILES['philippines']['bangsamoro_security']
for t in ('12 Abu Sayyaf militants killed in Mindanao raid', 'Dawlah Islamiyah leader killed in army operation in Mindanao',
          'Philippine troops kill 10 suspected Muslim militants in deadliest clash so far this year in Mindanao'):
    check(t, line(MINDANAO, t), 3)
for t in ('Abu Sayyaf bomb kills 20 in Sulu', 'Militants ambush kills 6 soldiers in Maguindanao', '12 militants and 3 soldiers killed in Basilan clash'):
    check(t, line(MINDANAO, t), 4)

BORDER = S.PAKISTAN_VECTORS['afghanistan_border']
for t in ("Suicide Bombing at Funeral in Pakistan's Khyber District Kills at Least 27", "Over 20 killed, 50 injured in suicide attack during funeral prayers in KP's Khyber",
          'Bomb kills at least 27 people at funeral ceremony in northwestern Pakistan', 'Pakistan funeral bombing: suicide attacker kills 27 and wounds dozens in Khyber',
          'Blast at Peshawar mosque kills 59', 'TTP militants attack kills 40 civilians in Khyber Pakhtunkhwa, Pakistan',
          'Militants storm army base in Bannu, 15 soldiers and 6 militants killed', 'Death toll in Khyber funeral bombing rises to 31'):
    check(t, line(BORDER, t), 4)
for t in ('Gunmen kill five in Bannu', '40 militants killed in Khyber Pakhtunkhwa operation', 'Security forces kill 20 in Bannu raid on militants',
          "Security forces kill 22 'Khawarij' in Bannu, one soldier martyred", 'Three killed, 27 injured in Peshawar blast', 'Gas cylinder blast at Peshawar mosque kills 14',
          'Bus plunges into ravine in Kohat, 20 dead', 'Militant attacks killed 450 in Khyber Pakhtunkhwa this year',
          '10 years after the Peshawar school attack that killed 140', 'Attack on police van in Bannu kills four, 11 attackers killed'):
    check(t, line(BORDER, t) < 4, True)


def border(*rows):
    now = datetime.now(timezone.utc).isoformat()
    return S.vector_cooccurrence('pakistan', [{'title': t, 'description': '', 'url': 'https://%s/a' % o, 'source': o, 'published': now, 'publishedAt': now} for t, o in rows])[0]


BOMB = 'Suicide bomber kills 27 at funeral in northwest Pakistan'
check('two outlets report the funeral bombing', border((BOMB, 'reuters.com'), (BOMB + ', police say', 'dawn.com')).get('afghanistan_border'), 4)
check('one outlet is not enough', border((BOMB, 'reuters.com')).get('afghanistan_border', 0) < 3, True)

print('\n%s' % ('ALL PASS' if not FAILS else '%d FAILED: %s' % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
