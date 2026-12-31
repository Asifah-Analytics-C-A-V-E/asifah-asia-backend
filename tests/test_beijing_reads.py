"""Run: python tests/test_beijing_reads.py   (no network, no Redis)

China and Taiwan: who speaks, who bans and who drills. (live) headlines were counted on the China page on
Dec 31 2026. (real) headlines ran on another day. The others are written for the test."""
import os, sys
from datetime import datetime, timezone
for k in ('UPSTASH_REDIS_URL', 'UPSTASH_REDIS_TOKEN', 'UPSTASH_REDIS_REST_URL', 'UPSTASH_REDIS_REST_TOKEN'):
    os.environ.pop(k, None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
import asia_signal_matcher as M

NOW = datetime.now(timezone.utc).isoformat()
fails = []


def check(name, got, want=True):
    ok = got == want
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ' -- got %r, want %r' % (got, want)))
    fails.extend([] if ok else [name])


def art(title, outlet, body=''):
    return {'title': '%s - %s' % (title, outlet), 'description': body, 'content': '', 'url': 'https://x.com/%d' % abs(hash(title + outlet)),
            'publishedAt': NOW, 'source': {'name': outlet}}


def level(tracker, actor, title, body=''):
    return M.read_actors(tracker, [art(title, 'Reuters', body), art(title, 'BBC', body)])[actor]['level']


for h in ('Trump signs legislation to ban Chinese cars through at least 2042',                       # live
          "U.S. imports from Taiwan top China's for 1st time in 34 years",                            # live
          'China-backed car plant could expose Vietnam to U.S. and EU trade restrictions',            # live
          'China slams US ban on Chinese chips', 'EU imposes tariffs on Chinese goods', 'US sanctions Chinese firms over Taiwan',
          'China hit with new US tariffs', 'Four Chinese coast guard ships enter restricted waters around Kinmen, Taiwan says'):
    check('not a Chinese measure: ' + h[:70], level('china', 'economic_coercion', h) < 3)
    check('  and not on the Taiwan page', level('taiwan', 'economic_pressure', h) < 3)
for h in ('China reimposes Japanese seafood import ban over Taiwan remarks', 'China Steps Up Retaliation Against Japan With Seafood, Film Bans',
          'China tightens Japanese trade restrictions as spat worsens', 'China bans Japanese seafood as diplomatic dispute deepens',
          'China slaps export controls on dozens of Japanese entities', 'China to suspend imports of Japanese seafood amid diplomatic row: Reports',
          'China bans export of dual-use items to Japan amid tensions over Taiwan',                    # all real
          'Beijing halts imports of Taiwan fruit', 'Taiwan firms hit by Chinese export controls', 'Rare earth exports to Japan halted by China'):
    check('a Chinese measure, L3: ' + h[:70], level('china', 'economic_coercion', h), 3)
check('Taiwan page, a Chinese ban', level('taiwan', 'economic_pressure', 'China suspends imports of Taiwan fish'), 3)

for h in ("Taiwan condemns China's maritime operations in waters to its east", 'Pentagon report warns China advancing military options against Taiwan',
          'Pentagon warns China is gearing up for Taiwan', 'China-backed car plant could expose Vietnam to U.S. and EU trade restrictions',    # live
          'US warns China over Taiwan', 'Taiwan warns China will use force', 'Philippines protests to China over shoal'):
    check('not a statement from Beijing: ' + h[:70], level('china', 'mfa_globaltimes', h) < 2)
    check('  and no threat on the Taiwan page', level('taiwan', 'beijing_coercion', h) < 2)
for h in ('China accuses Taiwan of sacrificing industry interests for US',                              # live
          'China strongly condemns U.S. strike on Cuba: FM spokesperson', "China warns US 'abuse of force' in Cuba will open Pandora's box",
          "China's military condemns 'naked imperial ambitions' after US strikes Cuba", 'Chinese embassy protests US arms sales to Taiwan',
          "China's defense ministry warns US over arms sales to Taiwan", '国防部：美方应当立即停止对古巴的军事行动', '国防部：任何阻挠中国实现统一的图谋都不会得逞'):   # real
    check('a statement from Beijing: ' + h[:70], level('china', 'mfa_globaltimes', h) >= 2)
for h in ('China uses Trump Taiwan comment to issue independence warning', "Mainland vows firm response if 'Taiwan independence' crosses red line, warns separatists",
          'China offers bounty for Taiwan officers it calls separatists', 'China warns Taiwan over independence push'):
    check('a threat from Beijing, L3 on the Taiwan page: ' + h[:60], level('taiwan', 'beijing_coercion', h), 3)

for h, b in (('Pentagon report: Justice Mission 2025 simulated blockade of Taiwan ports by PLA', ''), ("PLA's Justice Mission 2025 rehearsed Taiwan blockade, Pentagon says", ''),
             ('A year after Justice Mission drills, Pentagon says China rehearsed Taiwan blockade', ''),
             ('China rehearsed keeping U.S. forces out of a Taiwan conflict, Pentagon says', 'Chinese forces practiced a blockade of Taiwan'),   # real
             ('US and Taiwan practice breaking a Chinese blockade', ''), ('Could the Chinese navy blockade Taiwan?', ''),
             ("PLA showcases missile-bristled amphibious 'tank killer' in Taiwan landing force video", 'It was seen in a PLA exercise'),   # live
             ('Suspected Chinese-made underwater drone found on Penghu shore', ''),                       # live
             ('PLA activity around Taiwan dropped in 2026. Will the trend continue in the new year?', 'PLA warships')):   # live
    check('no Chinese move of this week: ' + h[:70], level('china', 'pla_operational', h, b) < 3)
for h, b, want in (('China Launches Blockade Drills Around Taiwan in Protest of U.S. Arms Sales', '', 4), ("PLA launches 'Strait Thunder' drills around Taiwan", '', 4),
                   ('China starts live-fire drills around Taiwan', '', 4), ('China launches major military drills around Taiwan', 'The Chinese military named the drills Justice Mission', 4),
                   ('China launches war games around Taiwan as island vows to defend democracy', 'Chinese forces began live-fire exercises', 4),
                   ('China launches drills around Taiwan in \'stern warning\' to external forces', '', 3),
                   ('China launches second maritime law enforcement operation east of Taiwan', '', 4)):   # real, or close to it
    check('a move of this week, L%d: %s' % (want, h[:60]), level('china', 'pla_operational', h, b), want)
print('\n%d failed' % len(fails))
sys.exit(1 if fails else 0)
