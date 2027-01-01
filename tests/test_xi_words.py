"""Run: python tests/test_xi_words.py   (no network, no Redis)

What Xi says, read in the headline. (live) headlines stood on the China page on Jan 1 2027. (real) headlines ran on
another day, or close to it. The others are written for the test. The body always names Taiwan, reunification and the
army, because that is what fooled the old rule."""
import os, sys, io, contextlib
from datetime import datetime, timezone
for k in ('UPSTASH_REDIS_URL', 'UPSTASH_REDIS_TOKEN', 'UPSTASH_REDIS_REST_URL', 'UPSTASH_REDIS_REST_TOKEN'):
    os.environ.pop(k, None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_china as C
import asia_signal_matcher as M, level_gate

NOW = datetime.now(timezone.utc).isoformat()
BODY = ('Xi Jinping said that complete reunification of Taiwan is inevitable. Xi, who heads the Central Military Commission, did not rule out '
        'the use of force. The army was told to raise its combat readiness and prepare for war.')
fails = []


def check(name, got, want=True):
    ok = got == want
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ' -- got %r, want %r' % (got, want)))
    fails.extend([] if ok else [name])


def art(title, outlet, body=BODY, src=None):
    return {'title': '%s - %s' % (title, outlet), 'description': body, 'content': '', 'url': 'https://x.com/%d' % abs(hash(title + outlet)),
            'publishedAt': NOW, 'published': NOW, 'source': {'name': src or outlet}, 'language': 'en'}


def score(arts):
    with contextlib.redirect_stdout(io.StringIO()):
        A = {k: C._score_actor(k, arts) for k in C.ACTORS}
        M.apply_actor_cooccurrence('china', arts, A, C.ESCALATION_LEVELS)
    return A


def xi(title):
    return score([art(title, 'Reuters'), art(title, 'BBC')])['xi_cmc']['level']


LIVE = ("China's Xi calls for peaceful Taiwan ties as Trump remarks stir concern",
        "China’s Xi urges Taiwanese to support ‘reunification’ in New Year address",
        'Xi renews Taiwan reunification push as questions mount over Washington’s resolve to confront China')
for h in LIVE + ('Xi says reunification with Taiwan is unstoppable', 'Xi Jinping vows to achieve reunification with Taiwan', 'Xi calls Taiwan reunification a historical inevitability',   # real
                 'Xi rules out use of force against Taiwan', 'Could Xi use force against Taiwan?', 'Xi would pay a heavy price for attacking Taiwan, analysts say', 'How Xi prepares for war over Taiwan',
                 'Pentagon says Xi ordered army to be ready for war over Taiwan', 'Xi condemns US strike on Cuba as Taiwan watches', 'Trump warns Xi of serious consequences over Taiwan',
                 'Lai says Xi is preparing for war', 'Xi tells Trump Taiwan is the most important issue'):
    check('no threat of force, L2 at most: ' + h[:72], xi(h) <= 2)
check('the New Year address is a statement on Taiwan, L2', xi(LIVE[1]), 2)
for h in ('Corruption could ‘lead to the downfall of the party’, Chinese leader Xi Jinping warns',                       # live
          'Xi Jinping warns of risks to economic growth', 'Xi Jinping vows to crush corruption'):
    a = score([art(h, 'SCMP'), art(h, 'Reuters')])['xi_cmc']
    check('a speech at home counts for nothing: ' + h[:60], (a['level'], len(a['top_articles'])), (0, 0))
for h in ('Xi refuses to renounce use of force against Taiwan', 'Xi Jinping says China will never renounce the use of force over Taiwan', 'Xi tells troops to prepare for war',
          'Xi Jinping tells army to focus on preparing for war', 'Xi orders military to step up combat readiness', "China's Xi calls on troops to be ready for war",
          "Xi vows to 'smash' Taiwan independence plots", 'Xi vows to take Taiwan by force if necessary', 'Xi sets deadline for Taiwan reunification', 'Xi orders blockade of Taiwan',
          'Xi warns Trump of serious consequences over Taiwan', "Xi warns US is 'playing with fire' on Taiwan", 'Chinese president tells army to prepare for combat', '习近平：加强练兵备战 坚决粉碎台独图谋'):
    check('a threat or an order, L3: ' + h[:72], xi(h), 3)
