"""Run: python tests/test_taiwan_watch.py   (no network, no Redis)

The three Taiwan lines, the list of signs, and the daily counts. The headlines marked (real) ran in
December 2026 or earlier; the others are written for the test."""
import os, sys
from datetime import datetime, timedelta, timezone
for k in ('UPSTASH_REDIS_URL', 'UPSTASH_REDIS_TOKEN', 'UPSTASH_REDIS_REST_URL', 'UPSTASH_REDIS_REST_TOKEN'):
    os.environ.pop(k, None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
import taiwan_watch as T

NOW = datetime(2026, 12, 31, 16, tzinfo=timezone.utc)
fails = []


def check(name, got, want=True):
    ok = got == want
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ' -- got %r, want %r' % (got, want)))
    fails.extend([] if ok else [name])


def art(title, outlet='Reuters', hours=10):
    return {'title': '%s - %s' % (title, outlet), 'url': 'https://example.com/%d' % abs(hash(title + outlet)),
            'publishedAt': (NOW - timedelta(hours=hours)).isoformat(), 'source': {'name': 'GNews:x'}}


def two(title, hours=10):
    return [art(title, 'Reuters', hours), art(title, 'BBC', hours)]


# ── the daily count, from headlines ──
for head, want in [
    ('Taiwan tracks 17 Chinese military aircraft, 6 naval ships', (17, 6, None)),                      # real
    ('Taiwan tracks 13 Chinese ships, 7 military aircraft', (7, 13, None)),                            # real
    ('Taiwan tracks 23 Chinese military aircraft and 10 ships', (23, 10, None)),                       # real
    ('Taiwan Tracks 1 Chinese Aircraft, 9 Vessels Around Island; Armed Forces Monitor Activity', (1, 9, None)),   # real
    ('Taiwan detects 9 Chinese aircraft, 8 naval vessels, 2 ships around its territory', (9, 8, None)),           # real
    ('Taiwan Detects 3 Chinese Military Aircraft Sorties, 6 Navy Vessels and 1 Official Ship Around Island as of 6 a.m. Today', (3, 6, 1)),   # real
    ('Taiwan says it detected three PLA aircraft sorties, seven PLAN vessels and one official ship around island by 6 a.m.', (3, 7, 1)),      # real
    ('Taiwan Tracks Nine Chinese Ships as Military Pressure Persists', (0, 9, None)),                  # real
    ('Taiwan records 10 PLA aircraft, 6 PLAN vessels around its territory', (10, 6, None)),            # real
    ('Taiwan detects 130 Chinese military aircraft, 14 navy ships', (130, 14, None)),
    ('Taiwan reports 18 Chinese aircraft crossed median line in joint combat patrol with 5 ships', None),
    ('Taiwan reports 158 Chinese aircraft in December', None),
    ('Taiwan to buy 66 jets and 4 ships', None),
    ('Philippines tracks 5 Chinese ships near shoal', None),
    ('Could Taiwan track 200 aircraft and 50 ships at once?', None),
]:
    check('count: ' + head[:60], T.read_count(head), want)
rows = T._this_week([art('Taiwan tracks 5 Chinese military aircraft, 6 ships', 'Taiwan News', 40), art('Taiwan detects 5 PLA aircraft, 5 PLAN vessels, 1 official ship', 'ANI', 39),
                     art('Taiwan tracks 17 Chinese military aircraft, 6 naval ships', 'Old Repost', 38)], NOW)
check('the count that most outlets carry wins, with the ships split', T.read_counts(rows), {'2026-12-30': [5, 5, 1]})

# ── the record and what is normal ──
C = T._record()
check('the record: first and last day', (min(C), max(C), len(C)), ('2020-09-17', '2026-12-31', 2297))
check('December 2025 adds up to 492, as the university has it', sum(v[0] for d, v in C.items() if d.startswith('2025-12')), 492)
check('December 2026 adds up to 158, 200 and 52', [sum(v[i] for d, v in C.items() if d.startswith('2026-12')) for i in (0, 1, 2)], [158, 200, 52])
p = T.posture(C, NOW)
check('week to Dec 31: 21 aircraft, 42 navy ships, 18 official', [p[k]['week'] for k in ('aircraft', 'navy', 'official')], [21, 42, 18])
check('that week is not above normal', (p['high'], p['big_day']), (False, False))
on = lambda y, m, d: T.posture({k: v for k, v in C.items() if k <= '%d-%02d-%02d' % (y, m, d)}, datetime(y, m, d, 16, tzinfo=timezone.utc))
for name, day in (('Joint Sword, April 2023', (2023, 4, 10)), ('September 2023', (2023, 9, 18)), ('Joint Sword 2024A', (2024, 5, 25)), ('Joint Sword 2024B', (2024, 10, 15)),
                  ('December 2024', (2024, 12, 12)), ('Strait Thunder, April 2025', (2025, 4, 3)), ('Justice Mission, December 2025', (2025, 12, 31))):
    check('above normal: ' + name, on(*day)['high'])
