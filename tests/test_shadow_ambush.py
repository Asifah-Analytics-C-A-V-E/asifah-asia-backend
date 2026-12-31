"""Dec 31 2026: shadow only. "Security forces ambushed militants" fired the Balochistan attack rule
because the word "ambush" stops the army-operation test. shadow_count.py notes each such headline;
the rule's answer does not change."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asia_signal_matcher as A  # noqa: E402
import shadow_count as SC  # noqa: E402

FAILS = []


def check(name, got, want):
    ok = got == want
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ': got %r, want %r' % (got, want)))
    if not ok:
        FAILS.append(name)


def fire(title):
    SC.drain()
    n = A.norm(title)
    got = A.fire_rules(n, A.PAKISTAN_VECTORS['balochistan'], n)[:2]
    return got, [x.get('kind') for x in SC.drain()]


def main():
    os.environ.pop('SHADOW_COUNT', None)
    check('army ambush: rule unchanged, shadow notes it',
          fire('Sibi District, Balochistan — Security forces successfully ambushed militants in Sibi'),
          ((3, 'baloch_attack'), ['ambush']))
    check('troops ambush terrorists: noted',
          fire('Troops ambush terrorists in Kalat, Balochistan, kill six')[1], ['ambush'])
    check('militants ambush the army: an attack, no note',
          fire('Militants ambush security forces convoy in Kech, Balochistan, killing 4 soldiers'),
          ((3, 'baloch_attack'), []))
    check('ambushed by militants: no note',
          fire('Security forces ambushed by militants near Turbat, Balochistan, 3 soldiers killed')[1], [])
    check('gunmen first: no note',
          fire('Gunmen ambush troops in Balochistan; security forces kill 4 militants')[1], [])
    check('army operation without ambush: still left out',
          fire('Six terrorists killed in separate operations in Balochistan'), ((0, None), []))
    os.environ['SHADOW_COUNT'] = '0'
    check('off switch: no note',
          fire('Security forces ambushed militants in Sibi, Balochistan, killing five')[1], [])
    os.environ.pop('SHADOW_COUNT')
    print('%d failed' % len(FAILS))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