check('one outlet is not enough', score([art('Xi tells troops to prepare for war', 'Reuters')])['xi_cmc']['level'], 2)
for h in ('Xi tells Putin war in Ukraine must not spread, army readiness no answer', 'Xi tells military to prepare for flood rescue', 'Xi urges Putin against use of force in Ukraine'):
    check('a war or a job somewhere else: ' + h[:60], xi(h) <= 2)

# ── the same hole in the line on Beijing's statements ──
def mfa(title):
    return score([art(title, 'Reuters'), art(title, 'BBC')])['mfa_globaltimes']['level']


for h in LIVE + ("Beijing Says U.S. Chip Bill Will Hit Taiwan's Supply Chain, Warns of Countermeasures", 'China vows resolute countermeasures over U.S. connected vehicle law: commerce ministry',
                 'China pledges countermeasures over US law banning Chinese cars through 2042', 'China warns Japan over Taiwan remarks'):                     # live, and one written
    check('no threat of force from Beijing: ' + h[:60], mfa(h) <= 2)
for h in ('China warns US will pay heavy price over Taiwan arms sales', "China warns Japan of 'crushing' defeat if it uses force over Taiwan", 'China vows countermeasures after US arms sales to Taiwan',
          "China warns Philippines is 'playing with fire'", 'China says it will never renounce use of force over Taiwan', "China tells US of 'serious consequences' over Taiwan independence"):   # real, or close to it
    check('a threat from Beijing, L3: ' + h[:60], mfa(h), 3)

# ── 370 headlines, real and written for the test: threats, and headlines that only sound like one ──
import json, collections
LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'threat_headlines.json'), encoding='utf-8'))
for h in LIST['xi_threat']:
    check('threat by Xi, L3: ' + h[:80], xi(h), 3)
for h in LIST['beijing_threat']:
    check('threat by Beijing, L3: ' + h[:80], mfa(h), 3)
for key in ('xi_none', 'beijing_none'):
    for h in LIST[key]:
        check('no threat: ' + h[:80], (xi(h) < 3, mfa(h) < 3), (True, True))
print('known misses, read as L2 or less: %d' % sum(1 for h in LIST['missed'] if max(xi(h), mfa(h)) < 3))

# ── the line on the page ──
CORRUPT = art('Corruption could ‘lead to the downfall of the party’, Chinese leader Xi Jinping warns', 'x', src='China Military (via SCMP)')
CORRUPT['title'] = CORRUPT['title'][:-4]
DAY = [art(h, o) for h, o in zip(LIVE, ('Japan Times', 'Al Jazeera', 'Fox News'))] + [CORRUPT]
SHIPS = [art("Taiwan condemns China's maritime operations in waters to its east", 'Focus Taiwan', ''), art('Taiwan Coast Guard drives 4 Chinese ships from Kinmen waters', 'Taiwan News', '')]      # live


def page(arts):
    A = score(arts)
    lv = max(a['level'] for a in A.values() if a.get('dashboard') == 'outbound')
    with contextlib.redirect_stdout(io.StringIO()):
        level_gate._changed_vs_week = lambda *a, **k: (False, lv)
        g = level_gate.apply({'overall_level': lv, 'actors': A}, 'china', ladder=C.ESCALATION_LEVELS, articles=arts)
    line = [v for v in g.values() if isinstance(v, str) and v.startswith('China is at')] + [v['text'] for v in g.values() if isinstance(v, dict) and str(v.get('text', '')).startswith('China is at')]
    return g['overall_level'], str(line or g)


lv, line = page(DAY + SHIPS)
check('with the ships of this week China stays L3', lv, 3)
check('and the ships are the reason', 'maritime operations' in line and 'downfall' not in line)
lv, line = page(DAY)
check('without them the New Year address alone is L2', lv, 2)
check('and corruption is never the reason', 'downfall' not in line)
print('\n%d failed' % len(fails))
sys.exit(1 if fails else 0)