check('days with 45 or more in 2026, after the drill', [d for d, v in sorted(C.items()) if d > '2026-01-05' and v[0] >= 45], ['2026-11-03'])
few = {k: v for k, v in C.items() if k < '2026-12-28'}
check('no reading when the week is missing', T.posture(few, NOW), None)
check('missing data is said, not shown as calm', 'missing data, not calm' in T.line_posture({'xi_level': 1}, None)['say'])

# ── line 1 ──
L = lambda arts, fp=None: {x['id']: x for x in T.build(arts, dict(C), fp or {'xi_level': 3, 'mfa_level': 3, 'tao_level': 2}, NOW)['lines']}
real = [art("China strongly condemns U.S. strike on Cuba: FM spokesperson", 'Xinhua'), art("China's military calls US strikes on Cuba a display of blatant imperial ambitions", 'Yahoo'),
        art("Taiwan independence a 'pipe dream', says Beijing's Taiwan Affairs Office after Trump remark", 'EFE')]
check('China on Cuba, and China on Taiwan, are not one statement', L(real)['cuba_and_taiwan']['state'], 'quiet')
check('two outlets: officials tie the two', L(two('China says US strike on Cuba shows its hypocrisy on Taiwan'))['cuba_and_taiwan']['state'], 'lit')
check('one outlet is an early sign', L([art('China says US strike on Cuba shows its hypocrisy on Taiwan')])['cuba_and_taiwan']['state'], 'part')
check('state media alone is an early sign', L([art('After Cuba, Taiwan should see that the US will leave it', 'Global Times')])['cuba_and_taiwan']['state'], 'part')
for h in ('What the US strike on Cuba means for Taiwan', 'Could China use Cuba to attack Taiwan?', 'Analysts: Cuba strike makes a Taiwan decision easier for Beijing',
          'Taiwan avoids criticism of US strike on Cuba'):
    check('not a statement from Beijing: ' + h, L(two(h))['cuba_and_taiwan']['state'], 'quiet')

# ── line 2 ──
check('words up, forces not', L([])['words_and_posture']['label'], 'Words up, forces not')
check('both usual', L([], {'xi_level': 1, 'mfa_level': 2, 'tao_level': 2})['words_and_posture']['label'], 'Both usual')
say = L([])['words_and_posture']['say']
check('the text gives the week, the typical week and the range', all(x in say for x in ('21 Chinese military aircraft', 'typical week', 'nine weeks in ten')))
drill = T.build([], {k: v for k, v in C.items() if k <= '2025-12-31'}, {'xi_level': 3}, datetime(2025, 12, 31, 16, tzinfo=timezone.utc))
check('the December 2025 drill lights the line', drill['lines'][1]['state'], 'lit')

# ── line 3 ──
weak = [art('Trump calls Taiwan part of China and is met with pushback by the island', 'NBC News'), art('Trump says Taiwan is considered by everyone to be a part of China', 'Axios')]   # real
strong = [art('Trump signs law to streamline arms sales to Taiwan', 'Focus Taiwan'), art('Trump signs PORCUPINE Act to speed Taiwan arms sales', 'NewsBytes')]                        # real
check('weaker', L(weak)['us_backing']['label'], 'Weaker')
check('stronger', L(strong)['us_backing']['label'], 'Stronger')
check('mixed, as on Dec 31', L(weak + strong)['us_backing']['label'], 'Mixed')
check('both headlines are shown', len(L(weak + strong)['us_backing']['headlines']), 2)
for h in ("Taiwan says US$14B arms package on track despite Trump's China remarks", 'U.S. may delay Taiwan arms sale amid more Trump-Xi meetings: Analysts',
          'Trump says Taiwan barely discussed with Xi as Taipei eyes progress on arms sales', 'Taiwan urges US to approve arms sales', 'China urges US to halt arms sales to Taiwan'):
    check('no US act: ' + h[:60], L(two(h))['us_backing']['label'], 'No clear change')
check('a transit strengthens', L(two('US destroyer transits Taiwan Strait'))['us_backing']['label'], 'Stronger')
check('a delay weakens', L(two('Trump delays Taiwan arms package before Xi visit'))['us_backing']['label'], 'Weaker')

