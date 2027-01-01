"""South Korea reads its own outlets when Google News refuses a search (Jan 1 2027). No network.
Korea Pro and NK News have one publisher, so together they count as one outlet."""
import contextlib
import io
import os
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
for key in [k for k in os.environ if 'REDIS' in k]:
    os.environ.pop(key)

import requests


def offline(*a, **k):
    raise requests.exceptions.ConnectionError('offline')


requests.sessions.Session.request = offline
time.sleep = lambda *a: None

import asia_rhetoric_engine as engine
import direct_feeds
import rhetoric_tracker_south_korea as korea

NOW = datetime.now(timezone.utc)
OK = True


def check(name, got, want):
    global OK
    OK &= got == want
    print('%s %s%s' % ('PASS' if got == want else 'FAIL', name, '' if got == want else ': got %r, want %r' % (got, want)))


def story(title, outlet, n=1):
    when = (NOW - timedelta(hours=n)).isoformat()
    return {'title': title, 'description': '', 'url': 'https://story.example/%s/%d' % (abs(hash((title, outlet))), n),
            'source': outlet, 'language': 'en', 'published': when, 'feed_type': 'google_news'}


def scan(from_google, from_feeds=()):
    asked = []

    def fill(slug, articles, days=7, **kw):
        asked.append(slug)
        return [dict(a, feed_type='direct') for a in from_feeds]

    t = korea.tracker
    old, direct_feeds.fill = direct_feeds.fill, fill
    t.fetch_google = lambda: [dict(a) for a in from_google]
    t.fetch_rss = t.fetch_newsapi = t.fetch_gdelt = t.fetch_social = lambda *a, **k: []
    t.fetch_brave = lambda *a, **k: []
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return t._scan(7), asked
    finally:
        direct_feeds.fill = old


def grade(result, event):
    return next((t['grade'] for a in result['actor_summaries'].values() for t in a['tripwires'] if t['id'] == event), None)


FIRE = 'North Korean and South Korean troops exchange fire at the military demarcation line'
AGAIN = 'South Korea says its troops traded fire with North Korean soldiers in the DMZ'


def main():
    check('the engine has the feed reader', engine.direct_feeds is direct_feeds, True)
    r, asked = scan([story(FIRE, 'Yonhap')], [story(AGAIN, 'Korea Pro', 2)])
    check('the scan asks for South Korea feeds', asked, ['south_korea'])
    check('Yonhap and Korea Pro are two outlets', grade(r, 'border_fire_kr'), 'corroborated')
    r, _ = scan([story(FIRE, 'NK News')], [story(AGAIN, 'Korea Pro', 2)])
    check('NK News and Korea Pro are one outlet', grade(r, 'border_fire_kr'), 'single_source')
    calm = [story('South Korea overhauls employment insurance, part %d' % i, 'Korea Pro', i + 1) for i in range(12)]
    a, _ = scan([story(FIRE, 'Yonhap')])
    b, _ = scan([story(FIRE, 'Yonhap')], calm)
    check('twelve calm stories move no level', b['theatre_level'], a['theatre_level'])
    print('ALL PASS' if OK else 'SOME FAILED')
    return 0 if OK else 1


if __name__ == '__main__':
    sys.exit(main())
