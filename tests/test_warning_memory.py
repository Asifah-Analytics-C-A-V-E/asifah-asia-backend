"""A scan remembers for seven days which outlets carried a leader's warning (warning_memory.py). Headlines and times are those of Jan 1 2027."""
import io
import json
import os
import sys
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import asia_signal_matcher as m
import level_reasons as lr
import warning_memory as w

KEY = 'rhetoric:%s:leader_warnings'


class Store:
    """A Redis of our own, with a clock: later(6) makes everything in it six hours older."""

    def __init__(self, tracker='india'):
        self.tracker, self.data, self.down, self.sets = tracker, {}, False, 0
        w._last.clear()

    def get(self, key):
        return None if self.down else json.loads(self.data[key]) if key in self.data else None

    def set(self, key, value, ttl=None):
        self.sets += 1
        assert ttl == 30 * 86400 and not self.down
        self.data[key] = json.dumps(value)
        return True

    def later(self, hours):
        rec = json.loads(self.data[KEY % self.tracker])
        for r in rec['stories']:
            r['when'] = (w._time(r['when']) - timedelta(hours=hours)).isoformat()
        self.data[KEY % self.tracker] = json.dumps(rec)
        return self

    def scan(self, *stories):
        """Each story: (headline, outlet, hours ago), from Google News, or with a fourth part: the outlet's own link."""
        now = datetime.now(timezone.utc)
        arts = [{'title': s[0] + ' - ' + s[1], 'source': {'name': 'GoogleNews: Pakistan on India'}, 'url': s[3] if len(s) > 3 else 'https://news.google.com/rss/articles/CBM%d' % i,
                 'publishedAt': (now - timedelta(hours=s[2])).strftime('%a, %d %b %Y %H:%M:%S GMT')} for i, s in enumerate(stories)]
        self.report = m.vector_cooccurrence(self.tracker, arts, store=(self.get, self.set))[1]['vectors']['kashmir' if self.tracker == 'pakistan' else 'pakistan_loc']
        return self.report['level']


def asif(h):
    return ('Asif warns of confrontation with India', 'The Express Tribune', h)


def dunya(h):
    return ('Khawaja Asif warns of possible confrontation with India amid rising terrorism', 'Dunya News', h)


def spokesman(h):
    return ('DG ISPR warns India against another military confrontation', 'Daily Times', h)


def hum(h):
    return ("Pakistan warns India of 'far-reaching consequences' in case of another military escalation", 'HUM News English', h)


# The day itself. 11:04 AM: two outlets for the minister, one for the spokesman. 1:43 PM: the other way round.
for tracker in ('india', 'pakistan'):
    s = Store(tracker)
    assert s.scan(dunya(128.7), asif(112.9), spokesman(6.2)) == 2
    assert s.later(2.6).scan(asif(115.6), spokesman(8.8), hum(10.5)) == 3
    assert any('kept from an earlier scan' in x and 'Khawaja Asif' in x for x in m.LAST_STORIES['kashmir' if tracker == 'pakistan' else 'pakistan_loc'])
    titles = ' '.join(e['title'] for e in s.report['examples'])
    assert 'Asif' in titles and 'ISPR' in titles
    # The minister's warning is over seven days after its FIRST story (36.7 hours on). The second outlet's story is newer, and that changes nothing.
    assert s.later(36).scan(asif(151.6), spokesman(44.8), hum(46.5)) == 3
    assert s.later(1).scan(asif(152.6), spokesman(45.8), hum(47.5)) == 2
    assert Store(tracker).scan(asif(115.6), spokesman(8.8), hum(10.5)) == 2         # the same scan without a memory
print('ok  Jan 1 2027: L2 at 11:04 AM, L3 at 1:43 PM, and L2 again seven days after the first story of the minister\u2019s warning')

# A scan that finds none of the stories: L3 stays for the seven days, and ends by itself.
s = Store()
assert s.scan(dunya(40), asif(32), spokesman(6), hum(7)) == 3
assert s.later(24).scan() == 3 and s.later(100).scan() == 3                          # 164 hours after the first story
assert s.later(25).scan() == 2                                                       # 189 hours: the minister's warning is over
assert s.later(24).scan() == 0                                                       # and now the spokesman's
print('ok  an empty scan keeps what was confirmed, and no warning lives longer than seven days')

