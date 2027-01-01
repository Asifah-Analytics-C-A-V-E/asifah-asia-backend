"""
taiwan_watch.py -- Asifah Analytics -- Asia backend
v1.0.1 -- 1 January 2027 (a video of a new vehicle is no drill; a ship count below the usual range is not called within it)
v1.0.0 -- 31 December 2026

THREE LINES AND A LIST OF SIGNS FOR TAIWAN. NOTHING HERE MOVES A LEVEL.

Built after the US strike on Havana (Dec 28 2026), on Rachel's words of Dec 31: "an attack is
very unlikely but NOT IMPOSSIBLE - so let's watch the signs".

  Line 1  Beijing on Cuba and Taiwan   Chinese officials who name both in one statement
  Line 2  Words against posture        what Beijing says, beside the daily count of aircraft and ships
  Line 3  US backing for Taiwan        stronger, weaker or both this week

  Signs   seven things that open sources can show before an attack or a blockade, and a plain
          list of what they cannot show.

THE COUNTS
  Taiwan's defense ministry reports every morning what it saw in the 24 hours to 6 AM. Its report
  pages ask robots to stay out, so this file does not read them. It reads the count from headlines
  that repeat it ("Taiwan tracks 5 Chinese military aircraft, 6 ships"), and keeps one number a day.
  taiwan_counts.json holds the daily record from Sep 17 2020 to Dec 31 2026. "Normal" is the past
  365 days, worked out again at each scan, so it does not go stale.

WHY 45 AIRCRAFT IN ONE DAY (tested on the record, Sep 15 2022 to Dec 31 2026)
  "Twice the normal week" was the first idea. It fired 17 times, 8 of them in ordinary weeks of
  2026, and missed two of the seven large events (May 2024, April 2025). A day with 45 or more
  aircraft catches all seven and fired once in 2026.

RULES
  - A sign or a line needs two outlets. One outlet shows as one report.
  - Questions, opinion, what-ifs, drills and look-backs are not signs.
  - No reading is shown as no reading, never as calm.
  - Its searches run after the level is set, and their articles never reach the level's list.
"""

import json
import os
import re
from datetime import datetime, timedelta, timezone

import asia_signal_matcher as _ASM
import beijing_reads as _BR

VERSION = '1.0.1'
LATEST_KEY = 'taiwan_watch:latest'
COUNTS_KEY = 'taiwan_watch:counts'
BIG_DAY = 45
TAIPEI = timezone(timedelta(hours=8))
WINDOW_DAYS = 7

SEARCHES = [
    ('Taiwan tracks OR detects Chinese military aircraft naval ships', 40),
    ('China Cuba Taiwan foreign ministry OR military OR "Global Times"', 20),
    ('Trump Taiwan "part of China" OR arms OR "Taiwan Strait"', 30),
    ('China Taiwan reservists OR "field hospital" OR ferries OR "landing craft" OR "no-fly zone" OR "no-sail zone"', 25),
    ('Taiwan cyberattack power grid OR banks OR telecom OR broadcaster', 20),
]


# ── Headlines ────────────────────────────────────────────────────────────
def _rx(p):
    return re.compile(p, re.I)


_CHINA = r"(?:china|china's|chinese|beijing|beijing's|pla|people's liberation army)"
# A statement about something that may happen, is practiced, or happened long ago is not a sign.
_NOT_NOW = _rx(r"\b(?:could|would|might|may|if|scenarios?|wargam\w*|war games?|simulat\w*|rehears\w*|hypothetical|analysts?|experts?|think tank|opinion|"
               r"study|explained|explainer|how|why|what|anniversary|years? ago|ability|able to|ready to|years?|"
               r"stock\w*|shares)\b|\?")
_DRILL = _rx(r"\b(?:drills?|exercises?|practi[cs]\w+|tests?|tested|testing|trains?|training)\b")
_DENIED = _rx(r"\b(?:no signs?|no evidence|denies|denied|not seen|fake|false|rumou?rs?|debunk\w*)\b")


def _old_year(head, now):
    years = [int(y) for y in re.findall(r'\b(20[12]\d)\b', head)]
    return bool(years) and max(years) < now.year and (now - datetime(max(years) + 1, 1, 1, tzinfo=timezone.utc)).days > 45


