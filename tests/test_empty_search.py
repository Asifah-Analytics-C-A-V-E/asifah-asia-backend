"""Tests for search_health v1.3.0: a search that answers with nothing is asked once more.
Runs without feedparser or requests installed: both are stood in for.

The case: on Jan 1 2027 the search that carries the Chinese ships east of Taiwan
answered with a proper feed and no stories, once in 29 scans, and China fell L3 to L2."""
import contextlib
import io
import os
import sys
import threading
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

GN = 'https://news.google.com/rss/search?q=site:focustaiwan.tw+military+when:7d'
QUIET = 'https://news.google.com/rss/search?q=japan+taiwan+nansei+when:7d'
OTHER = 'https://www.taipeitimes.com/xml/index.rss'
script, calls = [], []


class Resp:
    def __init__(self, status=200, body=b'', url=GN):
        self.status_code, self.content, self.url = status, body, url

    def close(self):
        pass


def answer(url):
    calls.append(url)
    nxt = script.pop(0)
    if isinstance(nxt, Exception):
        raise nxt
    return nxt


class FakeSession:
    def request(self, method, url, *a, **kw):
        return answer(url)


fp = types.ModuleType('feedparser'); fp.parse = lambda url, *a, **kw: answer(url)
rq = types.ModuleType('requests'); rqs = types.ModuleType('requests.sessions')
rqs.Session = FakeSession; rq.sessions = rqs
saved = {n: sys.modules.get(n) for n in ('feedparser', 'requests', 'requests.sessions', 'search_health')}
sys.modules.update({'feedparser': fp, 'requests': rq, 'requests.sessions': rqs})
sys.modules.pop('search_health', None)
import search_health as sh  # noqa: E402

HEAD = b'<?xml version="1.0"?><rss version="2.0"><channel><title>Google News</title>'
EMPTY = Resp(body=HEAD + b'</channel></rss>')
FULL = Resp(body=HEAD + b"<item><title>Taiwan condemns China's maritime operations</title></item></channel></rss>")
REFUSED = Resp(429, b'Too many requests')
P_EMPTY = {'status': 200, 'entries': [], 'version': 'rss20'}
P_FULL = {'status': 200, 'entries': [1], 'version': 'rss20'}

bad = []
slept = []
clock = [1_800_000_000.0]       # on a five-minute mark: outside Google's busy minute
sh.time = types.SimpleNamespace(time=lambda: clock[0], sleep=lambda s: (slept.append(s), clock.__setitem__(0, clock[0] + s)))
sh.install()


def check(name, got, want):
    ok = got == want
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else ': got %r want %r' % (got, want)))
    if not ok:
        bad.append(name)


def reset():
    sh._records.clear(); sh._retries.clear(); sh._empties.clear(); sh._quiet.clear()
    sh._refused_at = 0.0
    script.clear(); calls.clear(); slept.clear()
    clock[0] = 1_800_000_000.0


def scan(*urls, **kw):
    """Run the searches as one scan does, in its own background thread: (answers, count, log)."""
    got = []
    log = io.StringIO()

    def run():
        for u in urls:
            try:
                got.append(FakeSession().request('GET', u, **kw))
            except Exception as e:
                got.append(str(e))
        got.append(sh.check(900))
    t = threading.Thread(target=run)
    with contextlib.redirect_stdout(log):
        t.start(); t.join()
    return got[:-1], got[-1], log.getvalue()


# The case itself.
reset(); script[:] = [EMPTY, FULL]
got, c, log = scan(GN)
check('an empty answer is asked again, and the stories come back', got[0] is FULL, True)
check('one second try, after one pause', (len(calls), slept), (2, [sh.EMPTY_PAUSE]))
check('it is no refusal and no lost scan', (c['searches'], c['failed'], c['retried'], c['lost']), (1, 0, 0, False))
check('the log names the search', 'came back empty; the second try found stories' in log and 'focustaiwan' in log, True)

# A full answer costs nothing.
reset(); script[:] = [FULL]
got, c, log = scan(GN)
check('a full answer is not asked again', (len(calls), slept, log), (1, [], ''))

