"""Dec 27 2026: the shared Hormuz answer reaches all five oil buyers, and moves no level.

Runs each country's REAL scan twice on the same stories, once with the strait
calm and once with it under pressure, and compares. Nothing leaves the machine:
requests is replaced, and the store is a dict.
Run:  python tests/test_hormuz_levels.py          (add  show  for the table)
"""
import io
import json
import os
import sys
import time
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for k in ('UPSTASH_REDIS_URL', 'UPSTASH_REDIS_REST_URL'):
    os.environ[k] = 'http://store.test'
for k in ('UPSTASH_REDIS_TOKEN', 'UPSTASH_REDIS_REST_TOKEN'):
    os.environ[k] = 'x'

import requests  # noqa: E402

STORE, STORIES = {}, []


class R:
    def __init__(self, status=200, body=None, text=''):
        self.status_code, self._b, self.text = status, body, text
        self.content, self.ok, self.headers = text.encode(), status < 400, {}

    def json(self):
        return self._b

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def rss():
    at = (datetime.now(timezone.utc) - timedelta(hours=5)).strftime('%a, %d %b %Y %H:%M:%S GMT')
    items = ''.join('<item><title>%s</title><link>https://news.test/%d</link><pubDate>%s</pubDate><description>%s</description></item>'
                    % (t.replace('&', '&amp;'), i, at, t.replace('&', '&amp;')) for i, t in enumerate(STORIES))
    return '<rss><channel>%s</channel></rss>' % items


def command(c):
    op = str(c[0]).upper()
    if op == 'GET':
        return STORE.get(c[1])
    if op == 'SET':
        STORE[c[1]] = c[2]
        return 'OK'
    return [] if op == 'LRANGE' else 1


def get(url, **kw):
    if 'store.test' in url:
        return R(body={'result': STORE.get(unquote(url.split('/get/')[-1]))} if '/get/' in url else {'result': None})
    if any(x in url for x in ('news.google.com', 'rss', 'feed', '.xml')) and 'reddit' not in url and 'onrender' not in url:
        return R(text=rss())
    return R(404, {}, '')


def post(url, json=None, data=None, **kw):
    if 'store.test' not in url:
        return R(404, {}, '')
    body = json
    if body is None and isinstance(data, (str, bytes)):
        import json as J
        try:
            body = J.loads(data)
        except Exception:
            body = data
    if '/set/' in url:
        STORE[unquote(url.split('/set/')[1].split('?')[0].split('/')[0])] = data if data is not None else body
        return R(body={'result': 'OK'})
    if isinstance(body, list) and body and isinstance(body[0], list):
        return R(body=[{'result': command(c)} for c in body])
    return R(body={'result': command(body) if isinstance(body, list) and body else None})


requests.get, requests.post = get, post
requests.Session.get = lambda self, url, **kw: get(url, **kw)
requests.Session.post = lambda self, url, **kw: post(url, **kw)
requests.Session.request = lambda self, m, url, **kw: (get if m.upper() == 'GET' else post)(url, **kw)
time.sleep = lambda s: None

QUIET = {c: ['Weather is mild across %s this weekend - A' % c.title(), 'Football: %s win at home - B' % c.title()]
         for c in ('china', 'japan', 'taiwan', 'india', 'vietnam')}