def _plain_head(a):
    return re.sub(r'\s+', ' ', _ASM.headline_of(a).replace('\u2019', "'").replace('\u2018', "'")).strip()


def _published(a):
    try:
        import recency_gate
        when = recency_gate.parse_published(a.get('publishedAt') or a.get('published'))
        return when if when is None or when.tzinfo else when.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _this_week(articles, now):
    out = []
    for a in articles or []:
        when = _published(a)
        if when and timedelta(hours=-3) <= now - when <= timedelta(days=WINDOW_DAYS):
            out.append((a, _plain_head(a), when))
    return out


def _hits(rows, rx, now, allow_drill=False, block=None):
    """{outlet: (headline, article, when)}: the newest headline of each outlet that says it as a fact."""
    out = {}
    for a, head, when in rows:
        if not rx.search(head) or _NOT_NOW.search(head) or _DENIED.search(head) or _old_year(head, now):
            continue
        if (not allow_drill and _DRILL.search(head)) or (block and block.search(head)):
            continue
        o = _ASM.outlet_of(a)
        if o not in out or when > out[o][2]:
            out[o] = (head, a, when)
    return out


def _headlines(hits, n=2):
    rows = sorted(hits.items(), key=lambda kv: kv[1][2], reverse=True)[:n]
    return [{'title': h[:150], 'outlet': _outlet_name(a, o), 'url': str(a.get('url') or ''),
             'date': w.astimezone(timezone.utc).strftime('%Y-%m-%d')} for o, (h, a, w) in rows]


def _outlet_name(a, fallback):
    t = str(a.get('title') or '')
    if ' - ' in t:
        tail = t.rsplit(' - ', 1)[1].strip()
        if 0 < len(tail) <= 60:
            return tail
    return fallback


# ── The daily count ──────────────────────────────────────────────────────
_WORDS = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen '
                                     'sixteen seventeen eighteen nineteen twenty'.split())}
_WORDS['no'] = 0
_N = r"(\d{1,3}|" + '|'.join(_WORDS) + r")"
_ADJ = r"(?:\s+(?:chinese|china's|pla|plan|people's liberation army|military|navy|naval|coast guard|official|government|warplanes?|more))*"
_AIR = _rx(r"\b" + _N + _ADJ + r"\s+(?:aircraft|planes?|warplanes?|jets?|sorties)\b")
_SHIP = _rx(r"\b" + _N + _ADJ + r"\s+(?:vessels?|ships?|warships?)\b")
_OFFICIAL = _rx(r"\b" + _N + r"\s+(?:official|government)\s+(?:vessels?|ships?)\b")
_REPORT = _rx(r"\btaiwan(?:'s|ese)?\b.{0,40}\b(?:tracks?|tracked|detects?|detected|records?|recorded|reports?|reported|spots?|observes?|observed|sees|monitors?|says it detected)\b")
# "23 aircraft in a joint patrol" is a report within the day, not the morning count.
_WITHIN_DAY = _rx(r"\b(?:joint combat|combat readiness|joint patrol|median line|cross(?:ed|es|ing)?|near japan|carrier)\b|\b(?:this|past|last|in a|per) (?:week|month|year)|\b(?:november|december|january|february|march|april|may|june|july|august|september|october)\b.*\btotal")


def _num(s):
    s = s.lower()
    return int(s) if s.isdigit() else _WORDS[s]


def read_count(head):
    """(aircraft, navy ships, official ships) from one headline, or None. Official ships are None when not named."""
    if not _REPORT.search(head) or _WITHIN_DAY.search(head) or _NOT_NOW.search(head):
        return None
    off = _OFFICIAL.search(head)
    rest = head[:off.start()] + ' ' + head[off.end():] if off else head
    air, ship = _AIR.search(rest), _SHIP.search(rest)
    if not ship:
        return None                     # the morning report always counts ships
    return (_num(air.group(1)) if air else 0, _num(ship.group(1)), _num(off.group(1)) if off else None)


