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
         'Chinese troops seize Kinmen', 'China launches strikes on Taiwan', "China's blockade of Taiwan takes effect", 'China launches invasion of Taiwan', 'Chinese forces attack Taiwan ports', 'China strikes Taiwan with missiles overnight',
         "Chinese troops invade Taiwan's Matsu islands", 'Taiwan under attack as China launches missile strikes', "China seizes Taiwan's Kinmen islands", 'PLA lands troops on Taiwan-held Pratas',
         'Taiwan hit by Chinese missiles', 'Kinmen under Chinese attack, Taiwan says', 'Taipei under fire as Chinese missiles rain down', 'Taiwan invaded by Chinese forces', 'Matsu islands captured by Chinese troops',
         'China launches missile strikes on Taiwan', 'China launches air strikes against Taiwan', "China bombs Taiwan's air bases", 'Chinese forces storm Taiwan beaches',
         'Chinese missiles hit Taipei', 'China launches war on Taiwan', 'China declares war on Taiwan', 'Chinese paratroopers land in Taiwan']),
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
          'China strikes deal with Taiwan opposition', 'China strikes Taiwan opposition deal',
          'Taiwan under attack from Chinese hackers', 'Taiwan under cyber attack from China, ministry says', "Taiwan's Lai under fire as Chinese military drills begin", 'Taiwan under attack? What China could do',
          'Taiwan rehearses for Chinese attack', 'Taiwan hit by typhoon as Chinese forces drill', 'Taiwan president under attack from opposition over Chinese spy case', 'Chinese tourists land in Taiwan',
          'Chinese troops practice invading Taiwan', 'Taiwan simulates Chinese landing on Penghu', 'Taiwan would fall under attack if China launches missile strikes', 'China hits Taiwan with trade ban', 'Chinese drones hit Taiwan market',
          "China attacks Taiwan's Matsu ferry plan", 'Kinmen shelled by Chinese forces in 1958, veterans recall', "China's war on Taiwan independence", 'Chinese plane lands in Taiwan after emergency', 'China ready to attack Taiwan, general says', 'China will never attack Taiwan, envoy says',
          'Chinese forces train to seize Taiwan', 'Chinese drones land in Kinmen in smuggling case', 'China goes to war with Taiwan in new film', 'Chinese jets land at base near Taiwan', 'Chinese soldiers land in Kinmen for heritage visit'):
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
YES = ['China begins invasion of Taiwan',
       'Chinese army crosses Taiwan Strait, lands on Taiwan',
       'Explosions in Taipei as China attacks',
       'Chinese missiles strike Taiwan air bases',
       'China attacks Taiwan, US vows response',
       'War in Taiwan: Chinese troops land',
       'BREAKING: China invades Taiwan',
       'China has invaded Taiwan, Lai says',
       'China occupies Kinmen',
       'PLA seizes Taiping island',
       'Chinese military launches full-scale attack on Taiwan',
       'Taiwan says China has attacked its outer islands',
       'China fires missiles into Taipei',
       'China blockades Taiwan',
       'China imposes quarantine on Taiwan',
       'China attacks Taiwan, warns US to stay out',
       'China invades Taiwan; US expects long war',
       'China attacks Taiwan as 40% of island loses power']
NO = ['Taiwan says it is ready if China attacks',
       'China attacks Taiwan at UN',
       'China strikes back at Taiwan over chip curbs',
       'Japan warns China attack on Taiwan would be a crisis',
       'Trump says China will not invade Taiwan',
       'Poll: half of Taiwanese expect China invasion of Taiwan',
       "China attack on Taiwan 'inevitable', Trump message says",
       'Why China attacks Taiwan with words',
       'Taiwan captured by Chinese state media map',
       'US general says China attack on Taiwan is near',
       'Chinese invasion of Taiwan less likely, Pentagon says',
       'Traders see 3% odds that China invades Taiwan',
       'China invades Taiwan in Pentagon war game',
       'Xi orders army to be able to invade Taiwan']