OIL = {
    'china': ['China urges safe passage in Strait of Hormuz - Reuters', 'China foreign ministry calls for restraint over Hormuz as oil imports fall - AP',
              'China warns on energy security as crude imports drop - Bloomberg', 'China commerce ministry says export controls lawful - Xinhua'],
    'japan': ['Japan to release oil reserves as Hormuz closes - Kyodo', 'Japan energy ministry says crude supply secure - NHK',
              'Japan prime minister warns of energy crisis - Nikkei', 'Japan eyes naval mission to Strait of Hormuz - Reuters'],
    'taiwan': ['Taiwan says gas reserves cover 11 days as Hormuz closes - CNA', 'Taiwan economy ministry secures LNG from US - Focus Taiwan',
               'Taiwan president warns of energy security risk - Reuters', 'CPC Taiwan taps oil reserve - Taipei Times'],
    'india': ['India finds other crude as Hormuz shut, says Puri - PTI', 'RBI sells dollars to defend rupee as oil jumps - Reuters',
              'Modi urges Indians to cut fuel use as oil prices surge - NDTV', 'India navy escorts tankers near Strait of Hormuz - The Hindu',
              'Rupee hits record low on oil prices - Mint'],
    'vietnam': ['Vietnam raises fuel prices as Hormuz closes - VnExpress', 'Dung Quat refinery cuts runs on crude shortage - Reuters',
                'Vietnam prime minister orders fuel security plan - VNA', 'Nghi Son refinery warns on crude supply - Bloomberg'],
}
HOT = {
    'china': ['PLA launches live-fire exercise around Taiwan - Reuters', 'China military drills encircle Taiwan with warships - AP',
              'China warns US against Taiwan arms sale, vows countermeasures - BBC', 'China bans rare earth exports to US - Bloomberg',
              'PLA aircraft cross median line of Taiwan Strait - CNA', 'China sanctions US defence firms over Taiwan arms - Xinhua'],
    'japan': ['Japan scrambles jets as Chinese aircraft enter airspace near Senkaku - Kyodo', 'North Korea fires ballistic missile over Japan - NHK',
              'Chinese coast guard ships enter waters near Senkaku islands - Reuters', 'Japan protests to China over radar lock-on - AP',
              'Japan defence minister warns of Taiwan contingency - Nikkei'],
    'taiwan': ['Taiwan raises combat readiness as PLA drills encircle island - CNA', 'Taiwan detects 71 Chinese aircraft across median line - Reuters',
               'Taiwan president says island will defend itself against invasion - AP', 'China blockade drill targets Taiwan ports - BBC'],
    'india': ['India and Pakistan exchange fire across Line of Control - Reuters', 'Indian army on high alert at LAC after Chinese incursion - PTI',
              'India warns Pakistan after Pahalgam terror attack - NDTV', 'Modi vows response to Pakistan over terror attack - The Hindu',
              'Indian Air Force jets scrambled at Pakistan border - ANI'],
    'vietnam': ['Vietnam protests Chinese survey ship near Vanguard Bank - Reuters', 'Chinese coast guard rams Vietnamese fishing boat near Paracels - AP',
                'Vietnam foreign ministry condemns China in South China Sea - VNA', 'Vietnam builds up Spratly outposts - AFP'],
}
SETS = {'quiet': QUIET, 'oil news': OIL, 'tense': HOT}

IRAN = {'theatre_score': 56, 'irgc_level': 3, 'proxy_activation_level': 3, 'named_targets': []}
TEXT = 'About 4 ships a day crossed the Strait of Hormuz in the week to Dec 20. The 2025 average was about 86 a day.'


def scan(country, stories, hormuz):
    """(level, score, every figure in the result that sets a colour, result)."""
    global STORIES
    STORIES = stories
    STORE.clear()
    now = datetime.now(timezone.utc).isoformat()
    iran = dict(IRAN, ts=now, updated_at=now, scanned_at=now, iran_hormuz_pressure=hormuz, hormuz={'text': TEXT} if hormuz else {})
    STORE['rhetoric:crosstheater:fingerprints'] = json.dumps({'iran': iran})
    mod = __import__('rhetoric_tracker_' + country)
    fn = mod.scan_japan_rhetoric if country == 'japan' else getattr(mod, 'run_%s_rhetoric_scan' % country)
    log = io.StringIO()
    with redirect_stdout(log):
        out = fn(force=True) if country == 'japan' else fn()
    if out is None:
        out = {}
        for k, v in STORE.items():
            if ':%s:' % country in k and 'latest' in k:
                out = json.loads(v) if isinstance(v, str) else v
    assert isinstance(out, dict) and out, (country, log.getvalue()[-1500:])
    return out, log.getvalue()


def figures(o, path=''):
    """Every level and score in a scan, with its place. The context rows are left out."""
    got = {}
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ('crosstheater_amplifiers', 'top_signals', 'upstream_fingerprints', 'context_notes', 'iran_context'):
                continue
            p = path + '.' + str(k)
            if isinstance(v, (int, float)) and any(w in str(k) for w in ('level', 'score', 'max')):
                got[p] = v
            elif isinstance(v, (dict, list)):
                got.update(figures(v, p))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            got.update(figures(v, '%s[%d]' % (path, i)))
    return got


def headline(o):
    for k in ('theatre_level', 'overall_level', 'theatre_escalation_level', 'level', 'composite_level'):
        if k in o:
            return o[k], o.get('theatre_score', o.get('rhetoric_score', o.get('score')))
    return None, None


def test_no_level_or_score_moves():
    table = []
    for country in ('china', 'japan', 'taiwan', 'india', 'vietnam'):
        for name, sets in SETS.items():
            off, _ = scan(country, sets[country], False)
            on, _ = scan(country, sets[country], True)
            a, b = figures(off), figures(on)
            moved = {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}
            table.append((country, name, headline(off), headline(on), len(a), moved))
            sig = json.dumps(on, ensure_ascii=False, default=str)
            assert 'ships a day' in sig, (country, 'the reason is not in the scan')
            for s in on.get('top_signals') or []:
                if 'hormuz' in str(s.get('category')):
                    assert s['level'] <= 2 and s['priority'] < 7
    if 'show' in sys.argv:
        for r in table:
            print(r)
    assert not [r for r in table if r[5]], [r for r in table if r[5]]


if __name__ == '__main__':
    test_no_level_or_score_moves()
    print('ALL PASS')