def read_counts(rows):
    """{date: [aircraft, navy, official]} from this scan's headlines. The value most outlets carry wins."""
    votes = {}
    for a, head, when in rows:
        c = read_count(head)
        if c:
            day = when.astimezone(TAIPEI).strftime('%Y-%m-%d')
            votes.setdefault(day, {}).setdefault(_ASM.outlet_of(a), c)
    out = {}
    for day, by in votes.items():
        named = [c[0] for c in by.values()]
        air = max(set(named), key=lambda v: (named.count(v), v))
        ships = [c for c in by.values() if c[0] == air]
        off = [c[2] for c in ships if c[2] is not None]
        # Some outlets add the official ships to the navy's. With both in hand, take the split.
        split = [c for c in ships if c[2] is not None]
        out[day] = [air, (split or ships)[0][1], off[0] if off else None]
    return out


def _record():
    """{date: [aircraft, navy or None, official or None]} from taiwan_counts.json."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'taiwan_counts.json')
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    out = {}
    for i, k in enumerate(('aircraft', 'navy', 'official')):
        day = datetime.strptime(d[k]['start'], '%Y-%m-%d')
        for v in d[k]['values']:
            out.setdefault(day.strftime('%Y-%m-%d'), [None, None, None])[i] = v
            day += timedelta(days=1)
    return out


def _weeks(counts, end, i, days=365):
    """The totals of every complete week in the `days` before `end`."""
    out = []
    vals = [counts.get((end - timedelta(days=n)).strftime('%Y-%m-%d'), [None] * 3)[i] for n in range(days)]
    for n in range(len(vals) - 6):
        w = vals[n:n + 7]
        if None not in w:
            out.append(sum(w))
    return sorted(out)


def _at(sorted_vals, share):
    return sorted_vals[min(len(sorted_vals) - 1, int(share * len(sorted_vals)))]


def posture(counts, now):
    """The last seven days beside the past year. None when under five of the seven days are in hand."""
    today = now.astimezone(TAIPEI)
    last = [today - timedelta(days=n) for n in range(8)]
    if today.strftime('%Y-%m-%d') in counts:
        last = last[:7]
    else:
        last = last[1:]                 # this morning's report is not out, or no outlet has carried it yet
    rows = [(d, counts[d.strftime('%Y-%m-%d')]) for d in last if d.strftime('%Y-%m-%d') in counts]
    if len(rows) < 5:
        return None
    before = last[-1] - timedelta(days=1)
    out = {'days_read': len(rows), 'from': last[-1].strftime('%Y-%m-%d'), 'to': rows[0][0].strftime('%Y-%m-%d'),
           'latest': {'date': rows[0][0].strftime('%Y-%m-%d'), 'aircraft': rows[0][1][0], 'navy': rows[0][1][1], 'official': rows[0][1][2]}}
    for i, k in enumerate(('aircraft', 'navy', 'official')):
        got = [r[1][i] for r in rows if r[1][i] is not None]
        year = _weeks(counts, before, i)
        if len(got) < 5 or len(year) < 100:
            out[k] = None
            continue
        week = round(sum(got) * 7 / len(got))
        lo, mid, hi = _at(year, .05), _at(year, .5), _at(year, .95)
        out[k] = {'week': week, 'typical': mid, 'low': lo, 'high': hi, 'above': week > hi,
                  'lower_than': round(100 * sum(1 for w in year if w > week) / len(year))}
    peak = max(rows, key=lambda r: r[1][0] or 0)
    out['peak'] = {'date': peak[0].strftime('%Y-%m-%d'), 'aircraft': peak[1][0] or 0}
    out['big_day'] = out['peak']['aircraft'] >= BIG_DAY
    out['high'] = bool(out['big_day'] or any((out[k] or {}).get('above') for k in ('aircraft', 'navy', 'official')))
    return out


def _day(iso):
    d = datetime.strptime(iso, '%Y-%m-%d')
    return '%s %d' % (d.strftime('%b'), d.day)


def _count_say(p):
    if not p:
        return "No reading of the daily count this week. That is missing data, not calm."
    a = p['aircraft']
    n = 'about %d' % a['week'] if p['days_read'] < 7 else str(a['week'])
    say = ("Taiwan reported %s Chinese military aircraft in the week to %s. A typical week in the past year had %d, and nine weeks in ten had %d to %d."
           % (n, _day(p['to']), a['typical'], a['low'], a['high']))
    if p['big_day']:
        say += ' One report had %d, on %s. A day with %d or more has marked every large event since late 2022.' % (
            p['peak']['aircraft'], _day(p['peak']['date']), BIG_DAY)
    return say


# ── Line 1: Beijing on Cuba and Taiwan ───────────────────────────────────
_CUBA = _rx(r"\b(?:cuba|cuban|havana)\b|古巴")
_TAIWAN = _rx(r"\b(?:taiwan|taiwanese|taipei)\b|台湾|台灣")
_OFFICIAL_VOICE = _rx(r"\b(?:xi jinping|wang yi|foreign ministry|defen[cs]e ministry|taiwan affairs office|mao ning|lin jian|guo jiakun|fu cong|"
                      r"beijing (?:says|warns|vows|tells|accuses|condemns|cites)|china (?:says|warns|vows|tells|accuses|condemns|cites)|china's (?:military|envoy|ambassador|spokes\w+)|pla (?:says|warns))\b"
                      r"|外交部|国防部|國防部|国台办|國台辦|王毅|习近平|習近平")
_STATE_MEDIA = ('global times', 'xinhua', 'china daily', 'cgtn', "people's daily", 'cctv', 'china military', '环球时报', '新华')


def _state_media(a, head):
    o = _ASM.outlet_of(a)
    return any(s in o for s in _STATE_MEDIA) or bool(re.search(r"\b(?:global times|xinhua|china daily|people's daily)\b", head, re.I))


def line_cuba(rows, now):
    officials, media = {}, {}
    for a, head, when in rows:
        if not (_CUBA.search(head) and _TAIWAN.search(head)) or _DENIED.search(head) or '?' in head or _old_year(head, now):
            continue
        if re.search(r"\b(?:analysts?|experts?|scholars?|opinion|could|might|may|if|why|how|what)\b", head, re.I):
            continue
        if _OFFICIAL_VOICE.search(head):
            officials[_ASM.outlet_of(a)] = (head, a, when)
        elif _state_media(a, head):
            media[_ASM.outlet_of(a)] = (head, a, when)
    if len(officials) >= 2:
        state, label = 'lit', 'Tied by officials'
        say = 'Chinese officials named Cuba and Taiwan in one statement this week. Read the words: the question is whether they use the US strike to justify force.'
    elif officials or media:
        state, label = 'part', 'Early sign'
        say = ('One outlet reports that a Chinese official named both in one statement. One outlet is not enough to light this line.' if officials else
               'Chinese state media named Cuba and Taiwan together this week. No official did.')
    else:
        state, label = 'quiet', 'Kept apart'
        say = 'No headline this week shows a Chinese official who names Cuba and Taiwan in one statement. Beijing keeps the two apart.'
    return {'id': 'cuba_and_taiwan', 'name': 'Beijing on Cuba and Taiwan', 'state': state, 'label': label, 'say': say,
            'region': 'Beijing would be building a legal case for force. Japan and the Philippines would be the next to hear it.',
            'world': 'One US strike would then serve as the excuse of another power.',
            'headlines': _headlines(officials or media)}


# ── Line 2: words against posture ────────────────────────────────────────
def line_posture(china_fp, p):
    levels = [int((china_fp or {}).get(k) or 0) for k in ('xi_level', 'mfa_level', 'tao_level')]
    words = max(levels) if china_fp else None
    count = _count_say(p)
    if words is None or not p:
        return {'id': 'words_and_posture', 'name': 'Words against posture', 'state': 'unread', 'label': 'No full reading',
                'say': count if not p else "Beijing's words were not read this time. " + count, 'region': _P_REGION, 'world': _P_WORLD, 'headlines': []}
    up, high = words >= 3, p['high']
    if up and high:
        state, label, lead = 'lit', 'Both are up', "Beijing's words and its forces are up together."
    elif high:
        state, label, lead = 'part', 'Forces up, words usual', "China's forces near Taiwan are above normal, and its words are not."
    elif up:
        state, label, lead = 'part', 'Words up, forces not', "Beijing's words are sharp, and its forces near Taiwan are not above normal."
    else:
        state, label, lead = 'quiet', 'Both usual', "Beijing's words and its forces near Taiwan are both at their usual level."
    ships = [k for k in ('navy', 'official') if (p.get(k) or {}).get('above')]
    if ships:
        lead += ' ' + ' '.join({'navy': 'Navy ships are above their range of the past year.',
                                'official': 'Coast guard and other official ships are above their range of the past year.'}[k] for k in ships)
    return {'id': 'words_and_posture', 'name': 'Words against posture', 'state': state, 'label': label, 'say': lead + ' ' + count,
            'region': _P_REGION, 'world': _P_WORLD, 'headlines': []}


_P_REGION = 'Ships and flights near Taiwan would change their routes.'
_P_WORLD = 'Chip supply and shipping costs would react first.'

# ── Line 3: US backing for Taiwan ────────────────────────────────────────
_US = r"(?:trump|us|u\.s\.|washington|white house|state department|pentagon|congress|senate|house|rubio|hegseth)"
_WEAKER = _rx(r"\b(?:trump|white house)\b.{0,60}\btaiwan\b.{0,40}\bpart of china\b"
              r"|\b" + _US + r"(?:'s)?\W.{0,50}\b(?:delay\w*|freez\w+|froze|frozen|halts?|halted|paus\w+|withh\w+|shelv\w+|holds? up|on hold|blocks?)\b.{0,40}\btaiwan\b.{0,20}\b(?:arms|weapons|sales?|package)\b"
              r"|\b" + _US + r"(?:'s)?\W.{0,50}\b(?:delay\w*|freez\w+|halts?|paus\w+|withh\w+|shelv\w+)\b.{0,40}\b(?:arms|weapons)\b.{0,30}\btaiwan\b"
              r"|\btaiwan's (?:frozen|delayed|stalled)\b.{0,30}\barms\b|\btaiwan\b.{0,40}\bbargaining chip\b"
              r"|\btrump\b.{0,40}\b(?:won't|will not|refuses to|declines to)\b.{0,30}\bdefend taiwan\b|\btrump\b.{0,30}\bopposes? taiwan(?:'s|ese)? independence\b")
_STRONGER = _rx(r"\b" + _US + r"(?:'s)?\W.{0,20}\b(?:signs?|signed|approves?|approved|clears?|cleared|passes|passed|backs?)\b.{0,60}\b(?:taiwan)\b.{0,40}\b(?:arms|weapons|sales?|package|defen[cs]e|act|bill|law)\b"
                r"|\b" + _US + r"(?:'s)?\W.{0,20}\b(?:signs?|signed|approves?|approved|clears?|cleared|passes|passed)\b.{0,60}\b(?:arms|weapons|missiles?|defen[cs]e)\b.{0,40}\btaiwan\b"
                r"|\b(?:us|u\.s\.|american)\b.{0,30}\b(?:warships?|destroyers?|navy|ships?|aircraft|plane)\b.{0,30}\b(?:transits?|transited|sails?|sailed|flies|flew|passes)\b.{0,30}\btaiwan strait\b"
                r"|\btrump\b.{0,30}\bwill defend taiwan\b|\b" + _US + r"\W.{0,30}\breaffirms?\b.{0,40}\btaiwan\b")
_NOT_US_ACT = _rx(r"\b(?:urges?|calls? on|asks?|despite|raises? questions?|hopes?|wants)\b")

_ASKED = _rx(r"\b(?:urges?|urged|calls? on|asks?|asked|demands?|demanded|tells?|told|warns?|warned|presses|pressed) (?:the )?(?:us|u\.s\.|washington|trump)\b")


def line_us(rows, now):
    weak, strong = {}, {}
    for a, head, when in rows:
        if '?' in head or _old_year(head, now) or _DENIED.search(head) or re.search(r"\b(?:could|might|may|if|analysts?|opinion)\b", head, re.I):
            continue
        asked = _ASKED.search(head)         # "China urges US to halt arms sales" is China's act
        if _WEAKER.search(head) and not asked:
            weak[_ASM.outlet_of(a)] = (head, a, when)
        elif _STRONGER.search(head) and not _NOT_US_ACT.search(head):
            strong[_ASM.outlet_of(a)] = (head, a, when)
    w, s = len(weak) >= 2, len(strong) >= 2
    if w and s:
        state, label, say = 'part', 'Mixed', 'US words or acts this week weakened the backing for Taiwan, and others strengthened it.'
    elif w:
        state, label, say = 'lit', 'Weaker', 'US words or acts this week weakened the backing for Taiwan.'
    elif s:
        state, label, say = 'good', 'Stronger', 'US words or acts this week strengthened the backing for Taiwan.'
    else:
        state, label, say = 'quiet', 'No clear change', 'No US word or act that two outlets report changed the backing for Taiwan this week.'
    heads = (_headlines(weak, 1) + _headlines(strong, 1)) if w and s else _headlines(weak) if w else _headlines(strong) if s else []
    return {'id': 'us_backing', 'name': 'US backing for Taiwan', 'state': state, 'label': label, 'say': say,
            'region': 'If it weakens, Beijing may think that force would cost less. Japan and South Korea would doubt their own US promises.',
            'world': 'Other powers would test other borders.', 'headlines': heads}


# ── The signs ────────────────────────────────────────────────────────────
_S_WORDS = _rx(r"^(?!.*\b(?:rejects?|rejected|ignores?|us|u\.s\.|trump|washington) (?:\w+ )?(?:ultimatum|deadline))(?=.*\b(?:taiwan|taipei|taiwanese|reunif\w+|unif\w+|war)\b).*"
               r"\b(?:xi jinping|xi|beijing|china|pla)\b.{0,50}\b(?:ultimatum|deadline (?:for|on|to) (?:taiwan|taipei|reunif\w+|unif\w+)|orders? (?:the )?(?:military|army|troops|pla|nation|country) to (?:prepare|get ready) for war|general mobili[sz]ation|declares? war on taiwan)\b")
_S_SHIPS = _rx(r"^(?=.*\b(?:taiwan|taipei|fujian|strait|ports?|coast\w*|zhejiang|xiamen|east sea)\b)(?!.*\b(?:india\w*|ladakh|lac|bhutan|nepal|myanmar|flood\w*|typhoon|philippine\w*|holiday|festival)\b).*\b" + _CHINA + r"\b.{0,60}\b(?:mass(?:es|ed|ing)?|gathers?|gathered|gathering|assembl\w+|amass\w*|requisition\w*|build(?:s|ing)?[- ]?up|commandeer\w*)\b.{0,60}\b(?:ferr(?:y|ies)|landing (?:craft|ships?|barges?)|amphibious|barges?|troops|invasion fleet|transport ships?|civilian ships?)\b"
                 r"|^(?=.*\b(?:fujian|china|china's|chinese)\b)(?=.*\btaiwan\b).*\b(?:ferr(?:y|ies)|landing (?:craft|ships?|barges?)|amphibious (?:ships?|forces?|fleet)|invasion fleet)\b.{0,40}\b(?:mass(?:es|ed|ing)?|gather\w*|assembl\w+|requisitioned)\b")
_S_FIELD = _rx(r"\b" + _CHINA + r"\b.{0,60}\b(?:field hospitals?|fuel convoys?|blood (?:supplies|supply|donations?|stocks?|reserves?|drive)|medical units?)\b.{0,70}\b(?:coast\w*|fujian|taiwan|strait|military|army|troops|pla)\b")
_S_RESERVE = _rx(r"^(?!.*\b(?:flood\w*|typhoon|earthquake|quake|rescue|oil reserves?|grain|fuel|currency|gold)\b).*\b(?:china|china's|beijing|pla|xi jinping|chinese (?:military|army|government))\b.{0,40}\b(?:calls? up|called up|calling up|mobili[sz]es|mobili[sz]ed|mobili[sz]ing|recalls?|recalled|activates?|activated)\b.{0,30}\b(?:reserv\w+|veterans|militia)\b")
_S_CYBER = _rx(r"^(?=.*\b(?:cyber-?attacks?|hack(?:ers?|ed|ing)?|malware|ransomware)\b)(?=.*\b(?:taiwan\w*|taipei)\b)"
               r"(?=.*\b(?:power|grid|electric\w*|banks?|telecoms?|broadcast\w*|tv|television|media|internet|airport)\b)")
_S_CYBER_BLOCK = _rx(r"\b(?:earthquake|typhoon|quake|averag\w*|million|report|tenfold|per day|a day|daily|warns?|recruit\w*|stole|theft|charged)\b")
_S_ZONE = _rx(r"^(?=.*\b(?:zones?|airspace|waters|strait|sea|seas|areas?|flights?|shipping|skies|sky)\b).*\b" + _CHINA + r"\b.{0,70}\b(?:no-?fly zones?|no-?sail zones?|closes?|closed|closing|closure|restricts?|restricted|live-?fire (?:zones?|areas?)|danger (?:zones?|areas?)|exclusion zones?|navigation warnings?|reserves? airspace|seals? off)\b.{0,70}\b(?:taiwan|taiwan strait|fujian|pingtan|kinmen|matsu|pratas)\b"
                r"|\b(?:taiwan|taiwan strait|fujian|pingtan|kinmen|matsu|pratas)\b.{0,60}\b(?:no-?fly zones?|no-?sail zones?|airspace clos\w+|live-?fire (?:zones?|areas?)|exclusion zones?)\b")
_S_ZONE_BLOCK = _rx(r"\b(?:yellow sea|bohai|agreement|deal|airport opens?|reaches|reached|restricted waters|typhoon|weather|investigat\w*)\b")

CANNOT_SEE = [
    "Orders from China's leaders",
    'Submarines and missile units',
    'Fresh satellite images of ports and bases, because good ones cost money',
    'Private messages between governments',
]


def _sign(label, lead, hits, seen, not_seen, drill=None):
    n = len(hits)
    if n >= 2:
        state, say, heads = 'seen', seen, _headlines(hits)
    elif n == 1:
        state, say, heads = 'one', 'One outlet reports it. That is not enough to call it seen.', _headlines(hits)
    elif drill:
        state, say, heads = 'drill', 'Reported in a drill this week. That is practice, not the real step.', _headlines(drill, 1)
    else:
        state, say, heads = 'none', not_seen, []
    return {'label': label, 'lead': lead, 'state': state, 'say': say, 'headlines': heads}


def _surge(p):
    row = {'label': 'Navy and coast guard ships surge around the island', 'lead': 'Not known', 'headlines': []}
    parts = [(p or {}).get(k) for k in ('navy', 'official')]
    if not any(parts):
        row.update(state='unread', say='No reading of the ship counts this week.')
        return row
    up = [bool(x and x['above']) for x in parts]
    row['state'] = 'seen' if all(up) else 'one' if any(up) else 'none'
    bits = ['%d %s (nine weeks in ten had %d to %d)' % (x['week'], n, x['low'], x['high'])
            for x, n in zip(parts, ('navy ships', 'coast guard and other official ships')) if x]
    row['say'] = {'seen': 'Both are above their range of the past year: ', 'one': 'One of the two is above its range of the past year: ',
                  'none': 'Neither is above its range of the past year: '}[row['state']] + ' and '.join(bits) + ', added up over the week.'
    return row


def signs(rows, p, china_fp, now):
    words = max([int((china_fp or {}).get(k) or 0) for k in ('xi_level', 'mfa_level', 'tao_level')]) if china_fp else None
    return [
        _sign('Beijing sets a deadline or orders the country to prepare for war', 'Months', _hits(rows, _S_WORDS, now),
              'Two or more outlets report it this week.',
              'Not reported this week.' + ('' if words is None else " Beijing's words read L%d on Asifah's China page." % words)),
        _sign('Ships, landing craft and troops gather at ports', 'Weeks', _hits(rows, _S_SHIPS, now), 'Two or more outlets report it this week.',
              'Not reported this week.', {o: h for o, h in _hits(rows, _S_LANDING_DRILL, now, True).items() if _BR.happening_now(_ASM.norm(h[0]))}),
        _sign('Field hospitals, blood supplies and fuel move to the coast', 'Not known', _hits(rows, _S_FIELD, now), 'Two or more outlets report it this week.', 'Not reported this week.'),
        _sign('China calls up reserves', 'Not known', _hits(rows, _S_RESERVE, now), 'Two or more outlets report it this week.', 'Not reported this week.'),
        _surge(p),
        _sign("Cyberattacks stop Taiwan's power, banks or media", 'Not known', _hits(rows, _S_CYBER, now, block=_S_CYBER_BLOCK), 'Two or more outlets report it this week.', 'Not reported this week.'),
        _sign('China closes sea or air zones near Taiwan', '2 to 3 days', _hits(rows, _S_ZONE, now, True, _S_ZONE_BLOCK), 'Two or more outlets report it this week.', 'Not reported this week.'),
    ]


_S_LANDING_DRILL = _rx(r"\b" + _CHINA + r"\b.{0,60}\b(?:landing|amphibious|floating bridge|barges?|ferr(?:y|ies))\b.{0,60}\b(?:drills?|exercises?|practi[cs]\w+|trains?|training)\b"
                         r"|\b" + _CHINA + r"\b.{0,40}\b(?:drills?|exercises?|practi[cs]\w+|trains?|training)\b.{0,60}\b(?:landings?|amphibious|floating bridge|barges?|ferr(?:y|ies))\b")


# ── All of it ────────────────────────────────────────────────────────────
def build(articles, counts, china_fp=None, now=None):
    """Pure: no network and no Redis."""
    now = now or datetime.now(timezone.utc)
    rows = _this_week(articles, now)
    p = posture(counts, now)
    s = signs(rows, p, china_fp, now)
    seen = sum(1 for x in s if x['state'] == 'seen')
    if seen:
        top = '%d of the %d signs %s this week.' % (seen, len(s), 'shows' if seen == 1 else 'show')
    else:
        top = 'None of the %d signs shows this week.' % len(s)
    return {
        'version': VERSION, 'as_of': now.isoformat(), 'articles_read': len(rows),
        'lines': [line_cuba(rows, now), line_posture(china_fp, p), line_us(rows, now)],
        'signs': s, 'signs_seen': seen, 'top': top,
        'warning': 'A large drill can start with almost no warning: Taiwan counted 2 aircraft on the day before the drill of December 29, 2025. An invasion needs weeks of preparation that others would see.',
        'cannot_see': list(CANNOT_SEE), 'posture': p,
        'note': 'These lines and signs move no level. A line or a sign lights only when two outlets report it.',
        'sources': 'Headlines of this week, and the daily counts of Taiwan\u2019s defense ministry as outlets report them. The record of past counts comes from National Sun Yat-sen University. The list of signs follows the Australian Strategic Policy Institute.',
    }


def run(articles, fetch, rget, rset, china_fp=None, now=None):
    """Called by the Taiwan scan after its level is set. `fetch(query, label, max_items=n)` is the tracker's own search."""
    now = now or datetime.now(timezone.utc)
    extra, seen = [], set()
    for q, n in SEARCHES:
        try:
            extra += fetch(q, 'GNews:Taiwan Watch', max_items=n) or []
        except Exception as e:
            print('[Taiwan watch] search failed: %s' % str(e)[:80])
    rows = []
    for a in list(articles or []) + extra:
        k = (_plain_head(a).lower(), _ASM.outlet_of(a))
        if k not in seen:
            seen.add(k)
            rows.append(a)
    counts = _record()
    saved = rget(COUNTS_KEY)
    kept = {d: v for d, v in (saved or {}).items() if isinstance(v, list) and len(v) == 3} if isinstance(saved, dict) else {}
    new = read_counts(_this_week(rows, now))
    fresh = {}
    for d, v in new.items():
        old = kept.get(d) or [None, None, None]
        fresh[d] = [v[0], v[1], v[2] if v[2] is not None else old[2]]
    if fresh and any(kept.get(d) != v for d, v in fresh.items()):
        kept.update(fresh)              # redis_saver.py refuses this save when the read above failed
        old_day = (now - timedelta(days=800)).strftime('%Y-%m-%d')
        rset(COUNTS_KEY, {d: v for d, v in kept.items() if d >= old_day})
    for d, v in kept.items():
        base = counts.get(d) or [None, None, None]
        counts[d] = [b if b is not None else x for b, x in zip(base, v)]      # the university's record wins
    out = build(rows, counts, china_fp, now)
    rset(LATEST_KEY, out)
    print('[Taiwan watch] %s | lines: %s | counts read today: %d' % (
        out['top'], ', '.join('%s %s' % (x['id'], x['state']) for x in out['lines']), len(new)))
    return out


def latest(rget, now=None, max_hours=48):
    """The last reading, for the China page. None when it is older than two days."""
    try:
        p = rget(LATEST_KEY)
        age = (now or datetime.now(timezone.utc)) - datetime.fromisoformat(p['as_of'])
        return p if age <= timedelta(hours=max_hours) else None
    except Exception:
        return None
