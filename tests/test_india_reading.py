"""India's level comes from events aimed at India: not an essay, not "fewer troops", and one report counts once.
Run: python tests/test_india_reading.py. No network."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asia_signal_matcher as m


def read(*stories):
    """(India's china line, India's pakistan line) for some (headline, outlet) pairs."""
    arts = [{'title': t, 'source': {'name': o}, 'url': 'https://%s.example/%d' % (o.replace(' ', '').lower(), i)} for i, (t, o) in enumerate(stories)]
    lv, rep = m.vector_cooccurrence('india', arts)
    return lv['china_lac'], lv['pakistan_loc'], rep['vectors']


ESSAY = ('Queering the India-Pakistan Border - TheWire.in', 'The Wire')
FEWER = ('Fewer troops at LAC, but Beijing\u2019s Arunachal claim, support to Pakistan cloud India-China thaw\u2014Pentagon - ThePrint', 'The Print')
DAM1 = ('Arunachal claim, Tibet dam, Pak support \u2018undercut\u2019 China\u2019s India outreach: Pentagon report', 'Times of India')
DAM2 = ('China\'s Support to Pakistan and Brahmaputra Dam Project Strain India Ties: US Report', 'dailypioneer.com')

# The live scan of Dec 30 2026, 19:30 UTC
cn, pk, rep = read(ESSAY, FEWER, DAM1, DAM2)
assert (cn, pk) == (2, 0), (cn, pk)
assert rep['china_lac']['outlets'] == 1 and rep['china_lac']['rule'] == 'china_claims', rep['china_lac']
print('ok  the live scan: the essay reads nothing, the Pentagon report is one source at L2')

NOTHING = [
    ESSAY,
    ('Near China border, a famed village in India readies for sleepovers', 'The New Indian Express'),
    ('A Bollywood war film about an India-China clash that cannot even mention \u2018China\u2019', 'The Straits Times'),
    ('Editorial: India\u2019s border roads near China cannot afford further delays', 'Telangana Today'),
    ('India achieves full connectivity on 55 strategic roads along China border', 'Organiser'),
    ('India, China hold high-level talks in Arunachal sector on border management', 'Deccan Herald'),
    ('India and Pakistan hold talks on prisoners', 'Dawn'),
    ('Opinion: what the India-Pakistan border does to families', 'Scroll'),
]
for s in NOTHING:
    assert read(s)[:2] == (0, 0), (s, read(s)[:2])
print('ok  %d headlines with a border and no event read nothing' % len(NOTHING))

EVENTS = [      # (headline, china line, pakistan line)
    ('Pakistan and India summon diplomats over border incident', 0, 2),
    ('BSF kills Pakistani intruder along Punjab border', 0, 2),
    ('Pakistani man shot at India border', 0, 2),
    ('India-Pakistan tensions rise over water', 0, 2),
    ('India closes border crossing with Pakistan', 0, 2),
    ('India-Pakistan talks called off', 0, 2),
    ('India protests China\u2019s new map', 2, 0),
    ('China accuses India of crossing the border', 2, 0),
    ('China renames places in Arunachal', 2, 0),
    ('China deploys troops on Indian border', 2, 0),
    ('Indian Air Force jets scrambled at Pakistan border', 0, 2),
    ('Pakistan-India military confrontation risk could rise amid terrorism, Khawaja Asif warns', 0, 2),
]
for t, c, p in EVENTS:
    assert read((t, 'The Hindu'))[:2] == (c, p), (t, read((t, 'The Hindu'))[:2])
print('ok  %d real events still read L2' % len(EVENTS))

# L3 and higher: two outlets as before
two = lambda t: read((t, 'The Hindu'), (t + ' today', 'Mint'))[:2]
assert two('China deploys more troops along LAC in eastern Ladakh') == (3, 0)
assert two('Chinese and Indian troops clash at LAC in Tawang, soldiers killed') == (4, 0)
assert two('Pakistan warns India of retaliation over water treaty') == (0, 3)
assert two('Pakistan opens fire across Line of Control, ceasefire violation in Poonch') == (0, 4)
assert two('Fewer troops at LAC as China and India pull back') == (0, 0)
assert read(('Pentagon report: China builds up infrastructure and troops along LAC', 'Mint'), ('China adds troops, villages near LAC: Pentagon report', 'NDTV'))[0] == 2
assert read(('Pentagon report: China adds troops along LAC', 'Mint'), ('China deploys troops in eastern Ladakh, India says', 'NDTV'),
            ('Army: Chinese troops at Demchok, standoff', 'The Hindu'))[0] == 3
print('ok  a build-up, a clash, a threat and fire across the line read as before; one report never confirms itself')

# Pakistan's page borrows India's rules for its Kashmir line. It keeps the wider L2 rule, so its reading does not move.
def pak_read(*stories):
    arts = [{'title': t, 'source': {'name': o}, 'url': 'https://x.example/%d' % i} for i, (t, o) in enumerate(stories)]
    return m.vector_cooccurrence('pakistan', arts)[0]


assert pak_read(('India and Pakistan hold talks at the border', 'Dawn'))['kashmir'] == 2
assert pak_read(('Opinion: India-Pakistan tensions', 'Dawn'))['kashmir'] == 2
print('ok  only India\u2019s reading changes')
