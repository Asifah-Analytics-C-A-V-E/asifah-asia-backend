"""Dec 31 2026: the Japan So What card is written when the page asks for it, after the
level rules. At L3 or higher it must not say "Japan posture at baseline"
(rhetoric_tracker_japan.py runs baseline_text.fix on the page data)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import baseline_text as BT  # noqa: E402
import japan_signal_interpreter as J  # noqa: E402

FAILS = []


def check(name, got, want):
    ok = got == want
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ': got %r, want %r' % (got, want)))
    if not ok:
        FAILS.append(name)


def page(level):
    data = {'overall_level': level, 'actor_levels': {}}
    data['so_what'] = J.interpret_japan_signals(data)
    return BT.fix(data, 'japan')


def main():
    hi = json.dumps(page(3)['so_what'])
    check('L3: no baseline in the card', 'at baseline' in hi or 'above baseline. Routine' in hi, False)
    check('L3: says the level', 'but Japan is at L3' in hi, True)
    lo = page(1)['so_what']
    check('L1: baseline kept', lo['situation'].endswith('Japan posture at baseline \u2014 no significant defense rhetoric spike.'), True)
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rhetoric_tracker_japan.py')).read()
    check('page route calls the fix', "baseline_text.fix(data, 'japan')" in src, True)
    print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
