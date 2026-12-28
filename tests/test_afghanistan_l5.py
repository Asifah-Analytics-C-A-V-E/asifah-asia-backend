"""Afghanistan: L5 needs an event that two or more outlets report as done (afghanistan_l5.py, act_watch.py).

Run: python3 tests/test_afghanistan_l5.py
"""
import contextlib
import io
import os
import sys
from datetime import datetime, timedelta, timezone

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
for _k in list(os.environ):
    if 'UPSTASH' in _k or 'API_KEY' in _k:
        os.environ.pop(_k)
import requests


def _offline(*a, **k):
    raise requests.ConnectionError('offline')


requests.get = requests.post = requests.request = requests.Session.request = _offline
import afghanistan_l5 as S

EVENTS = '''land|Pakistani troops seize Kandahar
land|Pakistani forces capture Afghan city of Jalalabad
land|Pakistan army takes control of Khost province
land|Jalalabad falls to Pakistani forces
land|Kandahar city captured by Pakistani troops after three days of fighting
land|Pakistan occupies eastern Afghan province
land|Taliban vow revenge after Pakistani troops seize Jalalabad
land|Taliban admit Pakistani forces hold Jalalabad
land|Pakistani ground forces now control Nangarhar, residents say
land|Pakistani tanks and infantry capture provincial capital Khost
land|Pakistani troops take over Afghan provincial capital
land|UN: Pakistani troops hold Khost
kabul|Taliban lose Kabul
kabul|Taliban lose control of Kabul to resistance forces
kabul|Kabul falls to anti-Taliban forces
kabul|National Resistance Front seizes Kabul
kabul|Taliban flee Kabul as rebels enter city
kabul|Taliban government collapses
kabul|Taliban regime toppled in Afghanistan
kabul|Pakistani forces capture Kabul
kabul|ISIS-K fighters take control of Kabul
split|Rival Taliban factions exchange fire in Kabul
split|Heavy fighting between Taliban factions in Kandahar
split|Dozens killed as Taliban factions fight in Kabul
split|Taliban infighting: gun battles in Kandahar leave 20 dead
split|Haqqani and Kandahari forces clash in Kabul
split|Taliban factions battle for control of Kandahar
any|Pakistani army captures Jalalabad in biggest advance yet
any|Pakistan captures Jalalabad as Taliban retreat
any|Pakistan seizes control of Kandahar
any|Pakistani troops occupy Kandahar; Taliban vow to fight on
any|Kabul has fallen to resistance forces
any|Jalalabad under control of Pakistani army
any|Pakistan's army holds Khost for third day
any|Pakistani forces overrun Afghan city of Khost, killing dozens of Taliban
any|Resistance fighters capture Afghan capital
any|Taliban driven out of Kabul
any|Taliban regime falls
any|Afghan Taliban government overthrown in Kabul
any|Clashes between rival Taliban factions in Kabul kill 40
any|Taliban factions fight street battles in Kabul
any|Kandahar rocked by fighting between Taliban factions
any|Pakistani troops now control Jalalabad, Afghanistan's fifth-largest city
any|Pakistan's army takes Khost in cross-border offensive
any|Pakistani forces seize Afghanistan's Paktika province
any|Kabul falls
any|Taliban rule collapses in Kabul
any|Fierce fighting between Taliban factions in Kabul
any|Gun battle erupts between rival Taliban groups in Kandahar
any|Taliban factions clash in Kandahar, 15 killed
any|Afghan city of Khost falls to Pakistani army'''

