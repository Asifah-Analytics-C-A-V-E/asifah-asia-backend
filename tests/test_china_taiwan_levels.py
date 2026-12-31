"""Run: python tests/test_china_taiwan_levels.py   (no network, no Redis)
Level rules for China and Taiwan, prepared Dec 31 2026. Headlines marked (test) are written for the test."""
import os, sys
from datetime import datetime, timezone
for k in ('UPSTASH_REDIS_URL', 'UPSTASH_REDIS_TOKEN', 'UPSTASH_REDIS_REST_URL', 'UPSTASH_REDIS_REST_TOKEN'):
    os.environ.pop(k, None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
import asia_signal_matcher as M
NOW = datetime.now(timezone.utc).isoformat()
fails = []


def art(t, o):
    return {'title': '%s - %s' % (t, o), 'description': '', 'content': '', 'url': 'https://x.com/%d' % abs(hash(t + o)), 'publishedAt': NOW, 'source': {'name': o}}


def level(h, outlets=('Reuters', 'BBC')):
    return M.read_actors('china', [art(h, o) for o in outlets])['pla_operational']['level']


def check(name, got, want):
    ok = got == want
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ' -- got %r, want %r' % (got, want)))
    fails.extend([] if ok else [name])


for want, heads in (
    (5, ['China attacks Taiwan', 'China invades Taiwan', 'Chinese forces land on Pratas island', 'PLA fires missiles at Taiwan', 'China imposes naval blockade on Taiwan',
         'Chinese troops seize Kinmen', 'China launches strikes on Taiwan', "China's blockade of Taiwan takes effect", 'China launches invasion of Taiwan', 'Chinese forces attack Taiwan ports', 'China strikes Taiwan with missiles overnight']),
    (4, ['China Launches Blockade Drills Around Taiwan in Protest of U.S. Arms Sales', 'China starts live-fire drills around Taiwan',
         'China launches second maritime law enforcement operation east of Taiwan', 'Chinese coast guard stops cargo ship bound for Taiwan', 'China turns back LNG carriers near Taiwan']),
    (3, ['Four Chinese coast guard ships enter restricted waters around Kinmen, Taiwan says', 'Taiwan detects 61 Chinese military aircraft near island',
         'China closes airspace off Fujian facing Taiwan', 'China concludes maritime law enforcement operation east of Taiwan']),
    (2, ['Taiwan detects 7 PLA aircraft sorties, 8 vessels around its territory', 'Taiwan tracks 12 Chinese military aircraft, 9 naval ships']),
):
    for h in heads:
        check('L%d: %s' % (want, h), level(h), want)
for h in ('China attacks Taiwan president over speech', "China attacks Taiwan's Lai as separatist", 'China attacks Taiwan independence bid', 'Could China invade Taiwan in 2027?',
          'If China attacks Taiwan, Japan would act', 'China says it will not attack Taiwan', 'China warns of attack on Taiwan', 'China hackers attack Taiwan power grid',
          'China drills simulate attack on Taiwan', 'Pentagon: China could blockade Taiwan', 'China seizes Taiwan fishing boat', 'China attacks US arms sale to Taiwan',
          'China strikes deal with Taiwan opposition', 'China strikes Taiwan opposition deal'):
    check('not L5: ' + h, level(h) < 5, True)
for h in ('China inspects cargo ships for smuggled goods near Taiwan', 'China blocks shipping firm in trade row over Taiwan report'):
    check('no trade ship stopped: ' + h, level(h) < 4, True)
check('closed zone in the Yellow Sea is no Taiwan sign', level('China closes airspace over Yellow Sea') < 3, True)
for h in ('China attacks Taiwan', 'Chinese coast guard stops cargo ship bound for Taiwan', 'Taiwan detects 61 Chinese military aircraft near island'):
    print('     one outlet: L%s %s' % (level(h, ('Some Blog',)), h))
    check('one outlet does not reach its level: ' + h, level(h, ('Some Blog',)) < level(h), True)
mfa = lambda h: M.read_actors('china', [art(h, 'Reuters'), art(h, 'BBC')])['mfa_globaltimes']['level']
check('Cuba as a reason, L3', mfa('China cites US strike on Cuba as precedent for force against Taiwan') , 3)
check('Cuba named, no case for force', mfa('China condemns US strike on Cuba') < 3, True)
check('a US view is not Beijing', mfa('US strike on Cuba sets precedent for China on Taiwan, analyst says') < 3, True)
for tr, k in (('china', 'pla_operational'), ('taiwan', 'pla_pressure')):
    for heads, want in ((['China attacks Taiwan', 'China launches invasion of Taiwan'], 'corroborated'), (['China attacks Taiwan'], None), (['Taiwan detects 61 Chinese military aircraft near island'] * 2, None)):
        ar = {k: {'level': 0}}
        M.apply_actor_cooccurrence(tr, [art(h, o) for h, o in zip(heads, ('Reuters', 'BBC'))], ar)
        check('%s, %d outlet(s), marked as confirmed: %s' % (tr, len(heads), heads[0]), ar[k].get('evidence'), want)
print('\n%d failed' % len(fails)); sys.exit(1 if fails else 0)
