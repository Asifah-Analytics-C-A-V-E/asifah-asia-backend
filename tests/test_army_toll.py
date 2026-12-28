"""Dead ISIS-K militants in a raid are no ISIS-K attack on Afghanistan (army_toll.py, Dec 28 2026).
"40 ISIS-K militants killed in army raid" read L4. A Pakistani strike inside Afghanistan is still L4, whoever it kills.
Run: python tests/test_army_toll.py. No network."""
import contextlib
import io
import os
import sys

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

print('\n%s' % ('ALL PASS' if not FAILS else '%d FAILED: %s' % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
