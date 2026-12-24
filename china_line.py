"""
china_line.py -- Asifah Analytics -- Asia backend
v1.0.0 -- 24 December 2026

One line on the China hub, read from evidence about that pair.

Writes spoke:china:<country> for spoke_wheel_reader (and so the GPI) from the
articles a tracker has ALREADY fetched. No fetches of its own, no extra scans.
Built for South Korea; the shape follows us_spokes.py, whose text helpers it
uses, so the two lines read the same way.

WHAT IT READS
  An item counts only when one headline, or one sentence of its text, names
  BOTH China and the country. It is then sorted into threads:

    PRESSURE  incident   ships, aircraft or troops coming up against each other
              economic   sanctions, export bans, boycotts, countermeasures
              friction   protests, warnings, accusations, summoned envoys
    OPENING   trade      trade pacts, investment, visas, lifted bans
              talks      summits, visits, negotiations

  A thread is LIVE when two or more separate outlets carry it.

THE LEVEL (the house rule, through level_gate.rule_level)
  Volume alone tops out at L2. L3 needs an incident on 2+ outlets or two live
  pressure threads. L4 needs an incident on 3+ outlets and a second live
  pressure thread. Trade and talks never lift a line above L2. A line is lit
  only with a real headline behind it (title and outlet).

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""
import json
import re
from datetime import datetime, timezone, timedelta

import us_spokes as _u

VERSION = '1.0.0'

COUNTRIES = {
    'south_korea': {
        'name': 'South Korea', 'node_class': 'friction',
        'why': ('Beijing offers Seoul trade while holding sanctions on Hanwha Ocean\u2019s US units in reserve until January 2027. '
                'If Seoul drifts from Washington, China gains without a fight.'),
        'words': (r"\bsouth korean?s?\b|\bs\. ?korean?s?\b|\bseoul\b|\bkadiz\b|\bhanwha\w*|"
                  r"(?<!north )(?<!n\. )(?<!n\.)\bkorean?s?\b(?!\s+(?:peninsula|war)\b)|한국|서울|한중|韩国|韓国"),
    },
}

CHINA_RX = re.compile(r"\bchina(?:['’]s)?\b|\bchinese\b|\bbeijing\b|\bxi jinping\b|\bpla\b|중국|시진핑|한중|中国|中國|北京", re.I)

PRESSURE = ('incident', 'economic', 'friction')
OPENING = ('trade', 'talks')
_T = {
    'incident': (r"\b(?:collid\w+|collision|ramm(?:ed|ing)|water cannon\w*|warning shots?|scrambl\w+|incursions?|intrud\w+|intrusions?|"
                 r"standoff|stand-off|blocks? (?:a )?(?:south )?korean|blocked (?:a )?(?:south )?korean|"
                 r"(?:warplanes?|bombers?|fighter jets?|military aircraft|warships?|coast guard)\b[\w\s,'’\-]{0,40}\b(?:enter\w*|near|approach\w*|violat\w+))\b"
                 r"|카디즈 (?:진입|무단)|영해 침범"),
    'economic': (r"\bsanctions?\b|\bsanctioned\b|\bexport (?:ban|bans|curb|curbs|controls?|restrictions?)\b|\bcountermeasures?\b|\bretaliat\w+|"
                 r"\bboycott\w*|\bblacklist\w*|\bembargo\b|\bunofficial ban\b|\bhallyu ban\b|\bcoerc\w+|\bbans? (?:korean|exports?|imports?)\b|"
                 r"제재|수출 ?통제|보복|한한령"),
    'friction': (r"\bprotest(?:s|ed)?\b|\bsummon(?:s|ed)?\b|\bwarn(?:s|ed|ing)?\b|\baccus\w+|\bcondemn\w*|\bslam(?:s|med)?\b|\bdispute[ds]?\b|"
                 r"\bdisputed\b|\bsteel structures?\b|\bstructures? in the yellow sea\b|\bdeep regret\b|\binterfer\w+|항의|초치|구조물|갈등"),
    'trade': (r"\b(?:trade|investment) (?:deal|pact|agreement|ties|talks)\b|\bfta\b|\bfree trade\b|\binvest(?:s|ment|ments|ing)?\b|\bvisa.free\b|"
              r"\bexports? to china\b|\blift(?:s|ed|ing)?\b[\w\s'’]{0,20}\b(?:ban|curbs?)\b|\btourists?\b|자유무역|투자|수출"),
    'talks': (r"\bsummit\b|\bmeets?\b|\bmet\b|\bmeeting\b|\btalks\b|\bvisit(?:s|ed|ing)?\b|\bnegotiat\w+|\bdialogue\b|\brestor\w+ ties\b|"
              r"정상회담|회담|방중|방한|협상"),
}
THREADS = {k: re.compile(v, re.I) for k, v in _T.items()}
WORDS = {'incident': 'ships or aircraft coming up against each other', 'economic': 'sanctions or export bans',
         'friction': 'protests, warnings or disputes', 'trade': 'trade and investment', 'talks': 'talks and visits'}
# "easing" an economic measure is an opening, not pressure.
_EASED = re.compile(r"\b(?:lift|eas|suspend|waiv|remov|end|extend\w* (?:the )?(?:pause|suspension))\w*\b[\w\s'’\-]{0,40}\b(?:ban|sanctions?|curbs?|countermeasures?|restrictions?)\b", re.I)


def read(country, items, now=None):
    """What the articles say about China and this country. Pure."""
    now = now or datetime.now(timezone.utc)
    here = re.compile(COUNTRIES[country]['words'], re.I)
    ev = {'read': 0, 'named_both': 0, 'on_topic': 0, 'undated': 0, 'old': 0,
          'outlets': {t: set() for t in THREADS}, 'items': []}
    seen = set()
    for it in items or []:
        if not isinstance(it, dict):
            continue
        ev['read'] += 1
        title, outlet = _u._split_title(it)
        key = re.sub(r'\W+', '', title.lower())[:80]
        if not key or key in seen:
            continue
        seen.add(key)
        body = ' '.join(_u._s(it.get(k)) for k in ('description', 'summary', 'content', 'text') if it.get(k))
        in_title = bool(CHINA_RX.search(title) and here.search(title))
        units = ([title] if in_title else []) + [u for u in _u._sentences(body)[:6] if CHINA_RX.search(u) and here.search(u)]
        if not units:
            continue
        when = _u._when(it)
        if when is None:
            ev['undated'] += 1                 # an undated item may be years old: never evidence
            continue
        if when < now - timedelta(days=_u.MAX_AGE_DAYS):
            ev['old'] += 1
            continue
        ev['named_both'] += 1

        def sort(unit):
            got = {t for t, rx in THREADS.items() if rx.search(unit)}
            if 'economic' in got and _EASED.search(unit):
                got = (got - {'economic'}) | {'trade'}
            return got
        found = set().union(*[sort(u) for u in units])
        if found:
            ev['on_topic'] += 1
        for t in found:
            ev['outlets'][t].add((outlet or 'unnamed').lower())
        ev['items'].append({'title': title, 'outlet': outlet, 'url': _u._s(it.get('url') or it.get('link')), 'when': when,
                            'threads': found, 'head': sort(title) if in_title else set(), 'in_title': in_title})
    return ev


def _grade(ev):
    live = [t for t in THREADS if len(ev['outlets'][t]) >= 2]
    pressing = ['kinetic' if t == 'incident' else t for t in live if t in PRESSURE]
    try:
        import level_gate
        level, basis = level_gate.rule_level(ev['on_topic'], pressing, len(ev['outlets']['incident']))
    except Exception:
        n = ev['on_topic']
        level, basis = (2 if n >= 5 else 1 if n else 0), 'volume only'
    if level == 1 and live:
        level, basis = 2, 'a live thread on 2+ outlets: %s' % ', '.join(live)
    if ev['on_topic'] == 0:
        basis = 'no item this cycle reported an act between China and this country'
    return level, basis.replace('Russia', 'China'), live


def _lean(ev, live):
    pool = live or [t for t in THREADS if ev['outlets'][t]]
    size = lambda names: len(set().union(*[ev['outlets'][t] for t in names if t in pool]))
    p, o, k = size(PRESSURE), size(('trade',)), size(('talks',))
    if not (p or o or k):
        return ''
    if p and o and min(p, o) * 2 >= max(p, o):
        return 'mixed'
    return max((p, 'pressure'), (o, 'support'), (k * 0.9, 'talks'))[1]


def _plain(name, lean, ev, level):
    if level < 2 or not lean:
        return ''
    ranked = sorted((t for t in THREADS if ev['outlets'][t]), key=lambda t: -len(ev['outlets'][t]))
    push = [WORDS[t] for t in ranked if t in PRESSURE]
    if lean == 'pressure':
        return 'China and %s are at odds, with %s in the news.' % (name, _u._join(push[:2]))
    if lean == 'mixed':
        return 'China is both courting and pressing %s: trade and investment, but also %s.' % (name, push[0])
    if lean == 'support':
        return 'China and %s are doing business, with trade or investment in the news.' % name
    return 'China and %s are talking.' % name


def build(country, items, why='', source='', now=None):
    """A full China line from a tracker's articles. Pure, no I/O."""
    cfg = COUNTRIES[country]
    name = cfg['name']
    ev = read(country, items, now)
    level, basis, live = _grade(ev)
    lean = _lean(ev, live)
    order = {'pressure': PRESSURE, 'support': ('trade',), 'talks': ('talks',)}.get(lean, tuple(THREADS))
    pool = [i for i in ev['items'] if i['in_title'] and i['head']]
    top = min(pool, key=lambda i: (0 if i['head'] & set(order) else 1, 0 if i['head'] & set(live) else 1,
                                   0 if _u._english(i['title']) else 1, 0 if i['outlet'] else 1,
                                   -i['when'].timestamp())) if pool else None
    if level >= 2 and not top:
        level, basis = 1, basis + '; held at L1 because no headline names both sides'
    if top:
        signal = '%s: "%s"%s' % (name, _u._cut(top['title'], 140), (' (%s)' % top['outlet']) if top['outlet'] else '')
        confidence = 'corroborated' if top['head'] & set(live) else 'reported'
    elif ev['named_both']:
        signal, confidence = '%s: background mentions of China only this cycle.' % name, 'reported'
    elif ev['read']:
        signal, confidence = 'No reporting this cycle named both China and %s.' % name, 'no_evidence'
    else:
        signal, confidence = 'The %s tracker read no articles this cycle: unread, not calm.' % name, 'no_evidence'
    return {
        'ts': (now or datetime.now(timezone.utc)).isoformat(), 'hub': 'china', 'country': country, 'level': level, 'basis': basis,
        'node_class': cfg['node_class'], 'relationship': cfg['node_class'], 'lean': lean if level >= 2 else '', 'track': '',
        'plain': _plain(name, lean, ev, level), 'top_signal': _u._cut(signal, 220),
        'signal_url': _u._safe_url(top['url']) if top and level >= 1 else '',
        'why': _u._cut(why or cfg['why'], 240), 'items': ev['on_topic'], 'live_threads': live,
        'thread_outlets': {k: len(v) for k, v in ev['outlets'].items() if v}, 'evidence': _u._evidence_rows(ev, live),
        'trajectory': {'direction': 'holding', 'level': level, 'confidence': confidence},
        'read': {k: ev[k] for k in ('read', 'named_both', 'on_topic', 'undated', 'old')},
        'source': source or 'china_line', 'builder': 'china_line ' + VERSION,
    }


def update(country, items, **cfg):
    """Build and save. Never raises: a spoke must not stop a scan."""
    try:
        p = build(country, items, **cfg)
        key = 'spoke:china:%s' % country
        try:
            prev = _u._cmd(['GET', key])
            was = (json.loads(prev) if isinstance(prev, str) else {}).get('level')
            if isinstance(was, (int, float)):
                p['trajectory']['direction'] = ('expanding' if p['level'] > was else 'contracting' if p['level'] < was else 'holding')
        except Exception:
            pass
        ok = _u._cmd(['SET', key, json.dumps(p, default=str), 'EX', _u.SPOKE_TTL]) == 'OK'
        print('[China line] %s L%s %s (%s; %d of %d items on topic)%s' % (
            key, p['level'], p['lean'] or 'quiet', p['basis'], p['items'], p['read']['read'], '' if ok else ' -- NOT SAVED'))
        return p
    except Exception as e:
        print('[China line] %s skipped: %s' % (country, str(e)[:120]))
        return None