# AN OLD STORY WITH A NEW DATE KEEPS NO LEVEL UP.
s = Store()
assert s.scan(dunya(150), asif(140), spokesman(6), hum(7)) == 3
#   1. Google News gives the same two stories a new date: they keep their first one.
assert s.later(24).scan(dunya(1), asif(2), spokesman(30), hum(31)) == 2
#   2. A copy by another outlet, late in the seven days, belongs to no warning that two outlets carried in those two days.
s = Store()
assert s.scan(dunya(150), asif(140), spokesman(6), hum(7)) == 3
assert s.later(12).scan(('Khawaja Asif warns India of war', 'Old Copy Daily', 3)) == 3      # 162 hours: still inside
assert s.later(12).scan(('Khawaja Asif warns India of war', 'Old Copy Daily', 15)) == 2     # 174 hours: over, and the copy is alone
#   3. Two re-dated stories on different days do not add up through the memory.
s = Store()
assert s.scan(dunya(40), asif(32), ('Munir warns India of painful consequences', 'Copy One', 5)) == 2
assert s.later(72).scan(('Field Marshal Munir warns India against any misadventure', 'Copy Two', 5)) == 2
#   4. A copy inside the first 48 hours does not start the seven days again.
s = Store()
assert s.scan(dunya(100), asif(90), ('Khawaja Asif warns India of war', 'Old Copy Daily', 60), spokesman(6), hum(7)) == 3
assert s.later(69).scan(asif(159), spokesman(75), hum(76), ('Khawaja Asif warns India of war', 'Old Copy Daily', 129)) == 2
#   5. Twelve real headlines from 2025 and 2026, with today's date, beside a minister whose warning is confirmed and a spokesman in one outlet.
src = open(os.path.join(ROOT, 'tests', 'test_kashmir_words.py'), encoding='utf-8').read()
RE_DATED = eval(src[src.index('RE_DATED = ') + 11:src.index('TODAYS = ')])
assert len(RE_DATED) == 12
for old in RE_DATED:
    s = Store()
    assert s.scan(dunya(40), asif(32), spokesman(6)) == 2
    assert s.later(6).scan((old, 'Some Outlet', 1)) == 2, old
print('ok  an old story with a new date keeps no level up: five ways tried')

# A new warning by the same leader, in two outlets, is a new warning with seven days of its own.
s = Store()
assert s.scan(dunya(150), asif(140), spokesman(6), hum(7)) == 3
assert s.later(24).scan(('Asif warns India of a decisive response', 'Dawn', 3), ('Khawaja Asif threatens India with war', 'Geo', 4)) == 3
# The outlet's own date stands: the same headline again, weeks later, on its own site, is new.
s = Store()
OWN = ('Pakistan army chief warns India', 'Dawn', 5, 'https://www.dawn.com/news/2')
assert s.scan(OWN) == 2 and s.later(400).scan(OWN) == 2 and s.later(400).scan(OWN[:3]) == 0
print('ok  a new warning counts from its own first story')

# Nothing but a leader's warning is kept, and the kept headlines are read with today's rule.
s = Store()
assert s.scan(('Two militants killed in Kupwara encounter', 'NDTV', 3), ('Encounter breaks out in Kulgam, two militants killed', 'ANI', 3), asif(5)) == 3
assert [r['title'] for r in json.loads(s.data[KEY % 'india'])['stories']] == [asif(0)[0]]
assert s.later(6).scan() == 2
rec = json.loads(s.data[KEY % 'india'])
rec['stories'] += [dict(rec['stories'][0], title='Sajeeb Wazed Reportedly Warns India of Second Pakistan on Eastern Border', outlet='organiser'), {'title': None}, 'x', {'title': 'a', 'when': 'never'}]
s.data[KEY % 'india'] = json.dumps(rec)
assert s.scan() == 2 and len(json.loads(s.data[KEY % 'india'])['stories']) <= 2
print('ok  only warnings are kept, and a changed rule reads them anew')

# No Redis, a broken Redis, and a read that fails: the scan reads its own stories, and a failed read wipes nothing.
one = [asif(32), dunya(40), spokesman(6)]
s = Store()
assert s.scan(*one) == 2
s.down = True
with redirect_stdout(io.StringIO()):
    assert s.scan(hum(7)) == 3                                                       # this process still has its copy


def broken(*a):
    raise OSError('down')


arts = [{'title': h + ' - ' + o, 'url': 'https://news.google.com/rss/articles/CBM1', 'publishedAt': datetime.now(timezone.utc).isoformat()} for h, o, _ in one]
w._last.clear()
with redirect_stdout(io.StringIO()):
    assert m.vector_cooccurrence('india', arts, store=(broken, broken))[0]['pakistan_loc'] == 2
assert m.vector_cooccurrence('india', arts)[0]['pakistan_loc'] == 2
print('ok  without Redis the scan reads as before')

# One GET and one SET, a small record, and a sentence that names both leaders.
s = Store()
s.scan(dunya(128.7), asif(112.9), spokesman(6.2))
assert s.sets == 1 and len(s.data[KEY % 'india']) < 2000
s.scan(spokesman(6.2), hum(8))
raw = {'theatre_level': 3, 'actors': {'adversary_crossreads': {'level': 3}}, 'cooccurrence': {'vectors': {'pakistan_loc': s.report}}}
got = lr.build('india', raw, 3, 'India')
assert got['reason'].startswith('Two or more leaders in Pakistan warned India this week') and got['pressure_type'] == 'diplomatic', got
for f in ('rhetoric_tracker_india.py', 'rhetoric_tracker_pakistan.py'):
    assert 'store=(_redis_get, _redis_set)' in open(os.path.join(ROOT, f), encoding='utf-8').read(), f
print('ok  ' + got['text'])