for h in YES:
    check('L5: ' + h, level(h), 5)
for h in NO:
    check('not L5: ' + h, level(h) < 5, True)
# The Hill's headline was live on Dec 31 2026 and put China at L4. The rest is written for the test.
NOT_AN_ATTACK = [
    'Gallego says Cuba strikes give China justification to attack Taiwan',
    'Cuba strike gives China green light to invade Taiwan, senator says',
    'US strike on Cuba hands China an excuse to seize Taiwan',
    'China now has a reason to attack Taiwan, critics say',
    'China weighs whether to attack Taiwan',
    'China decides not to attack Taiwan',
    'Will China invade Taiwan after US strike on Cuba?',
    'Experts split on whether China attacks Taiwan in 2027',
    'Cuba strike raises fears China attacks Taiwan',
    'What happens when China attacks Taiwan',
    'If Trump strikes Cuba, China strikes Taiwan, ex-general says',
    'Day China attacks Taiwan: inside the plan',
    "China's plan to seize Taiwan's outlying islands",
    'China tempted to strike Taiwan while US is busy',
    "Trump's Cuba strike emboldens China to seize Taiwan",
    'How China captures Taiwan without a fight',
    'Taiwan prepares for day China invades Taiwan',
    'China to invade Taiwan by 2027, US admiral says',
    'Senator: letting China invade Taiwan would be a disaster',
    'US would respond as China attacks Taiwan, Rubio says',
    "Trump: Xi told me China won't attack Taiwan",
    'Chip law makes China attack on Taiwan inevitable, Trump message says',
    'Preventing war: before China attacks Taiwan',
    'China threatens attack on Taiwan',
    'The moment China attacks Taiwan, markets crash: study',
    'Risk of China seizing Taiwan rises',
    "China 'preparing to attack Taiwan', Independent asks",
    'Pentagon plans for China strikes on Taiwan',
    'Taiwan opposition says Lai invites China to attack Taiwan',
    "China's army told to be able to attack Taiwan",
    'Scenario: China blockades Taiwan',
    'Lawmakers game out how China blockades Taiwan',
    'China able to blockade Taiwan, report says',
    'Until China attacks Taiwan, US stays vague',
    'Unless China attacks Taiwan, Tokyo will not act',
    'Tokyo to join if China attacks Taiwan',
    'Once China invades Taiwan, it is too late, Lai says',
    'China attacks Taiwan online with fake news',
    'China, Taiwan war of words',
    'China strikes Taiwan from map app',
    'China seizes on Taiwan split',
    'If Taiwan comes under attack, Chinese missiles would strike first',
    'When Taiwan is under attack: how Chinese missiles strike',
]
for h in NOT_AN_ATTACK:
    check('no attack: ' + h, level(h) < 4, True)
live = [art(NOT_AN_ATTACK[0], 'The Hill'), art("Taiwan condemns China's maritime operations in waters to its east", 'Focus Taiwan'),
        art('Taiwan Coast Guard drives 4 Chinese ships from Kinmen waters', 'Taiwan News')]
check('the scan of Dec 31, 2:41 PM ET: L3', M.read_actors('china', live)['pla_operational']['level'], 3)
for tr, k in (('china', 'pla_operational'), ('taiwan', 'pla_pressure')):
    for heads, want in ((['China attacks Taiwan', 'China launches invasion of Taiwan'], 'corroborated'), (['China attacks Taiwan'], None), (['Taiwan detects 61 Chinese military aircraft near island'] * 2, None)):
        ar = {k: {'level': 0}}
        M.apply_actor_cooccurrence(tr, [art(h, o) for h, o in zip(heads, ('Reuters', 'BBC'))], ar)
        check('%s, %d outlet(s), marked as confirmed: %s' % (tr, len(heads), heads[0]), ar[k].get('evidence'), want)
print('\n%d failed' % len(fails)); sys.exit(1 if fails else 0)
