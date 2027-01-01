"""
warning_memory.py -- Asifah Analytics
v1.0.0 -- 1 January 2027

WHICH OUTLETS CARRIED A LEADER'S WARNING, FOR THE SEVEN DAYS THAT THE WARNING COUNTS (India and Pakistan).

The rule: a leader's warning counts for seven days, and L3 needs two leaders, with two outlets each. But a scan sees
only what the news searches return at that moment. On Jan 1 2027 the 11:04 scan had two outlets for the warning by
Pakistan's defense minister and one for the army spokesman. The 13:43 scan had it the other way round. Neither read L3.
So the stories of these warnings are now kept, and the next scan reads them again beside its own.

WHAT KEEPS AN OLD STORY FROM HOLDING A LEVEL UP
  * The stories of one leader within 48 hours are ONE warning. Its outlets count until seven days after its FIRST story.
    A copy that comes later does not start the seven days again.
  * A kept outlet completes a leader only together with another outlet of the same warning. Two single stories from
    different days do not add up through this memory.
  * The same headline from the same outlet keeps its first date, when Google News gives it a new one. A date from the
    outlet's own site stands.
  * A headline that names nobody keeps the leader it was matched with on the first day. A later story about another leader
    does not take it away.
  * Each scan reads the kept headlines again with the rule of that day. When the rule changes, so does what they say.

The record holds only the headline, the outlet, the link and the date. One Redis GET and one SET per scan, no fetch, no AI
call. Without a record, or on any error, the scan reads its own stories only, as before.
"""

import re
from datetime import datetime, timedelta, timezone

__version__ = '1.0.0'

COUNTS_DAYS = 7                 # a warning counts this long after its first story
ONE_WARNING_HOURS = 48          # stories of one leader within this time are one warning
KEEP_DAYS = 30                  # longer than it counts, so that an old story with a new date is known again
MAX_STORIES = 150

_last = {}                      # {tracker: stories}: this process's copy, for a read that fails


def _key(tracker):
    return 'rhetoric:%s:leader_warnings' % tracker


def _id(head, outlet):
    return re.sub(r"[\W_]+", ' ', str(head).lower()).strip()[:160] + '|' + str(outlet or '').lower()


def _time(text):
    try:
        d = datetime.fromisoformat(str(text))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


class Memory:
    """The kept stories of one tracker. store is (get, set) from the tracker, or None."""

    def __init__(self, tracker, store=None, now=None):
        self.tracker, self.store, self.now = tracker, store, now or datetime.now(timezone.utc)
        self.kept = {}
        if not store:
            return
        try:
            rows = store[0](_key(tracker))
            rows = rows.get('stories') if isinstance(rows, dict) else None
            for r in rows if isinstance(rows, list) else _last.get(tracker) or []:
                when = _time(r.get('when')) if isinstance(r, dict) else None
                if when and r.get('title') and self.now - when <= timedelta(days=KEEP_DAYS):
                    self.kept[_id(r['title'], r.get('outlet'))] = dict(r)
        except Exception as e:
            print('[Warning memory] %s: read failed (%s)' % (tracker, str(e)[:80]))

    def first_date(self, head, outlet, when, own_date=False):
        """The first date of this outlet's headline, when Google News now gives a later one. An outlet's own date stands."""
        if own_date:
            return when
        r = self.kept.get(_id(head, outlet))
        old = _time(r['when']) if r else None
        return min(old, when) if old and when else old or when

    def missing(self, seen):
        """The kept stories that this scan did not find, as articles. seen: {(headline, outlet)}."""
        ids = {_id(h, o) for h, o in seen}
        return [{'title': '%s - %s' % (r['title'], r['outlet']), 'url': r.get('url') or '', 'publishedAt': r['when'], 'source': {'name': r.get('source') or r['outlet']},
                 'kept': True, 'own_date': bool(r.get('own_date'))} for i, r in self.kept.items() if i not in ids]

    def leader(self, head, outlet):
        """Whose warning a headline without a name told, when an earlier scan found that out."""
        return (self.kept.get(_id(head, outlet)) or {}).get('who') or ''

    def keep(self, stories, leaders=()):
        """Save this scan's stories beside the old ones. stories: [{'title', 'outlet', 'url', 'source', 'when', 'own_date'}].
        leaders: [(headline, outlet, leader)] of the headlines without a name."""
        if not self.store:
            return
        try:
            for s in stories:
                when = self.first_date(s['title'], s['outlet'], s['when'], s.get('own_date'))
                if when and when <= self.now + timedelta(days=1):
                    self.kept[_id(s['title'], s['outlet'])] = dict(s, title=str(s['title'])[:300], when=when.isoformat())
            for head, outlet, who in leaders:
                if _id(head, outlet) in self.kept:
                    self.kept[_id(head, outlet)]['who'] = who
            rows = sorted(self.kept.values(), key=lambda r: r['when'], reverse=True)[:MAX_STORIES]
            _last[self.tracker] = rows
            self.store[1](_key(self.tracker), {'version': __version__, 'stories': rows}, KEEP_DAYS * 86400)
        except Exception as e:
            print('[Warning memory] %s: write failed (%s)' % (self.tracker, str(e)[:80]))


def outlets(stories, now=None):
    """The outlets that count for one leader. stories: [(when or None, outlet, kept)].
    Two outlets in this scan count as before, unless their warning is over. Otherwise the kept stories help, and then both
    outlets have to belong to one warning."""
    now = now or datetime.now(timezone.utc)
    warnings = []                                   # [(first story, [(outlet, kept), ...])]
    for when, outlet, kept in sorted((s for s in stories if s[0]), key=lambda s: s[0]):
        if not warnings or when - warnings[-1][0] > timedelta(hours=ONE_WARNING_HOURS):
            warnings.append((when, []))
        warnings[-1][1].append((outlet, kept))
    live = [rows for first, rows in warnings if now - first <= timedelta(days=COUNTS_DAYS)]
    here = {o for rows in live for o, kept in rows if not kept} | {o for when, o, kept in stories if not when and not kept}
    if len(here) >= 2:
        return here
    return max([{o for o, _ in rows} for rows in live], key=len, default=set()) or here
