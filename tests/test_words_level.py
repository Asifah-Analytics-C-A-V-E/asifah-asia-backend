"""Run: python tests/test_words_level.py   (no network, no Redis)

Words lift China and Taiwan to L3 at most, and both pages read one threat the same way."""
import contextlib, io, json, os, sys
from datetime import datetime, timezone
for k in ('UPSTASH_REDIS_URL', 'UPSTASH_REDIS_TOKEN', 'UPSTASH_REDIS_REST_URL', 'UPSTASH_REDIS_REST_TOKEN'):
    os.environ.pop(k, None)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.dont_write_bytecode = True
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_china as C, rhetoric_tracker_taiwan as T
import asia_signal_matcher as M, beijing_reads as B
NOW = datetime.now(timezone.utc).isoformat()
fails = []


def check(name, got, want=True):
    ok = got == want
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ' -- got %r, want %r' % (got, want)))
    fails.extend([] if ok else [name])


def levels(title, body=''):
    """(China's word lines, the Taiwan page's line on Beijing)"""
    arts = [{'title': '%s - %s' % (title, o), 'description': body, 'content': '', 'url': 'https://x.com/' + o, 'publishedAt': NOW, 'source': {'name': o}} for o in ('Reuters', 'BBC')]
    out = []
    for name, X, lines in (('china', C, ('xi_cmc', 'mfa_globaltimes', 'tao')), ('taiwan', T, ('beijing_coercion',))):
        with contextlib.redirect_stdout(io.StringIO()):
            A = {k: X._score_actor(k, arts) for k in X.ACTORS}
            M.apply_actor_cooccurrence(name, arts, A, X.ESCALATION_LEVELS)
        out.append(max(A[k]['level'] for k in lines))
    return tuple(out)


for h in ("China warns Taiwan independence 'means war'", 'Taiwan independence means war, China says', "'Taiwan independence means war': China's defence ministry warns Joe Biden against siding with Taipei",
          'Xi warns Lai that independence means war', 'China threatens to attack Taiwan', 'China warns US of war over Taiwan', "Xi warns Taiwan independence forces of 'crushing blow'",
          'China will use force if Taiwan declares independence, foreign ministry says', 'China will use force if Taiwan declares independence, defence ministry says', 'China ready to crush Taiwan independence: foreign ministry spokesperson',
          'China vows reunification by force with Taiwan', "China says attacking Taiwan would be to 'shoot fish in a barrel'", '国台办：决不承诺放弃使用武力'):
    check('L3 on both pages: ' + h[:80], levels(h), (3, 3))
for h in ('China warns US over Taiwan, foreign ministry says', 'China seeks peaceful reunification with Taiwan, foreign ministry says', 'China preparing for Taiwan invasion, warns US report',
          "China will attack Taiwan within years, defence ministry says", "China will use force against Taiwan, Japan's foreign ministry says", 'Taiwan holds peace march'):
    check('no threat by Beijing: ' + h[:80], B.threat_on_taiwan(M.norm(h)), False)
for w in B.WORDS_ONLY:
    got = levels('Taiwan president visits Palau', 'Background: in 2021 China said that %s. Analysts speak of %s.' % (w, w))
    check('a sentence in the background lifts nothing: ' + w, max(got) < 3)
D = json.load(open(os.path.join(HERE, 'threat_headlines.json'), encoding='utf-8'))
for h in D['xi_threat'] + D['beijing_threat']:
    c, t = levels(h)
    named = any(w in M.norm(h) for w in ('taiwan', '台'))
    check('never above L3, and the same on both pages when it names Taiwan: ' + h[:60], (c, t if named else 3), (3, 3))
for h in D['xi_none'] + D['beijing_none']:
    check('no threat rule on the Taiwan page: ' + h[:60], B.threat_on_taiwan(M.norm(h)), False)
print('\n%d failed' % len(fails))
sys.exit(1 if fails else 0)
