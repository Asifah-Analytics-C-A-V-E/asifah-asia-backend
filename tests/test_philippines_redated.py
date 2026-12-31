"""Old Manila Standard stories that Google News re-dated must not set the Philippines level.
Run: python tests/test_philippines_redated.py   (no network, no Redis)

Dec 28 2026: Google News put that day's date (07:52 to 09:22 GMT) on Manila Standard stories
from July 2024 to early December 2026. "China Coast Guard fires water cannon, 'sideswipes'
Philippine vessel" is dated December 4, 2024 on its own page. With the other two-outlet story at
L3 (Lianhe Zaobao), it set the Philippines page at L3. The page used its own 7-day cutoff and never
ran redated.py.

The replay below is every story that the live scan of Dec 28 2026, 18:27 UTC showed under an actor,
with its headline, outlet and date. Descriptions are not saved in the payload, so only headlines are
read. The dates are moved forward by the time since that scan, so the replay reads the same on a
later day.
"""
import os
import sys
import types
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime, parsedate_to_datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
try:
    import flask  # noqa: F401
except ImportError:                         # the tracker imports flask for its routes only
    stub = types.ModuleType('flask')
    stub.jsonify = lambda *a, **k: None
    stub.request = None
    sys.modules['flask'] = stub

import rhetoric_tracker_philippines as ph
from redated import is_redated, why_redated
import asia_signal_matcher as asm

FAILS = []


def check(name, got, want):
    ok = got == want
    print('%s  %s  (got %r, want %r)' % ('PASS' if ok else 'FAIL', name, got, want))
    if not ok:
        FAILS.append(name)


SCAN = datetime(2026, 12, 28, 18, 27, 54, tzinfo=timezone.utc)
SHIFT = datetime.now(timezone.utc) - SCAN
GN = 'https://news.google.com/rss/articles/CBMi'


def item(title, outlet, published, url=GN):
    d = parsedate_to_datetime(published).astimezone(timezone.utc) + SHIFT
    return {'title': title, 'description': '', 'content': '', 'url': url + str(abs(hash(title)) % 10 ** 8),
            'publishedAt': format_datetime(d, usegmt=True), 'source': {'name': outlet}}


MS = 'Manila Standard'
LIVE = [
    # Manila Standard through Google News: all dated Dec 28 07:52 to 09:22 GMT
    item("China Coast Guard fires water cannon, 'sideswipes' Philippine vessel - Manila Standard", MS, 'Mon, 28 Dec 2026 08:46:43 GMT'),
    item('US, China trade barbs over water cannon attack on PCG - Manila Standard', MS, 'Mon, 28 Dec 2026 08:28:28 GMT'),
    item('PH, China reach \u2018agreement\u2019 on WPS resupply missions - Manila Standard', MS, 'Mon, 28 Dec 2026 07:52:33 GMT'),
    item('Philippines protests China\u2019s \u2018nature reserve\u2019 in Bajo de Masinloc - Manila Standard', MS, 'Mon, 28 Dec 2026 09:22:33 GMT'),
    item('Tarriela warns China could complete \u2018Iron Triangle\u2019 in WPS - Manila Standard', MS, 'Mon, 28 Dec 2026 08:58:14 GMT'),
    item('Chinese Coast Guard drives off local fishermen - Manila Standard', MS, 'Mon, 28 Dec 2026 07:54:59 GMT'),
    item("China's 'monster ship' detected in Sabina Shoal - Manila Standard", MS, 'Mon, 28 Dec 2026 08:36:13 GMT'),
    item('DFA mulls another protest vs. China - Manila Standard', MS, 'Mon, 28 Dec 2026 09:02:19 GMT'),
    # Everyone else
    item('China Coast Guard highlights routine patrols at Sabina Shoal, underscoring presence in disputed waters - \u8054\u5408\u65e9\u62a5',
         '\u8054\u5408\u65e9\u62a5', 'Sat, 26 Dec 2026 00:16:23 GMT'),
    item('Confronting China\u2019s maritime expansion in the West Philippine Sea - Philstar.com', 'Philstar.com', 'Sat, 26 Dec 2026 07:33:00 GMT'),
    item('US to help modernize Philippine military: Pentagon chief - ABS-CBN', 'ABS-CBN', 'Sun, 27 Dec 2026 04:58:15 GMT'),
    item('South China Sea Disputes And The U.S.\u2013Philippines Alliance \u2013 Analysis - Eurasia Review', 'Eurasia Review', 'Thu, 24 Dec 2026 01:45:54 GMT'),
    item('What Sara Duterte\u2019s Impeachment Conviction Means for the Future of Philippine Politics - Time Magazine', 'Time Magazine', 'Wed, 23 Dec 2026 05:30:00 GMT'),
    item("False posts twist Philippine VP Duterte's impeachment verdict - AFP Fact Check", 'AFP Fact Check', 'Fri, 25 Dec 2026 05:17:48 GMT'),
    item("Sara Duterte 'grasping at straws' in possible challenge to impeachment conviction - Ridon - GMA Network", 'GMA Network', 'Sat, 26 Dec 2026 07:39:56 GMT'),
    item('NBI summons Malou Tiquia again to explain P3-billion bribery claims', 'GMA News', 'Mon, 28 Dec 2026 15:48:15 GMT',
         url='https://www.gmanetwork.com/news/topstories/nation/1013958/'),
    item('Palace: No dropping cases vs Sara Duterte even with reconciliation - Inquirer.net', 'Inquirer.net', 'Sun, 27 Dec 2026 21:25:00 GMT'),
    item('Palace: Making peace with Marcos won\u2019t end cases vs Sara Duterte - Inquirer.net', 'Inquirer.net', 'Sun, 27 Dec 2026 08:45:00 GMT'),
    item('Sara Duterte shuts chance of reconciling with Marcos - Inquirer.net', 'Inquirer.net', 'Fri, 25 Dec 2026 14:20:00 GMT'),
    item('Palace says Sara Duterte resorting to \u2018fake news\u2019 to salvage reputation - Inquirer.net', 'Inquirer.net', 'Fri, 25 Dec 2026 11:37:00 GMT'),
    item('From a spreadsheet entry to impeachment: Sara Duterte\u2019s fall - Inquirer.net', 'Inquirer.net', 'Tue, 22 Dec 2026 16:55:00 GMT'),
    item('Luistro: Duterte\u2019s election a \u2018mistake\u2019 fixed by impeachment conviction - Inquirer.net', 'Inquirer.net', 'Tue, 22 Dec 2026 04:17:00 GMT'),
    item("Palace: Marcos doesn't consider anyone an enemy", 'GMA News', 'Mon, 28 Dec 2026 17:35:52 GMT',
         url='https://www.gmanetwork.com/news/topstories/nation/1013964/'),
    item('BI: No recorded traveler data security breach', 'Inquirer Global Nation', 'Mon, 28 Dec 2026 15:24:27 GMT',
         url='https://globalnation.inquirer.net/354085/'),
    item('Poll: Filipinos favor US, Japan, Australia, Canada as maritime partners', 'Inquirer Global Nation', 'Sun, 27 Dec 2026 19:22:43 GMT',
         url='https://globalnation.inquirer.net/354012/'),
    item('Poll: Filipinos favor US, Japan, Australia, Canada as maritime partners - Inquirer.net', 'Inquirer.net', 'Sun, 27 Dec 2026 11:22:00 GMT'),
    item('Filipinos favor US, Japan, as sea defense partners - Newswav', 'Newswav', 'Sun, 27 Dec 2026 16:19:00 GMT'),
    item('Most Filipinos want US, Japan, Australia, Canada as maritime allies \u2014 survey - ABS-CBN', 'ABS-CBN', 'Sun, 27 Dec 2026 15:52:08 GMT'),
]