# ── the signs ──
S = lambda arts: T.build(arts, dict(C), {'xi_level': 3}, NOW)['signs']
state = lambda arts, i: S(arts)[i]['state']
check('seven signs, none seen on an empty week', [x['state'] for x in S([])], ['none'] * 7)
for i, h in [
    (0, 'Xi Jinping orders military to prepare for war over Taiwan'), (0, 'China sets deadline for Taiwan to accept talks'),
    (1, 'China masses landing craft and troops in Fujian ports'), (1, 'Chinese civilian ferries requisitioned as troops gather opposite Taiwan'),
    (2, 'China moves field hospitals to Fujian coast'), (3, 'China calls up reservists in Fujian'), (3, 'Beijing mobilizes reserves as Taiwan tension grows'),
    (5, 'Cyberattack knocks out power grid in Taiwan'), (5, 'Hackers hit Taiwan banks and TV stations'),
    (6, 'China closes airspace off Fujian facing Taiwan'), (6, 'China declares no-fly zone north of Taiwan'), (6, 'China announces no-sail zones around Taiwan for live-fire drills'),
]:
    check('seen: ' + h, state(two(h), i), 'seen')
    check('  one outlet is one report', state([art(h)], i), 'one')
for i, h in [
    (0, 'Could Xi set a deadline for Taiwan?'), (0, 'Pentagon says China aims to be able to win a war over Taiwan by 2027'),
    (3, 'Taiwan calls up reservists for Han Kuang exercise'), (3, 'Taiwan mobilizes reserves in test against China'),
    (5, 'Chinese cyberattacks on Taiwan infrastructure averaged 2.6 million a day in 2025, report says'),          # real
    (5, "Taiwan says China's attacks on its energy sector increased tenfold"),                                       # real
    (5, 'Earthquake knocks out power in Taiwan'),
    (6, 'Taiwan Says It Reached Agreement With China on New Airport to Ensure Flight Safety'),                      # real
    (6, 'Deal signed with China on airspace use, CAA says'),                                                         # real
    (0, 'China rejects US ultimatum on trade war'), (0, 'China gives Japan ultimatum over seafood'), (0, 'China declares war on pollution'),
    (1, 'China masses troops near India border in Ladakh'), (1, 'Chinese ferries gather holiday crowds at port'), (3, 'China mobilizes militia for flood relief'), (3, 'China recalls fuel reserves'),
    (2, 'China opens field hospital in Pakistan'), (5, 'Taiwan bank warns of hackers'), (6, 'China restricts rare earth exports to Taiwan firms'),
    (6, 'China extends closed military area in Yellow Sea'), (6, 'Four Chinese coast guard ships enter restricted waters near Kinmen'),
    (6, 'Pentagon report: Justice Mission 2025 closed airspace around Taiwan'),
]:
    check('not a sign: ' + h[:60], state(two(h), i), 'none')
for h in ("PLA showcases missile-bristled amphibious 'tank killer' in Taiwan landing force video",           # live, Jan 1 2027
          "China's new landing barges worry Taiwan", 'Taiwan troops hold anti-landing drills as China ferries cars', 'Chinese landing ship sails past Taiwan'):
    check('no drill: ' + h[:60], state(two(h), 1), 'none')
for h in ('China holds amphibious landing drills opposite Taiwan', 'PLA trains for landing with civilian ferries', 'Chinese army conducts exercise with floating bridge and barges'):
    check('a landing drill: ' + h[:60], state(two(h), 1), 'drill')
check('a landing drill is practice', state(two('China tests new Taiwan landing tactics in coastal drills'), 1), 'drill')            # real
check('a report older than a week does not count', state(two('China calls up reservists in Fujian', 24 * 8), 3), 'none')
check('the ship surge of the Dec 2026 week', S([])[4]['state'], 'none')

# ── the whole reading ──
store = {}
out = T.run(real + weak + strong, lambda q, label, max_items: [art('Taiwan tracks 9 Chinese military aircraft, 7 ships', 'Taiwan News', -10)], store.get, store.__setitem__, {'xi_level': 3}, NOW + timedelta(days=1))
check('a new count is saved', store[T.COUNTS_KEY], {'2027-01-01': [9, 7, None]})
check('and read back with the record', out['posture']['latest'], {'date': '2027-01-01', 'aircraft': 9, 'navy': 7, 'official': None})
check('the China page reads the same reading', T.latest(store.get, NOW + timedelta(days=2))['top'], out['top'])
check('an old reading is not shown', T.latest(store.get, NOW + timedelta(days=5)), None)
check('a failed search stops nothing', T.run([], lambda *a, **k: 1 / 0, {}.get, lambda k, v: None, None, NOW)['signs_seen'], 0)
print('\n%d failed' % len(fails))
sys.exit(1 if fails else 0)