# Nothing both times: a quiet search. One second try only, then never again.
reset(); script[:] = [EMPTY] * 3
got, c, log = scan(QUIET)
check('nothing twice: one second try only', (len(calls), got[0] is EMPTY), (2, True))
check('nothing twice: the log says quiet', 'quiet search' in log, True)
scan(QUIET)
check('a quiet search is not asked twice again', len(calls), 3)
script[:] = [FULL, EMPTY, FULL]
scan(QUIET)
got, c, log = scan(QUIET)
check('once it brings a story it is no longer quiet', got[0] is FULL, True)

# A refusal is not an empty answer: the older rules decide, and there is no third try.
reset(); script[:] = [REFUSED, EMPTY]
got, c, log = scan(GN)
check('refused, then empty: no third try', (len(calls), slept), (2, [sh.RETRY_PAUSE]))
check('refused: no "came back empty" line', 'came back empty' in log, False)

# The second try is refused or breaks: the tracker gets what it got before.
reset(); script[:] = [EMPTY, REFUSED, EMPTY]
got, c, log = scan(GN, GN)
check('second try refused: first answer, not a failed search', (got[0] is EMPTY, c['failed']), (True, 0))
check('second try refused: no more second tries for a minute', len(calls), 3)
check('second try refused: not taken for quiet', len(sh._quiet), 0)
check('second try refused: the log says so', 'was refused' in log, True)
reset(); script[:] = [EMPTY, ConnectionError('reset')]
got, c, log = scan(GN)
check('second try breaks: first answer, no error', (got[0] is EMPTY, 'broke' in log), (True, True))

# Google is refusing: don't add to it.
reset(); sh._records.append((clock[0] - 10, -1, False, False)); script[:] = [EMPTY]
scan(GN)
check('no second try while Google refuses', (len(calls), slept), (1, []))

# Caps.
reset(); urls = [GN + '&n=%d' % i for i in range(5)]; script[:] = [EMPTY] * 20
scan(*urls)
check('at most EMPTY_PER_SCAN second tries in one scan', len(calls), 5 + sh.EMPTY_PER_SCAN)
check('longest pause in one scan (s)', sum(slept), 15.0)
calls.clear(); scan(*urls)
check('the next scan asks only the two not yet known', len(calls), 5 + 2)
reset(); sh._empties.extend((clock[0], -1 - i) for i in range(sh.RETRY_PER_WINDOW)); script[:] = [EMPTY]
scan(GN)
check('cap across the backend', len(calls), 1)

# Who may wait: only a scan's own background thread.
reset(); script[:] = [EMPTY]
FakeSession().request('GET', GN)
check('main thread: no second try', len(calls), 1)
from concurrent.futures import ThreadPoolExecutor  # noqa: E402
reset(); script[:] = [EMPTY]
with ThreadPoolExecutor(max_workers=1) as ex:
    ex.submit(FakeSession().request, 'GET', GN).result()
check('pool worker: no second try', len(calls), 1)
flask = sys.modules.get('flask')
sys.modules['flask'] = types.SimpleNamespace(has_request_context=lambda: True)
reset(); script[:] = [EMPTY]
scan(GN)
check('page request: no second try', len(calls), 1)
if flask is None:
    del sys.modules['flask']
else:
    sys.modules['flask'] = flask
reset()
t = threading.Thread(target=lambda: calls.append(sh._may_ask_again(GN, 9.0)))
t.start(); t.join()
check('slow first answer: no second try', calls, [False])

# Off switch, streams, other sites.
reset(); script[:] = [EMPTY]; os.environ['SEARCH_EMPTY_RETRY'] = '0'
scan(GN)
check('off switch', len(calls), 1)
del os.environ['SEARCH_EMPTY_RETRY']
reset(); script[:] = [EMPTY]
scan(GN, stream=True)
check('a streamed answer is left alone', len(calls), 1)
reset(); script[:] = [EMPTY]
scan(OTHER)
check('other sites are left alone', len(calls), 1)

# The same through feedparser.
reset(); script[:] = [P_EMPTY, P_FULL]; out = []
t = threading.Thread(target=lambda: out.append(fp.parse(GN)))
with contextlib.redirect_stdout(io.StringIO()):
    t.start(); t.join()
check('feedparser: the stories come back', (out[0] is P_FULL, len(calls)), (True, 2))

for n, m in saved.items():
    if m is None:
        sys.modules.pop(n, None)
    else:
        sys.modules[n] = m
print('ALL PASS' if not bad else 'FAILED: %s' % bad)
sys.exit(1 if bad else 0)