# Plans, threats, denials, one side's claims, anniversaries, drills and other subjects.
NO_EVENT = '''Pakistan and the Taliban exchange airstrikes for second time this month
Pakistani airstrike in Afghanistan kills 12, Taliban says, amid mine attack tensions
Pakistani troops enter Afghanistan
Pakistani troops cross into Nangarhar in ground raid
Pakistan strikes Kabul and Kandahar
Pakistani jets hit Kandahar, killing 30
Pakistani forces seize Afghan border post
Pakistani troops capture Taliban checkpoint in Khost
Pakistani troops seize Spin Boldak border crossing
Pakistani forces capture Khost district
Pakistan says its troops seized Jalalabad
Pakistan claims control of Khost
Taliban say Pakistani troops seized Kandahar
Pakistani troops poised to seize Kandahar
Pakistan threatens to seize Jalalabad
Pakistan warns it could occupy Nangarhar
Pakistan plans to capture Khost, Taliban say
Taliban deny Pakistani troops seized Kandahar
Pakistan denies its forces hold Khost
Pakistani troops fail to capture Khost
Pakistani troops advance on Jalalabad
Will Pakistani troops seize Kandahar?
Pakistani Taliban seize Khost village
Pakistani Taliban capture city in Khyber Pakhtunkhwa
Taliban seize Kabul
Kabul falls to Taliban
Five years after Kabul fell to the Taliban, women are locked out of schools
How Kabul fell: a look back at 2021
Fall of Kabul anniversary: five years on
Taliban mark anniversary of Kabul takeover
NRF claims it seized Kabul airport
NRF attacks Taliban checkpoint in Kabul
NRF vows to take Kabul
Resistance fighters take control of district in Panjshir
ISIS-K bombing kills 60 in Kabul
Suicide bomber kills dozens at Kabul mosque
Taliban government could collapse, UN warns
Analysts fear Taliban regime collapse
Taliban lose Kabul bus contract
Taliban factions clash over girls' schools in Kabul
Rift between Kabul and Kandahar Taliban factions deepens
Taliban factions in power struggle in Kabul
Taliban deny factions exchanged fire in Kabul
Taliban fighters clash with Islamic State in Kabul
Taliban forces kill two in Kandahar
Rival Taliban factions could fight in Kabul, report warns
Pakistan take Kabul match with late wicket
Pakistan hold talks with Taliban in Kabul
Pakistan takes part in Kabul talks
Pakistani forces seize Kabul-made weapons
Pakistan's army drills capture of Afghan city in exercise
Pakistan seizes Afghan trucks at border
If Pakistan seizes Kandahar, the region will burn
Pakistani troops withdraw from Khost province
Pakistani nationals arrested in Kandahar
Soviet troops took Kabul in 1979
Taliban leave Kabul talks without a deal
Taliban leave Kabul for Doha talks
Pakistan captures two Afghan nationals in Kandahar-linked case
Pakistan hits Kandahar for second day as Taliban hold border
Taliban hold Kandahar gathering
Pakistan takes Afghan province dispute to UN
Pakistani forces kill 40 Taliban in Khost
Pakistan controls Khost border crossing
Pakistani troops capture ISIS commander in Kabul
Taliban lose Kabul court case over embassy
Pakistan army holds Kabul responsible for attack
Pakistan holds Kabul accountable for border attack
Pakistani military holds Afghan Taliban responsible after Khost attack
Islamabad holds Kandahar leadership responsible
Pakistan takes Kabul to task over militants
Pakistani officials hold Kabul talks
Taliban regime falls short on women's rights
Afghan currency falls under Taliban government
Taliban government falls out with Pakistan
Fall of Taliban regime unlikely, says analyst
End of Taliban rule is near, says NRF leader
Death toll rises as Taliban forces clash with protesters in Kandahar
Taliban fighters killed in Kabul explosion
Pakistan troops capture militants near Khost border
Pakistani forces take Khost militants into custody
IS claims it took control of Kabul district
Taliban seize Pakistani posts near Khost
Afghan Taliban capture Pakistani soldiers in Kandahar
Pakistan's hold on Kabul is slipping
US left Kabul to the Taliban
Pakistan captures Kabul's attention with drone show
Rebels seize Kabul weapons depot
Haqqani takes control of Kabul police
Resistance group holds Kabul protest
Opposition leaders hold Kabul meeting
Pakistan takes over Kabul embassy building
Pakistani delegation takes Kabul trip
Pakistani air force controls Kabul airspace
ISIS-K holds Kabul under threat
Pakistan captured Kandahar market with cheap goods
Pakistan launches ground offensive to take Khost
Pakistani troops cross border, fight Taliban near Khost
Pakistani troops seize weapons in Khost
Kabul falls silent after Pakistani air strikes
Kabul falls ill with cholera outbreak
Kabul temperature falls as winter bites
Taliban takes Kabul's last girls' school
Pakistan takes Kandahar route off trade list
Pakistani forces hold Khost militants
Pakistan captured by fog as Kabul flights cancelled
Taliban splits: Kandahar faction overrules Kabul on girls' schools
Taliban police kill two in Kandahar clash with tribe
Taliban deny infighting in Kandahar
Rumours of Taliban infighting in Kabul spread online
Pakistan-backed militants seize Khost district, Taliban say
India condemns Pakistan's seizure of Khost, calls for withdrawal
Pakistani troops may have taken Khost, satellite images suggest
Pakistani FM: we do not hold Afghan cities
Pakistan's cricketers take Kabul
After 20 years, Kabul fell in 11 days
Taliban capture Pakistani post, Kabul says
Pakistani troops took control of Afghan side of Torkham crossing'''

for line in EVENTS.split('\n'):
    kind, head = line.split('|', 1)
    got = {r['id'] for r in S.RULES if r['says'](head)}
    assert got and (kind == 'any' or kind in got), (kind, got, head)
for head in NO_EVENT.split('\n'):
    got = {r['id']: r['says'](head) for r in S.RULES if r['says'](head)}
    assert not got, (got, head)
print('headlines: %d events, %d others' % (len(EVENTS.split('\n')), len(NO_EVENT.split('\n'))))

NOW = datetime(2026, 12, 28, 18, tzinfo=timezone.utc)


def story(title, outlet, hours=2, now=NOW):
    return {'title': title, 'source': outlet, 'url': 'https://%s/x' % outlet, 'published': (now - timedelta(hours=hours)).isoformat()}


class Store(dict):
    def put(self, k, v, ttl=None):
        self[k] = v
        return True