def level_of(articles):
    """The tracker's own scoring path from articles to the page level (run_philippines_rhetoric_scan)."""
    actors = {k: ph._score_actor(k, articles) for k in ph.ACTORS}
    if ph._asia_cooc:
        ph._asia_cooc('philippines', articles, actors, ph.ESCALATION_LEVELS)
    for r in actors.values():
        r['level'] = min(r['level'], ph.ACTOR_LEVEL_CAP.get(r['actor'], 5))
    _, out_max = ph._composite(actors, {'marcos_state': 2.0, 'afp_pcg': 2.5, 'us_alliance': 2.5, 'regional_partners': 1.5})
    _, in_max = ph._composite(actors, {'china_scs_pressure': 3.0, 'beijing_coercion': 2.0, 'economic_pressure': 1.0})
    return ph._theatre_level(actors, out_max, in_max), actors['china_scs_pressure']['level']


# 1. The replay: before the fix L3, after it L2
before, china_before = level_of([dict(a) for a in LIVE])
kept, stats = asm.fresh([dict(a) for a in LIVE], 'test')
after, china_after = level_of(kept)
# Live on Dec 28 the page read L3 here. Since Dec 30 2026 a patrol (the Lianhe Zaobao story) is L2 and L3 needs an act
# on two outlets, so the replay reads L2 even with the re-dated copies, which are one outlet.
check('before: the page reads L2 under the Dec 30 rule (L3 live on Dec 28)', before, 2)
check('before: China at Sea reads L2 under the Dec 30 rule', china_before, 2)
check('the gate leaves out the 8 Manila Standard copies', stats.get('dropped_redated'), 8)
check('after: the page reads L2', after, 2)
check('after: China at Sea reads L2', china_after, 2)

# 2. What redated.py leaves out, and what it keeps
check('Manila Standard through Google News is left out', is_redated(LIVE[0]), True)
check('the reason', why_redated(LIVE[0]), 'outlet whose Google News copies are re-dated')
own = dict(LIVE[0], url='https://manilastandard.net/news/314827092/china-coast-guard-ship-fires-water-cannon-twice.html')
check("Manila Standard's own site is kept", is_redated(own), False)
named = item('Manila Standard reports a water cannon attack - Inquirer.net', 'Inquirer.net', 'Mon, 28 Dec 2026 09:00:00 GMT')
check('another outlet that names Manila Standard in its headline is kept', is_redated(named), False)
for a in LIVE[8:]:
    check('kept: ' + a['title'][:55], is_redated(a), False)

# 3. The date gate on the page: old items out, undated kept
now = datetime.now(timezone.utc)
old = item('China Coast Guard uses water cannon at Scarborough - Rappler', 'Rappler', format_datetime(SCAN - timedelta(days=10), usegmt=True))
undated = dict(item('Philippine Navy tracks Chinese ships - Rappler', 'Rappler', format_datetime(SCAN, usegmt=True)), publishedAt='')
kept, _ = asm.fresh([old, undated], 'test')
check('a story 10 days old is dropped', [a['title'] for a in kept].count(old['title']), 0)
check('an undated story is kept', [a['title'] for a in kept].count(undated['title']), 1)

print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
sys.exit(1 if FAILS else 0)