def read(stories, store, now=NOW):
    return S.read(stories, store.get, store.put, now)


LAND = [story('Pakistani troops seize Kandahar', 'reuters.com', 3), story('Pakistani forces capture Afghan city of Kandahar after three days of fighting', 'apnews.com')]
assert read(LAND[:1], Store()) is None                                          # one outlet is not enough
assert read([LAND[0], story('Pakistani troops seize Kandahar', 'reuters.com', 1)], Store()) is None      # nor is one outlet twice
store = Store()
got = read(LAND, store)
assert got['id'] == 'land' and got['on'] and len(got['outlets']) == 2, got
later = NOW + timedelta(days=5)
assert read([], store, later)['id'] == 'land'                                    # it counts for 7 days after the newest report
assert read([], store, NOW + timedelta(days=8)) is None
# Two outlets report that it ended: it stops at once.
store = Store()
read(LAND, store)
back = [story('Taliban retake Kandahar from Pakistani forces', 'reuters.com', 1, later), story('Taliban forces recapture Kandahar', 'apnews.com', 2, later)]
assert read(back[:1], store, later) and read(back, store, later) is None
# Kabul comes before a province when both are in the news.
assert read(LAND + [story('Taliban lose Kabul', 'bbc.com'), story('Kabul falls to anti-Taliban forces', 'afp.com')], Store())['id'] == 'kabul'

# ── The whole scan, offline: the tracker, the level rule and the regional summary ──
with contextlib.redirect_stdout(io.StringIO()):
    import level_gate
    import rhetoric_tracker_afghanistan as T
    import asia_regional_bluf as B
OUTLETS = ['Reuters', 'AP', 'AFP', 'BBC']


def scan(heads, changed=False):
    """changed: talk has risen since last week, which is the second sign that L5 needs."""
    now = datetime.now(timezone.utc)
    rows = []
    for i, h in enumerate(heads):
        at = (now - timedelta(hours=2 + i)).isoformat()
        rows.append({'title': h, 'description': '', 'summary': '', 'content': '', 'url': 'https://example%d.com/%d' % (i, i), 'link': 'https://example%d.com/%d' % (i, i),
                     'source': OUTLETS[i % 4], 'source_name': OUTLETS[i % 4], 'feed_name': OUTLETS[i % 4], 'publishedAt': at, 'published': at, 'pubDate': at, 'pub_date': at,
                     'language': 'en', 'weight': 1.0, 'source_weight': 1.0, 'feed_type': 'rss'})
    store = Store()
    T.fetch_all_rss = lambda *a, **k: list(rows)
    T._redis_get, T._redis_set = (lambda k, *a, **kw: store.get(k)), (lambda k, v, *a, **kw: store.put(k, v))
    was, level_gate._changed_vs_week = level_gate._changed_vs_week, (lambda *a, **k: (True, 3)) if changed else level_gate._changed_vs_week
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return T.scan_afghanistan_rhetoric(force=True)
    finally:
        level_gate._changed_vs_week = was


def why(r):
    with contextlib.redirect_stdout(io.StringIO()):
        return B._level_reason('afghanistan', {'raw': r, 'levels': {'threat': r['theatre_level']}})


WEEK = ["Pakistan and the Taliban exchange airstrikes for second time this month", "Pakistani airstrike in Afghanistan kills 12, Taliban says, amid mine attack tensions"]
quiet = scan(WEEK)['theatre_level']
assert quiet <= 4
# The event holds L4 by itself. A second sign, here a second active thread, makes it L5.
r = scan([a['title'] for a in LAND])
assert r['theatre_level'] in (4, 5) and r['l5_event']['id'] == 'land', (r['theatre_level'], r['l5_event'])
r = scan(WEEK + [a['title'] for a in LAND], changed=True)
assert r['theatre_level'] == 5 and r['l5_gate']['any'] and r['theatre_label'] == 'Active Conflict', (r['theatre_level'], r['level_gate'])
assert 'Pakistani ground forces took a city' in r['level_explainer']['sentence'] and 'The report: ' in r['level_explainer']['sentence']
assert r['top_signals'][0]['level'] == 5 and 'took a city' in why(r)['text'] and why(r)['level'] == 5, why(r)
for heads in (['Pakistan plans to seize Kandahar, officials say', 'Pakistan could take Afghan city of Khost, minister warns'],
              ['Pakistan threatens to capture Kandahar', 'Pakistani army chief vows to take Jalalabad'],
              ['Pakistan denies its troops seized Kandahar', 'Taliban deny loss of Kandahar'],
              ['Pakistan claims its troops hold Kandahar', 'Pakistani army claims capture of Khost'],
              ['Five years after the Taliban took Kabul, what has changed?', 'Anniversary of the fall of Kabul marked in London'],
              ['Pakistani troops seize Kandahar']):
    r = scan(WEEK + heads, changed=True)
    assert r['theatre_level'] <= 4 and r['l5_event'] is None and not r['l5_gate']['any'], (heads, r['theatre_level'])
print('OK')
