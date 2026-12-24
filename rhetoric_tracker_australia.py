"""
rhetoric_tracker_australia.py -- Australia Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- Asia backend -- built Dec 24 2026

Runs on the shared engine (asia_rhetoric_engine.py 1.1.0+). This file is the CONFIG.

THE SO WHAT (why Australia matters)
  Local:    a rich, stable democracy whose old two-party order is breaking up,
            with migration as the argument that is breaking it.
  Regional: the biggest donor and the main security partner in the Pacific
            islands, which is where Australia and China compete most directly.
  Global:   it digs up about half of the world's traded iron ore, ships gas that
            Japan and South Korea run on, mines much of the lithium, and hosts
            the US bases and the submarine plan that a Pacific war would lean on.
  The unasked question: Australia earns its living from China and buys its
            safety from the United States. What does it do on the day one of
            them makes it choose? And if its way of sending migrants to a small
            island becomes Europe's way too, who decides what that is worth?

ACTORS (7) -> VECTORS (7)
  china       china_trade
  military    china_navy
  pacific     pacific_islands
  alliance    us_alliance
  resources   mines_gas
  migration   migration        (same id as the Honduras and Bolivia trackers, so
                                the two migration lanes can be read side by side)
  governance  politics_security

LEVEL RULES (engine + level_gate, the house rule)
  News volume alone tops out at L2. L3 needs an event confirmed by 2+ separate
  outlets in the last week, in their headlines. Cap L4.
  Every event below is a RULE: who, did what, to whom, all in one headline or
  one sentence that also names Australia (or something only Australia has). So:
  * China pressing Taiwan or Japan does not move Australia's level.
  * A story that mentions Australia in passing does not move it either.
  * A US tariff that is only RECOMMENDED is L2, a warning. So is doubt about
    the submarine plan. An order that ends the plan is L3.
  * A dangerous act against an Australian ship or aircraft is L3.
  * A poll is L1, however striking. Market falls top out at L2.

SPOKES
  spoke:us:australia     us_spokes.py (shared), from the same articles
  spoke:china:australia  hub_spokes.py (shared), evidence that names both sides

LANGUAGE: English. Articles about the Pacific also come from RNZ Pacific.

Dated facts (read Dec 24 2026; re-verify ~Feb 2027):
  * 24 Dec 2026: the US International Trade Commission recommended tariffs of
    12.5% on the first 77,000 tonnes of lamb a year, 22% above that and 30%
    above 114,000 tonnes. The report goes to President Trump on 11 Jan 2027, a
    decision is expected in March (ABC News). Most Australian goods already
    face 12.5%.
  * AUKUS: Australia is to buy three in-service Virginia-class submarines, the
    first due in 2032 (Foreign Policy, 3 Dec 2026). The Congressional Budget
    Office said in Nov 2026 that selling them without replacements could
    shrink the US attack fleet until 2053. The US builds about 1.1 a year.
  * About 2,000 US Marines rotate through Darwin, back in early 2027 (USNI
    News, 27 Oct 2026). A US and UK submarine rotation at HMAS Stirling is to
    be set up from late 2027.
  * Darwin port: leased to China's Landbridge for 99 years in 2015. Beijing
    opened a formal trade-agreement dispute on 18-19 Nov 2026; the prime
    minister says the port will be back in Australian hands before the next
    election (ABC News).
  * China: 30% of goods and services exports in 2024 (DFAT). Beef over the
    205,000-tonne 2026 quota has paid 55% since 20 Jun; the 2027 quota is
    209,000 tonnes from 1 Jan (Trade and Investment Queensland).
  * Iron ore: Fortescue and China's state buyer CMRG signed a supply deal,
    reported 23-24 Dec 2026, ending a standoff that began in June (GMK Center).
    BHP's deal runs to Jun 2027, Rio Tinto's to May 2028.
  * Pacific: PNG treaty in force since Jul 2026; Fiji and Vanuatu treaties in
    force since Nov 2026; Solomon Islands treaty signed 25 Nov 2026, A$740m
    (ABC News). Fiji votes in Feb 2027. China fired a missile from a submarine
    into the Pacific in Jul 2026.
  * Resources and Energy Quarterly, Dec 2026: exports forecast at A$429.5bn in
    2026-27; Australia ships 51% of traded iron ore; China takes 73% of the
    world's iron ore imports. 20% of gas must be kept for home use from 2028.
  * Migration: net migration 286,000 in 2025-26, down from 538,000 in 2022-23
    (ABS, 18 Dec 2026). Naoero (Nauru's official name since Jul 2026) is paid
    up to A$2.5bn over 30 years to take about 350 people (AFP, 8 Dec 2026).
  * Politics: One Nation 26, Coalition 26, Labor 25 in Newspoll, 14 Dec 2026.
    Next federal election due by May 2028.

Asifah does not make its own predictions. This tracker reads what open
sources report, to help inform geopolitical analysts.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

from asia_rhetoric_engine import CountryRhetoricTracker
from asia_migration_watch import migration_read

try:
    from us_spoke_countries import COUNTRIES as _US_LINES
    _US_WHY = _US_LINES['australia']['why']
except Exception:
    _US_WHY = 'Australia is a treaty ally that hosts US Marines, submarines and a key listening post.'

VERSION = '1.0.0'

# Words that mean the headline or sentence is about Australia. Everything here is Australian and nothing else.
_AU = [
    'australia', "australia's", 'australian', 'australians', 'aussie', 'aussies', 'canberra', 'albanese', 'penny wong',
    'richard marles', 'marles', 'federal labor', 'angus taylor', 'pauline hanson', 'one nation', 'newspoll', 'aukus', 'pine gap', 'hmas',
    'hmas stirling', 'raaf', 'asio', 'darwin port', 'port of darwin', 'port darwin', 'landbridge', 'nzyq', 'asx', 'asx 200',
    'rba', 'reserve bank of australia', 'bhp', 'rio tinto', 'fortescue', 'lynas', 'iluka', 'woodside', 'santos', 'pilbara',
    'queensland', 'western australia', 'northern territory', 'new south wales', 'nsw', 'tasmania', 'sydney', 'melbourne',
    'brisbane', 'darwin', 'adelaide', 'christmas island', 'bondi',
]
_CHINA = ['china', "china's", 'chinese', 'beijing', "beijing's", 'xi jinping', 'pla', 'pla navy', 'cmrg', 'mofcom']
_US = ['us', 'u.s.', 'united states', 'america', 'american', 'americans', 'trump', "trump's", 'washington', 'pentagon',
       'hegseth', 'colby', 'white house', 'us navy', 'u.s. navy', 'congress', 'ustr', 'usitc', 'marines', 'aukus', 'pine gap']
_PACIFIC = ['pacific island', 'pacific islands', 'pacific nations', 'pacific leaders', 'pacific islands forum', 'solomon islands',
            'solomons', 'honiara', 'papua new guinea', 'png', 'port moresby', 'bougainville', 'fiji', 'suva', 'vanuatu',
            'port vila', 'nauru', 'naoero', 'kiribati', 'tuvalu', 'tonga', 'samoa', 'cook islands', 'palau', 'micronesia',
            'marshall islands', 'timor-leste', 'east timor']
_AU_FORCE = ['australian navy', 'australian warship', 'australian warships', 'australian frigate', 'australian destroyer',
             'australian aircraft', 'australian military', 'australian defence force', 'australian helicopter', 'australian pilot',
             'australian pilots', 'australian plane', 'australian patrol', 'australian air force', 'australian troops',
             'australian soldiers', 'australian jet', 'raaf', 'hmas', 'adf', 'p-8', 'poseidon', 'seahawk']
_PAST = ['anniversary', 'last year', 'a year ago', 'years ago', 'years after', 'decade ago', 'history of', 'timeline',
         'in 2020', 'in 2021', 'in 2022', 'in 2023', 'in 2024', 'in 2025', 'explainer', 'quiz', 'year in review']
_LIFTED = ['lift*', 'remov*', 'end ban', 'ends ban', 'ends tariff*', 'eases', 'easing', 'drops tariff*', 'scrap*', 'resum*', 'averted']

ACTORS = {
    'china_trade': {
        'name': 'China: Trade, Iron Ore & Darwin Port', 'flag': '🇨🇳', 'icon': '🚢', 'vector': 'china',
        'role': 'Beijing as the customer that buys close to a third of what Australia sells, and as a source of pressure: a state '
                'buyer that bargains for all the steel mills at once, beef quotas, curbs on rare earths, and a legal fight over the '
                'port of Darwin',
        'baseline': 40,
        'keywords': ['trade', 'tariff*', 'quota', 'quotas', 'exports', 'imports', 'exporters', 'iron ore', 'beef', 'wine', 'barley',
                     'lobster*', 'coal', 'rare earth*', 'critical minerals', 'steelmakers', 'steel mills', 'cmrg',
                     'china mineral resources', 'landbridge', 'darwin port', 'port of darwin', 'investment', 'sanction*',
                     'coercion', 'ambassador', 'yuan', 'diplomatic'],
        'requires_any': _CHINA + ['landbridge'],
        'tripwires': [
            ('china_trade_bar_au', 2, [
                {'all': [_CHINA, ['ban', 'bans', 'banned', 'halts', 'halted', 'suspends', 'suspended', 'blocks', 'blocked',
                                  'restricts', 'restricted', 'imposes', 'imposed', 'slaps', 'blacklists', 'curbs imports',
                                  'anti-dumping', 'raises tariff*', 'new tariff*'],
                         ['beef', 'wine', 'barley', 'coal', 'lobster*', 'cotton', 'timber', 'iron ore', 'lng', 'copper', 'wheat',
                          'canola', 'imports', 'exports', 'goods', 'exporters', 'abattoir*', 'meatworks', 'miners']],
                 'not': _LIFTED + _PAST}]),
            ('ore_squeeze_au', 2, [
                {'all': [['cmrg', 'china mineral resources', 'chinese steelmakers', 'chinese mills', 'chinese steel mills',
                          'chinese buyer*', 'state buyer', 'state-backed buyer', 'beijing'],
                         ['ban', 'bans', 'halt', 'halts', 'stop buying', 'stops buying', 'told mills', 'tells mills', 'orders mills',
                          'blocks', 'hold up', 'standoff', 'boycott*', 'refuses'],
                         ['iron ore', 'bhp', 'rio tinto', 'fortescue', 'fines', 'jimblebar']],
                 'not': ['ends', 'ending', 'ended', 'end', 'resolve*', 'concludes', 'concluded', 'deal', 'agreement'] + _PAST}]),
            ('darwin_port_fight_au', 2, [
                {'all': [['darwin port', 'port of darwin', 'port darwin', 'landbridge'],
                         ['dispute', 'arbitration', 'sues', 'lawsuit', 'legal action', 'retaliat*', 'forced sale', 'seize*',
                          'compulsor*', 'terminate*', 'countermeasure*', 'takes back', 'legislat*', 'rejects']],
                 'not': _PAST}]),
            ('china_retaliation_au', 3, [
                {'headline': True, 'all': [_CHINA, ['retaliat*', 'countermeasure*', 'punitive', 'punish*', 'reprisal*', 'in response to', 'sanction*'],
                         ['imposes', 'imposed', 'announces', 'announced', 'halts', 'halted', 'bans', 'banned', 'suspends', 'suspended',
                          'slaps', 'hits', 'sanctions'],
                         ['australia', "australia's", 'australian', 'canberra']],
                 'not': _LIFTED + _PAST + ['taiwan', 'japan', 'japanese', 'european', 'eu', 'us tariffs', 'russia*', 'iran*']}]),
            ('china_thaw_au', 1, [
                {'all': [_CHINA, ['lifts', 'lifted', 'removes', 'removed', 'drops', 'ends', 'resumes', 'eases', 'reopens', 'raises quota'],
                         ['ban', 'bans', 'tariff*', 'quota', 'restriction*', 'dut*', 'standoff', 'imports', 'suspension*']],
                 'not': _PAST},
                {'all': [['fortescue', 'bhp', 'rio tinto', 'iron ore'], ['cmrg', 'china*', 'chinese'],
                         ['deal', 'agreement', 'contract', 'supply pact'],
                         ['signs', 'signed', 'strikes', 'reaches', 'reached', 'ends', 'ending', 'ended', 'concludes', 'resolve*', 'seals']],
                 'not': _PAST}]),
        ],
    },
    'china_navy': {
        'name': 'China: Ships, Aircraft & Spying', 'flag': '🇨🇳', 'icon': '⚓', 'vector': 'military',
        'role': 'Chinese warships in the waters around Australia, close calls with Australian ships and aircraft, missile tests into '
                'the Pacific, and spying and hacking cases',
        'baseline': 15,
        'keywords': ['warship*', 'navy', 'naval', 'flotilla', 'task group', 'frigate', 'destroyer', 'submarine*', 'aircraft carrier',
                     'helicopter', 'flares', 'sonar', 'intercept*', 'unsafe', 'live-fire', 'live fire', 'missile*', 'research ship',
                     'spy ship', 'coast guard', 'military', 'south china sea', 'taiwan strait', 'cyber*', 'hack*', 'espionage',
                     'spy', 'spies', 'spying', 'foreign interference', 'surveillance'],
        'requires_any': _CHINA,
        'tripwires': [
            ('china_ships_au', 2, [
                {'all': [_CHINA, ['warship*', 'task group', 'naval group', 'flotilla', 'navy ships', 'research ship', 'research vessel',
                                  'spy ship', 'aircraft carrier', 'nuclear submarine', 'live-fire', 'live fire'],
                         ['off australia*', 'off the coast', 'off the australian', 'off queensland', 'off sydney', 'off perth',
                          'near australia*', 'towards australia*', 'around australia*', 'circumnavigat*', 'tasman sea', 'coral sea',
                          'australian waters', "australia's exclusive economic zone", 'kilometres off', 'nautical miles off']],
                 'not': _PAST}]),
            ('china_missile_pacific_au', 2, [
                {'all': [_CHINA, ['missile', 'missiles', 'icbm', 'ballistic'], ['pacific', 'solomon islands', 'nauru', 'naoero', 'tuvalu'],
                         ['test*', 'fires', 'fired', 'launch*', 'splash*']],
                 'not': _PAST + ['in july']}]),
            ('china_spy_case_au', 2, [
                {'all': [_CHINA, ['charged', 'arrested', 'arrests', 'accuses', 'accused', 'blames', 'blamed', 'attributes', 'expels',
                                  'hacked', 'breached', 'convicted'],
                         ['spy*', 'espionage', 'foreign interference', 'cyber*', 'hack*', 'state-backed']],
                 'not': _PAST}]),
            ('unsafe_encounter_au', 3, [
                {'headline': True, 'all': [_CHINA, ['flares', 'unsafe', 'dangerous*', 'sonar', 'laser', 'collid*', 'collision', 'rammed', 'near miss',
                                  'near-miss', 'warning shots'],
                         _AU_FORCE],
                 'not': _PAST + ['philippine*', 'in march', 'in february', 'in october', 'previous', 'similar incidents']}]),
            ('china_attack_au', 4, [
                {'headline': True, 'all': [_CHINA, ['opens fire', 'opened fire', 'fired on', 'fires on', 'shoots down', 'shot down', 'sinks', 'sank'],
                         _AU_FORCE],
                 'not': _PAST + ['war game*', 'wargame*', 'simulat*', 'exercise', 'drill', 'scenario']}]),
        ],
    },
    'pacific_islands': {
        'name': 'The Contest for the Pacific Islands', 'flag': '🏝️', 'icon': '🏝️', 'vector': 'pacific',
        'role': 'Security treaties with Papua New Guinea, Fiji, Vanuatu, Solomon Islands, Tuvalu and Naoero, the money and policing that '
                'come with them, and what China offers the same governments',
        'baseline': 15,
        'keywords': ['treaty', 'treaties', 'pact', 'security', 'police', 'policing', 'agreement', 'deal', 'aid', 'funding', 'base',
                     'bases', 'alliance', 'china', 'chinese', 'beijing', 'influence', 'election', 'minister', 'visit*', 'troops',
                     'navy', 'patrol*', 'port', 'wharf', 'undersea cable*', 'submarine cable*', 'recogni*', 'taiwan', 'climate',
                     'development', 'labour scheme', 'labour mobility'],
        'requires_any': _PACIFIC,
        'tripwires': [
            ('china_foothold_au', 3, [
                {'headline': True, 'all': [_CHINA, _PACIFIC, ['signs', 'signed', 'agrees to', 'agreed to', 'grants', 'granted', 'opens', 'opened', 'secures', 'wins'],
                         ['naval base', 'military base', 'security pact', 'security agreement', 'security deal', 'policing deal',
                          'policing agreement', 'police deal', 'defence pact', 'defence agreement', 'port deal', 'airstrip']],
                 'not': _PAST + ['bars', 'barred', 'rules out', 'ruled out', 'counter*', 'rival*', 'checks', 'setback', 'blow to',
                                 'treaty with australia', 'australia signs', 'australia signed', 'not renew*']}]),
            ('pacific_rift_au', 2, [
                {'all': [_PACIFIC, ['suspends', 'suspended', 'cancels', 'cancelled', 'scraps', 'scrapped', 'rejects', 'rejected', 'expels',
                                    'expelled', 'pulls out', 'withdraws', 'tears up', 'freezes', 'delays', 'delayed', 'stalls'],
                         ['treaty', 'pact', 'agreement', 'deal', 'police', 'funding', 'visit', 'diplomat*', 'talks'],
                         ['australia', "australia's", 'australian', 'canberra']],
                 'not': _PAST + ['with china', 'china pact', 'china deal', 'icc']}]),
            ('pacific_unrest_au', 2, [
                {'all': [_PACIFIC, ['riot*', 'unrest', 'coup', 'state of emergency', 'mutiny', 'looting', 'tribal fighting'],
                         ['australia', "australia's", 'australian', 'canberra']],
                 'not': _PAST}]),
            ('pacific_pact_au', 1, [
                {'all': [_PACIFIC, ['signs', 'signed', 'sign', 'inks', 'ratif*', 'enters into force', 'comes into force', 'takes effect'],
                         ['treaty', 'pact', 'alliance', 'agreement'],
                         ['australia', "australia's", 'australian', 'canberra']],
                 'not': _PAST + ['suspend*', 'scrap*', 'reject*']}]),
        ],
    },
    'us_alliance': {
        'name': 'US Alliance: Submarines, Bases & Tariffs', 'flag': '🇺🇸', 'icon': '🛡️', 'vector': 'alliance',
        'role': 'The plan to buy nuclear-powered submarines (AUKUS), the submarine base at HMAS Stirling, US Marines in Darwin, the '
                'Pine Gap listening post, and the US tariffs that sit awkwardly beside all of it',
        'baseline': 45,
        'keywords': ['aukus', 'submarine*', 'virginia-class', 'virginia class', 'hmas stirling', 'marines', 'darwin', 'pine gap',
                     'tindal', 'b-52', 'bombers', 'alliance', 'anzus', 'tariff*', 'defence spending', 'defense spending',
                     'section 301', 'section 232', 'troops', 'missiles', 'quad', 'hormuz', 'force posture', 'trade deal',
                     'critical minerals', 'usitc', 'safeguard'],
        'requires_any': _US,
        'tripwires': [
            ('us_tariff_au', 2, [
                {'all': [_US, ['tariff', 'tariffs', 'duties', 'levy', 'safeguard'],
                         ['raises', 'raise', 'raising', 'imposes', 'imposed', 'hits', 'slaps', 'hikes', 'doubles', 'new', 'higher', 'fresh',
                          'recommend', 'recommends', 'recommended', 'recommending', 'increasing', 'increase', 'threat*', 'faces', '30%', '25%', '50%'],
                         ['australia', "australia's", 'australian', 'aussie', 'albanese', 'canberra']],
                 'not': _PAST + ['exempt*', 'cuts tariff*', 'lifts tariff*', 'on china', 'on chinese', 'tariff refund*']}]),
            ('aukus_doubt_au', 2, [
                {'all': [['aukus', 'submarine deal', 'submarine program', 'submarine plan', 'nuclear submarine*', 'virginia-class',
                          'virginia class'],
                         ['delay*', 'shortfall', 'doubt*', 'behind schedule', 'warn*', 'weaken*', 'blowout', 'shrink*', 'at risk',
                          'not enough', 'may never', 'gap', 'under review', 'worsen']],
                 'not': _PAST + ['korea could', 'china warns', 'beijing warns', 'insists', 'vows', 'easily', 'fulfil', 'fulfill', 'will be met',
                                 'keep promise', 'reassur*', 'on track', 'dismiss*', 'plays down', 'rejects']}]),
            ('us_war_ask_au', 2, [
                {'all': [_US, ['asks', 'asked', 'urges', 'urged', 'demands', 'demanded', 'presses', 'pressed', 'calls on', 'requests',
                               'tells', 'told'],
                         ['australia', 'canberra', 'albanese'],
                         ['warship*', 'troops', 'defence spending', 'defense spending', 'taiwan', 'hormuz', '3.5%', '3.5 per cent',
                          '5% of gdp', 'commit*']],
                 'not': _PAST + ['fan*', 'tourist*']}]),
            ('aukus_ended_au', 3, [
                {'headline': True, 'all': [['us', 'u.s.', 'united states', 'pentagon', 'trump', 'washington', 'congress', 'white house', 'australia', 'canberra'],
                         ['cancels', 'cancelled', 'scraps', 'scrapped', 'withdraws from', 'pulls out of', 'walks away from', 'ends', 'terminates',
                          'halts', 'blocks', 'suspends'],
                         ['aukus', 'submarine sale', 'submarine deal', 'submarine transfer', 'virginia-class', 'submarine program']],
                 'not': _PAST + ['call*', 'greens', 'activist*', 'protest*', 'petition', 'report', 'review', 'doubt*', 'french', 'france']}]),
            ('base_attacked_au', 4, [
                {'headline': True, 'all': [['pine gap', 'hmas stirling', 'tindal', 'darwin', 'north west cape', 'us marines'],
                         ['missile strike', 'missile attack', 'bombed', 'drone strike', 'drone attack', 'sabotaged', 'explosion at base'],
                         ['base', 'facility', 'pine gap', 'hmas stirling', 'barracks', 'marines']],
                 'not': _PAST + ['target', 'japanese', '1942', 'wwii', 'war ii', 'iran*', 'exercise', 'drill', 'protest*', 'bombing of darwin']}]),
            ('us_step_up_au', 1, [
                {'all': [['aukus', 'submarine*', 'virginia-class', 'uss', 'marine rotational force', 'stirling'],
                         ['arrives', 'arrived', 'approve*', 'certif*', 'transfers', 'readies', 'milestone', 'begins rotation',
                          'established', 'on track', 'full steam ahead', 'signs', 'signed'],
                         ['us', 'u.s.', 'aukus', 'uss', 'american', 'marines', 'pentagon']],
                 'not': _PAST + ['delay*', 'warn*', 'doubt*']}]),
        ],
    },
    'mines_gas': {
        'name': 'Iron Ore, Gas, Lithium & Rare Earths', 'flag': '⛏️', 'icon': '⛏️', 'vector': 'resources',
        'role': 'What Australia digs up and ships: about half of the world\'s traded iron ore, gas for Japan, South Korea and China, a large '
                'share of the world\'s lithium, and one of the few rare earth supply chains outside China',
        'baseline': 105,
        'keywords': ['iron ore', 'lng', 'gas exports', 'gas reservation', 'gas', 'lithium', 'spodumene', 'rare earth*',
                     'critical minerals', 'uranium', 'coal', 'copper', 'bauxite', 'gold miners', 'miners', 'mining', 'bhp', 'rio tinto',
                     'fortescue', 'lynas', 'iluka', 'woodside', 'santos', 'pilbara', 'asx', 'asx 200', 'australian shares',
                     'australian dollar', 'aussie dollar', 'rba', 'reserve bank'],
        'tripwires': [
            ('lng_supply_au', 2, [
                {'all': [['lng', 'gas plant', 'gas export*', 'gorgon', 'wheatstone', 'north west shelf', 'ichthys', 'gladstone', 'woodside', 'santos'],
                         ['outage*', 'strike action', 'strike halts', 'strike at', 'strikes at', 'strike disrupts', 'strike threat*', 'strike vote*',
                          'workers strike', 'go on strike', 'to strike', 'on strike', 'industrial action', 'walkout*', 'halt', 'halts', 'halted', 'shut', 'shuts', 'shutdown', 'force majeure', 'evacuat*',
                          'export ban', 'export curb*', 'export control*', 'export limit*']],
                 'not': _PAST + ['strikes deal', 'strike deal', 'to strike a', 'to strike deal', 'strike price', 'averted', 'called off', 'in march', 'iran*', 'qatar*']}]),
            ('ore_shock_au', 2, [
                {'all': [['iron ore', 'lithium', 'spodumene'],
                         ['plunge*', 'slump*', 'tumbl*', 'crash*', 'collaps*', 'sinks', 'lowest', 'halts exports', 'port closure',
                          'ports closed', 'ports shut', 'derail*', 'mine closure*', 'mothball*']],
                 'not': _PAST + ['rebound*', 'recover*', 'rallies', 'rises', 'higher']}]),
            ('market_plunge_au', 2, [
                {'all': [['asx', 'asx 200', 'australian shares', 'australian stocks', 'australian dollar', 'aussie dollar'],
                         ['plunge*', 'tumbl*', 'sinks', 'crash*', 'slump*', 'dives', 'wiped', 'wipes', 'worst day', 'lowest since']],
                 'not': _PAST + ['share price', 'shares in']}]),
        ],
    },
    'migration': {
        'name': 'Migration: Naoero, Boats & the Numbers', 'flag': '🧳', 'icon': '🧳', 'vector': 'migration',
        'role': 'People sent to Naoero (Nauru), boats turned back at sea, court rulings on detention, how many people move to Australia '
                'each year, and the governments in Europe that study its model',
        'baseline': 18,
        'keywords': ['migration', 'migrant*', 'immigration', 'asylum*', 'refugee*', 'nzyq', 'nauru', 'naoero', 'offshore processing',
                     'offshore detention', 'detention', 'deport*', 'border force', 'boat arrivals', 'people smuggl*', 'visa', 'visas',
                     'international students', 'christmas island', 'manus', 'return hub*', 'rwanda', 'third country'],
        'tripwires': [
            ('mass_deportation_step', 2, [
                {'all': [['nzyq', 'deport*', 'removed', 'sends', 'sent', 'flown', 'transferred', 'transfers'],
                         ['nauru', 'naoero', 'third country', 'mass deportation*'],
                         ['first', 'more', 'another', 'group', 'men', 'people', 'flight', 'flights', 'plane', 'dozens', 'hundreds', 'mass']],
                 'not': _PAST + ['cricket*', 'aid', 'chinese asylum seekers']}]),
            ('boat_arrival_au', 2, [
                {'all': [['asylum seeker*', 'boat', 'boats', 'people smuggl*', 'unauthorised arrival*'],
                         ['intercepted', 'arrived', 'arrive', 'arrives', 'landed', 'turned back', 'turnback*', 'found on'],
                         ['asylum*', 'smuggl*', 'border force', 'christmas island', 'unauthorised', 'migrants']],
                 'not': _PAST + ['yacht', 'sydney to hobart', 'cocaine', 'drugs']}]),
            ('court_ruling_migration_au', 2, [
                {'all': [['high court', 'federal court', 'court'],
                         ['rules', 'ruled', 'ruling', 'strikes down', 'struck down', 'blocks', 'blocked', 'upholds', 'upheld', 'unlawful'],
                         ['nzyq', 'nauru', 'naoero', 'immigration detention', 'offshore', 'deport*', 'asylum*', 'ankle bracelet*']],
                 'not': _PAST}]),
            ('nauru_harm_au', 2, [
                {'all': [['nauru', 'naoero', 'offshore detention', 'offshore processing', 'immigration detention', 'christmas island'],
                         ['dies', 'died', 'death', 'hunger strike', 'riot*', 'assault*', 'abuse*', 'medical neglect']],
                 'not': _PAST + ['inquest']}]),
            ('third_country_deal', 2, [
                {'all': [['third-country', 'third country', 'resettlement', 'deportees', 'nzyq', 'non-citizens'],
                         ['deal', 'agreement', 'pact', 'memorandum'],
                         ['signs', 'signed', 'announces', 'announced', 'agrees', 'agreed', 'strikes', 'new', 'expands', 'releases']],
                 'not': _PAST}]),
            ('europe_copies_au', 1, [
                {'all': [['australian model', 'australian-style', 'australia-style', 'nauru model', 'nauru-style', 'like australia',
                          "australia's offshore", 'pacific solution'],
                         ['europe*', 'eu', 'denmark', 'danish', 'germany', 'netherlands', 'uk', 'britain', 'rwanda', 'return hub*',
                          'italy', 'greece', 'austria']]}]),
        ],
    },
    'politics_security': {
        'name': 'Politics & Security at Home', 'flag': '🇦🇺', 'icon': '🏛️', 'vector': 'governance',
        'role': 'Prime Minister Anthony Albanese\'s Labor government, the Coalition under Angus Taylor, the rise of Pauline Hanson\'s One '
                'Nation, and the terrorism threat since the Bondi attack',
        'baseline': 45,
        'keywords': ['albanese', 'labor', 'coalition', 'liberal party', 'liberals', 'nationals', 'one nation', 'hanson', 'angus taylor',
                     'newspoll', 'poll', 'polls', 'polling', 'by-election', 'federal election', 'prime minister', 'parliament',
                     'leadership', 'terror*', 'asio', 'extremis*', 'antisemit*', 'royal commission', 'neo-nazi*', 'protest*'],
        'requires_any': ['albanese', 'labor', 'coalition', 'liberal*', 'nationals', 'one nation', 'hanson', 'taylor', 'newspoll',
                         'federal', 'parliament', 'prime minister', 'canberra', 'terror*', 'asio', 'extremis*', 'antisemit*',
                         'royal commission', 'neo-nazi*'],
        'tripwires': [
            ('terror_attack_au', 3, [
                {'headline': True, 'all': [['terror*', 'mass shooting', 'bombing', 'car ramming', 'mass stabbing'],
                         ['kills', 'killed', 'dead', 'wounded', 'injured'],
                         ['attack', 'shooting', 'bombing', 'ramming', 'stabbing'],
                         ['sydney', 'melbourne', 'brisbane', 'perth', 'adelaide', 'canberra', 'darwin', 'hobart', 'queensland', 'nsw',
                          'victoria', 'tasmania', 'in australia', "australia's", 'synagogue', 'mosque']],
                 'not': _PAST + ['condemn*', 'mourn*', 'overseas', 'abroad', 'bondi', 'royal commission', 'memorial', 'survivor*', 'inquest', 'trial', 'sentenced', 'commemorat*',
                                 'one year', 'first anniversary', 'vigil', 'christchurch', 'road', 'crash*', 'gaza', 'israel*', 'since the',
                                 'plot', 'report']}]),
            ('terror_plot_au', 2, [
                {'all': [['police', 'asio', 'afp', 'counter-terror*', 'counterterror*'],
                         ['foil*', 'charged', 'charge', 'arrest*', 'raid*', 'thwart*'],
                         ['terror*', 'extremis*', 'islamic state', 'isis', 'neo-nazi*', 'bomb*']],
                 'not': _PAST}]),
            ('threat_level_au', 2, [
                {'all': [['terror* threat level', 'terrorism threat level', 'terror threat level', 'threat level'],
                         ['raises', 'raised', 'lifts', 'lifted to', 'upgraded'], ['terror*', 'asio']],
                 'not': _PAST + ['remains']}]),
            ('leader_ousted_au', 2, [
                {'all': [['albanese', 'prime minister'],
                         ['ousted', 'resigns', 'resigned', 'steps down', 'toppled', 'leadership spill', 'loses leadership', 'dumped',
                          'no-confidence']],
                 'not': _PAST + ['israel*', 'japan*', 'japanese', 'british', 'uk', 'minister resigns', 'if', 'calls for', 'solomon*', 'fiji*',
                                 'vanuatu*', 'papua*']}]),
            ('election_called_au', 2, [
                {'all': [['federal election', 'early election', 'snap election'], ['calls', 'called', 'sets date', 'announces', 'triggers'],
                         ['albanese', 'prime minister', 'australia*']],
                 'not': _PAST + ['fiji*', 'solomon*', 'japan*']}]),
            ('one_nation_poll_au', 1, [
                {'all': [['one nation', 'hanson'],
                         ['poll', 'polls', 'newspoll', 'primary vote', 'superpoll', 'survey'],
                         ['leads', 'lead', 'ahead', 'record', 'outpoll*', 'trails', 'overtake*', 'surge*', 'tops', 'highest']]},
                {'all': [['labor'], ['poll', 'polls', 'newspoll', 'primary vote', 'polling'],
                         ['record low', 'all-time low', 'new low', 'lowest', 'trails', 'slump*', 'little joy']]}]),
        ],
    },
}

VECTORS = {
    'china': {'name': 'China: Trade, Iron Ore & Darwin Port', 'plain': 'trade with China', 'actors': ['china_trade']},
    'military': {'name': 'China: Ships, Aircraft & Spying', 'plain': 'China\'s ships, aircraft and spying', 'actors': ['china_navy']},
    'pacific': {'name': 'The Contest for the Pacific Islands', 'plain': 'the Pacific islands', 'actors': ['pacific_islands']},
    'alliance': {'name': 'US Alliance: Submarines, Bases & Tariffs', 'plain': 'the US alliance and tariffs',
                 'actors': ['us_alliance']},
    'resources': {'name': 'Iron Ore, Gas, Lithium & Rare Earths', 'plain': 'mining and gas', 'actors': ['mines_gas']},
    'migration': {'name': 'Migration: Naoero, Boats & the Numbers', 'plain': 'migration', 'actors': ['migration']},
    'governance': {'name': 'Politics & Security at Home', 'plain': 'politics and security at home', 'actors': ['politics_security']},
}

RED_LINES = [
    {'id': 'attack', 'label': 'Chinese forces fire on an Australian ship or aircraft, or a base on Australian soil is attacked',
     'tripwires': ['china_attack_au', 'base_attacked_au'],
     'why': ('Australia, the US and New Zealand signed the ANZUS treaty in 1951. An armed attack on Australian forces in the Pacific '
             'would bring Washington into the question the same day.')},
    {'id': 'unsafe', 'label': 'A dangerous close call between Chinese and Australian forces', 'tripwires': ['unsafe_encounter_au'],
     'why': ('It has happened in 2023, 2024, 2025 and March 2026, with flares, sonar and close flying. Each one ends with a protest. '
             'The risk is the time it ends with a death.')},
    {'id': 'foothold', 'label': 'China gains a base or a security pact in the Pacific islands', 'tripwires': ['china_foothold_au'],
     'why': ('Australia signed treaties with four Pacific neighbours in 2025 and 2026 largely to prevent this. A Chinese base there would '
             'sit between Australia and the United States.')},
    {'id': 'retaliation', 'label': 'China punishes Australia through trade', 'tripwires': ['china_retaliation_au'],
     'why': ('Beijing did it in 2020 with barley, wine, beef, coal and lobster. The fight over the port of Darwin, which the government '
             'has promised to take back, is the likeliest trigger now.')},
    {'id': 'aukus', 'label': 'The US ends or blocks the submarine sale', 'tripwires': ['aukus_ended_au'],
     'why': ('Australia has announced no other plan to replace its ageing submarines. Losing this one could leave it without modern boats for years and '
             'raise doubts about US promises in Tokyo, Seoul and Taipei.')},
    {'id': 'terror', 'label': 'A mass-casualty attack inside Australia', 'tripwires': ['terror_attack_au'],
     'why': ('The Bondi attack of December 2025 changed gun laws, policing and the argument over migration. The official threat level '
             'was still "probable" in December 2026.')},
]
GREEN_LINES = [
    {'id': 'china_thaw', 'label': 'China eases a trade barrier or settles a price fight', 'tripwires': ['china_thaw_au'],
     'why': ('China buys close to a third of Australia\'s exports. A settled price fight steadies the biggest single trade flow in the '
             'region.')},
    {'id': 'pacific_pact', 'label': 'Australia and a Pacific neighbour sign or start a treaty', 'tripwires': ['pacific_pact_au'],
     'why': 'Each treaty makes it harder for an outside power to win a base close to Australia, provided the promised money arrives.'},
    {'id': 'us_step', 'label': 'The submarine plan or the US presence moves forward', 'tripwires': ['us_step_up_au'],
     'why': 'Real deliveries answer doubts better than statements do. They also tie Australia more closely to any US war in Asia.'},
]

MEANINGS = {
    'china': {
        'plain': ('China buys close to a third of everything Australia sells abroad, iron ore above all. On 23 and 24 December 2026 '
                  'Fortescue and China\'s state buyer were reported to have ended a pricing fight that began in June. A dispute over '
                  'the port of Darwin is still open.'),
        'global': ('One state company, China Mineral Resources Group, now bargains for much of China\'s steel industry. If it can set '
                   'terms for BHP, Rio Tinto and Fortescue, the price of steel everywhere is shaped more by Beijing than by a market.'),
        'not_implied': 'A quota or a price fight is ordinary trade friction. It is not the 2020 campaign, when Beijing hit a list of goods at once.',
    },
    'military': {
        'plain': ('Chinese warships have sailed close to Australia in 2025 and 2026, and a Chinese helicopter flew dangerously near an '
                  'Australian one in March 2026. In July China fired a missile from a submarine into the Pacific.'),
        'global': ('China is showing that its navy can reach waters the US and its allies have treated as safe since 1945. That matters '
                   'for the sea routes that link Japan, Australia and the United States.'),
        'not_implied': 'Sailing in international waters is legal, and Australia\'s own navy sails near China. Presence is not an attack.',
    },
    'pacific': {
        'plain': ('Australia signed or started security treaties with Papua New Guinea, Fiji, Vanuatu and Solomon Islands in 2026. The '
                  'Solomons deal, signed on 25 November, is worth A$740 million and rules out foreign bases.'),
        'global': ('The islands are small, but they sit across the sea routes between Australia and the United States. Whoever may use '
                   'their ports in a crisis can help or slow US forces heading for Asia.'),
        'not_implied': 'Taking Chinese money for a road or a stadium is not choosing a side. Most island governments want offers from both.',
    },
    'alliance': {
        'plain': ('Australia plans to buy three US nuclear-powered submarines, the first due in 2032. About 2,000 US Marines train in '
                  'Darwin each year. On 24 December 2026 a US trade panel recommended higher tariffs on Australian lamb.'),
        'global': ('US shipyards build about one attack submarine a year and need about two, so every boat sold to Australia is one the US Navy '
                   'does not have. Whether the sale goes ahead tells other allies how the US ranks them against its own needs.'),
        'not_implied': 'A tariff fight is not a break in the alliance. The bases, the intelligence sharing and the training carry on.',
    },
    'us_tariffs': {
        'plain': ('Most Australian goods already pay a 12.5% US tariff. On 24 December 2026 a US trade panel recommended 22% to 30% on '
                  'lamb above set amounts, with a decision by President Trump expected in March 2027.'),
        'global': ('Other US allies watch these cases to see whether hosting US forces buys any relief on trade. So far, for '
                   'Australia, it has not.'),
        'not_implied': 'A recommendation is not a tariff. The president can accept it, change it or drop it.',
    },
    'resources': {
        'plain': ('Australia ships about 51% of the world\'s traded iron ore, along with gas, coal and lithium. Government forecasters '
                  'expect A$429.5 billion of resource exports in the year to June 2027, with gas rising and iron ore falling.'),
        'global': ('A stoppage here reaches others fast. Australia supplied 39.7% of Japan\'s liquefied gas in 2025, China\'s '
                   'steel mills run on Pilbara ore, and carmakers need the lithium.'),
        'not_implied': 'A lower iron ore price hurts Canberra\'s budget and helps steel buyers. It is not a supply problem.',
    },
    'migration': {
        'plain': ('Australia sends people who arrive by boat, and some former detainees it cannot deport, to the Pacific island of Naoero '
                  '(Nauru). The second group costs up to A$2.5 billion over 30 years for about 350 people.'),
        'global': ('Five European governments agreed in principle in November 2026 to send rejected asylum seekers to Rwanda. If they do, '
                   'paying a poorer country to take people stops being Australia\'s exception and becomes a common policy.'),
        'not_implied': 'The numbers sent abroad are small. Overall migration is falling: 286,000 net in 2025-26, about half the 2022-23 peak.',
    },
    'governance': {
        'plain': ('Labor governs under Anthony Albanese, but in the 14 December 2026 Newspoll it had 25%, behind One Nation and the '
                  'Coalition on 26% each. The next federal election is due by May 2028.'),
        'global': ('One Nation wants far less migration and is cooler on foreign aid. If it holds that vote, the next government will find it '
                   'harder to pay for the Pacific treaties and to keep a steady line with China.'),
        'not_implied': 'A poll 17 months before an election is due is a mood, not a result.',
    },
}

TRIPWIRE_PLAIN = {
    'china_trade_bar_au': ('a new Chinese barrier to Australian goods', 'economic'),
    'ore_squeeze_au': ('China\'s state buyer holding back iron ore purchases', 'economic'),
    'darwin_port_fight_au': ('the legal fight over the port of Darwin', 'economic'),
    'china_retaliation_au': ('China punishing Australia through trade', 'economic'),
    'china_thaw_au': ('China easing a trade barrier or settling a price fight', 'economic'),
    'china_ships_au': ('Chinese warships close to Australia', 'kinetic'),
    'china_missile_pacific_au': ('a Chinese missile test into the Pacific', 'kinetic'),
    'china_spy_case_au': ('a spying or hacking case linked to China', 'diplomatic'),
    'unsafe_encounter_au': ('a dangerous close call between Chinese and Australian forces', 'kinetic'),
    'china_attack_au': ('Chinese forces firing on Australian forces', 'kinetic'),
    'china_foothold_au': ('China gaining a base or security pact in the Pacific islands', 'diplomatic'),
    'pacific_rift_au': ('a Pacific government stepping back from Australia', 'diplomatic'),
    'pacific_unrest_au': ('unrest in a Pacific neighbour', 'governance'),
    'pacific_pact_au': ('a treaty with a Pacific neighbour', 'diplomatic'),
    'us_tariff_au': ('a US move toward higher tariffs on Australian goods', 'economic'),
    'aukus_doubt_au': ('new doubts about the submarine plan', 'diplomatic'),
    'us_war_ask_au': ('Washington pressing Australia for forces or defence money', 'diplomatic'),
    'aukus_ended_au': ('the submarine sale being ended or blocked', 'diplomatic'),
    'base_attacked_au': ('an attack on a base in Australia', 'kinetic'),
    'us_step_up_au': ('the submarine plan or US presence moving forward', 'diplomatic'),
    'lng_supply_au': ('a stoppage or limit on Australian gas exports', 'economic'),
    'ore_shock_au': ('a sharp fall in iron ore or lithium, or a blocked mine or port', 'economic'),
    'market_plunge_au': ('a sharp fall in Australian shares or the Australian dollar', 'economic'),
    'mass_deportation_step': ('people being sent to Naoero or another country', 'humanitarian'),
    'boat_arrival_au': ('asylum seekers arriving or being turned back by boat', 'humanitarian'),
    'court_ruling_migration_au': ('a court ruling on detention or removal', 'governance'),
    'nauru_harm_au': ('a death or abuse in offshore or immigration detention', 'humanitarian'),
    'third_country_deal': ('a deal to send people to another country', 'diplomatic'),
    'europe_copies_au': ('Europe copying Australia\'s offshore model', 'diplomatic'),
    'terror_attack_au': ('a mass-casualty attack in Australia', 'kinetic'),
    'terror_plot_au': ('a terrorism arrest or a foiled plot', 'governance'),
    'threat_level_au': ('the terrorism threat level being raised', 'governance'),
    'leader_ousted_au': ('the prime minister losing the job', 'governance'),
    'election_called_au': ('a federal election being called', 'governance'),
    'one_nation_poll_au': ('One Nation\'s rise or Labor\'s fall in the polls', 'governance'),
}

TRIPWIRE_MEANING = {tid: ACTORS[a]['vector'] for a in ACTORS for tid, _sev, _p in ACTORS[a]['tripwires']}
TRIPWIRE_MEANING['us_tariff_au'] = 'us_tariffs'

SO_WHAT_RULES = [
    {'tripwires': ['china_attack_au', 'base_attacked_au'], 'weight': 9.5,
     'confirmed': ('Australian forces or a base on Australian soil have come under fire, confirmed by 2+ outlets. Watch whether Washington '
                   'invokes the ANZUS treaty, and what Tokyo and Manila do in the same hours.'),
     'single': 'One outlet reports an attack on Australian forces or a base; not yet corroborated.'},
    {'tripwires': ['terror_attack_au'], 'weight': 8.5,
     'confirmed': ('A mass-casualty attack in Australia is confirmed by 2+ outlets. After Bondi, the political reaction moved to guns, '
                   'policing and migration within days. Expect the same argument, and check facts about the attacker carefully.')},
    {'tripwires': ['aukus_ended_au'], 'weight': 8.0,
     'confirmed': ('The submarine sale has been ended or blocked, confirmed by 2+ outlets. Watch Tokyo and Seoul next: both are deciding '
                   'how much to rely on US promises.')},
    {'tripwires': ['china_foothold_au'], 'weight': 7.8,
     'confirmed': ('China has gained a security foothold in the Pacific islands, confirmed by 2+ outlets. Watch what the agreement lets '
                   'ships and police do, not what it is called, and whether other islands are offered the same.')},
    {'tripwires': ['unsafe_encounter_au'], 'weight': 7.5,
     'confirmed': ('Chinese and Australian forces have had a dangerous close call, confirmed by 2+ outlets. Watch whether Beijing blames '
                   'the crew or the presence itself: the second means it will happen again.')},
    {'tripwires': ['china_retaliation_au'], 'weight': 7.2,
     'confirmed': ('China is punishing Australia through trade, confirmed by 2+ outlets. In 2020 it left iron ore alone because its mills '
                   'needed it. If ore is on the list this time, Beijing believes it can manage without.')},
    {'tripwires': ['us_tariff_au'], 'weight': 6.0,
     'confirmed': ('Higher US tariffs on Australian goods are ordered or proposed, reported by 2+ outlets. The sums are small beside the '
                   'submarine plan. What matters is that being a close ally has not spared Australia.')},
    {'tripwires': ['aukus_doubt_au'], 'weight': 5.8,
     'confirmed': ('New doubts about the submarine plan are reported by 2+ outlets. Look at how many submarines US yards finish each year, '
                   'about 1.1 now against about 2 needed. That number decides the sale more than any speech.')},
    {'tripwires': ['us_war_ask_au'], 'weight': 5.7,
     'confirmed': ('Washington is pressing Australia for forces or defence money, reported by 2+ outlets. In March 2026 Canberra sent an '
                   'aircraft to the Gulf but declined to send a warship. How it answers shows how far the alliance reaches.')},
    {'tripwires': ['china_ships_au', 'china_missile_pacific_au'], 'weight': 5.6,
     'confirmed': ('Chinese forces are active close to Australia or its neighbours, reported by 2+ outlets. Check whether Canberra was '
                   'told in advance. Notice is courtesy; no notice is a message.')},
    {'tripwires': ['china_trade_bar_au', 'ore_squeeze_au', 'darwin_port_fight_au'], 'weight': 5.4,
     'confirmed': ('Trade friction with China is reported by 2+ outlets. One product is a dispute. Several products in the same month, '
                   'with no clear reason given, was the pattern in 2020.')},
    {'tripwires': ['lng_supply_au'], 'weight': 5.5,
     'confirmed': ('Australian gas exports are interrupted or limited, reported by 2+ outlets. Check prices in Japan and South Korea '
                   'first, then Europe, which bids for the same spare cargoes.')},
    {'tripwires': ['mass_deportation_step', 'third_country_deal'], 'weight': 5.0,
     'confirmed': ('More people are being sent offshore, or a new deal to do it is reported, by 2+ outlets. Compare the cost per person '
                   'with the number moved. European governments planning the same thing are watching both.')},
    {'tripwires': ['court_ruling_migration_au', 'nauru_harm_au'], 'weight': 4.8,
     'confirmed': ('The offshore system is being tested, in court or by harm to the people held in it, reported by 2+ outlets. Rulings '
                   'and deaths, not costs, are what have changed this policy before.')},
    {'tripwires': ['pacific_rift_au', 'pacific_unrest_au'], 'weight': 4.9,
     'confirmed': ('Trouble in a Pacific neighbour is reported by 2+ outlets. Australia is usually the first call for police and aid. '
                   'Watch who else offers to help, and how fast.')},
    {'tripwires': ['ore_shock_au', 'market_plunge_au'], 'weight': 4.4,
     'confirmed': ('Australian markets or a key metal have fallen sharply, reported by 2+ outlets. If iron ore led it, look to Chinese '
                   'building; if everything fell together, look to Wall Street.')},
]
VECTOR_SO_WHAT = {
    'china': (3.4, 'Reporting on trade with China is up. ' + MEANINGS['china']['not_implied']),
    'alliance': (3.3, 'Reporting on the US alliance is up. ' + MEANINGS['alliance']['global']),
    'pacific': (3.2, 'Reporting on the Pacific islands is up. ' + MEANINGS['pacific']['global']),
    'military': (3.1, 'Reporting on Chinese forces is up. ' + MEANINGS['military']['not_implied']),
    'resources': (3.0, 'Reporting on mining and gas is up. ' + MEANINGS['resources']['global']),
    'migration': (3.0, 'Migration reporting is up. ' + MEANINGS['migration']['not_implied']),
    'governance': (2.8, 'Reporting on politics and security at home is up. ' + MEANINGS['governance']['not_implied']),
}
STANDING_SO_WHAT = [
    'The choice Australia tries not to make: China is its biggest customer and the United States is its protector. A war over Taiwan would '
    'ask it to give up one of them within days, because US Marines and the Pine Gap listening post are already on its soil.',
    'What a lit China line means: for Australia, jobs in mining towns and the federal budget. For the region, a test of whether a middle-sized '
    'country can say no to Beijing and keep trading. For the world, the price of steel.',
    'What the island treaties buy: time and first call, not loyalty. Governments change, and Fiji votes in February 2027. The question is '
    'whether the police, jobs and money keep arriving after the signing photos.',
    'Two ways to move migration out of sight: the United States sends people back to countries like Honduras, which live partly on what '
    'migrants send home. Australia pays a third country, Naoero, to hold them. Europe is studying the second with Rwanda.',
]


def _china_line(kept):
    """spoke:china:australia, from articles that name both sides."""
    try:
        import hub_spoke_countries
    except ImportError:
        return []
    return ['china'] if hub_spoke_countries.run('china', 'australia', kept, source='rhetoric_tracker_australia') else []


CONFIG = {
    'slug': 'australia', 'name': 'Australia', 'flag': '🇦🇺', 'version': VERSION, 'facts_as_of': '2026-12-24',
    'max_age_days': 8,          # the last week, plus a day for feeds that date in local time
    'sentence_match': True,
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {
        'abc_just_in': {'url': 'https://www.abc.net.au/news/feed/51120/rss.xml', 'name': 'ABC News (Australia)', 'language': 'en',
                        'max': 40},
        'rnz_pacific': {'url': 'https://www.rnz.co.nz/rss/pacific.xml', 'name': 'RNZ Pacific', 'language': 'en', 'max': 30},
    },
    'google_queries': [
        ('Australia China trade OR tariff OR beef OR ambassador', 'en-AU', 'AU'),
        ('"iron ore" China CMRG OR BHP OR Fortescue OR "Rio Tinto"', 'en-AU', 'AU'),
        ('"Darwin port" OR "Port of Darwin" OR Landbridge', 'en-AU', 'AU'),
        ('Australia Chinese warship OR navy OR helicopter OR spying', 'en-AU', 'AU'),
        ('AUKUS submarine', 'en-AU', 'AU'),
        ('"Pine Gap" OR "HMAS Stirling" OR "Marines" Darwin', 'en-AU', 'AU'),
        ('Trump Australia tariff OR alliance OR "defence spending"', 'en-AU', 'AU'),
        ('Australia "Solomon Islands" OR Vanuatu OR Fiji treaty OR security', 'en-AU', 'AU'),
        ('Australia "Papua New Guinea" OR Pacific China security', 'en-AU', 'AU'),
        ('Australia LNG OR "gas exports" OR "gas reservation"', 'en-AU', 'AU'),
        ('Australia lithium OR "rare earths" OR Lynas OR "critical minerals"', 'en-AU', 'AU'),
        ('ASX "Australian dollar" OR "Reserve Bank"', 'en-AU', 'AU'),
        ('Nauru OR Naoero Australia', 'en-AU', 'AU'),
        ('Australia "asylum seekers" OR NZYQ OR "net migration" OR deportation', 'en-AU', 'AU'),
        ('"One Nation" OR Newspoll OR Albanese poll', 'en-AU', 'AU'),
        ('Australia terrorism arrest OR ASIO OR "threat level"', 'en-AU', 'AU'),
    ],
    'gdelt_langs': (('eng', 'gdelt_en'),),
    'gdelt_en': ['Australia China (trade OR navy OR "iron ore")', 'Australia (AUKUS OR tariff OR "Pine Gap")',
                 'Australia (Nauru OR "Solomon Islands" OR asylum)'],
    'newsapi_queries': ['Australia AND (China OR AUKUS OR Nauru OR "Solomon Islands" OR tariff)'],
    'brave_queries': ['Australia China AUKUS Pacific tariff'],
    'bluesky_target': 'australia',
    'context_terms': tuple(_AU),
    # Look-alikes. Francesca Albanese is a UN rapporteur; "one nation" is also an Indian election slogan and a British Tory faction.
    'scrub': ('francesca albanese', 'un rapporteur albanese', "albanese, the un", 'one nation one election', 'one nation, one election',
              'one nation conservative', 'one nation conservatives', 'one nation tories', 'one nation tory', 'sydney sweeney',
              'charles darwin', 'darwin award', 'darwin awards', 'darwin nunez', 'melbourne florida', 'melbourne, florida', 'rio tinto stakes'),
    'own_outlets': ('abc news (australia)', 'sydney morning herald', 'the australian', 'australian financial review',
                    'the nightly', 'lowy institute', 'crikey', 'the new daily'),
    'own_tld': '.com.au/',
    'foreign_markers': (),
    # Doubts and proposals ARE the event for these two, so "could" and "threatens" are not treated as a rumour.
    'statement_events': ('aukus_doubt_au', 'us_tariff_au', 'us_war_ask_au', 'one_nation_poll_au'),
    'rule_not': ('cricket', 'ashes', 'boxing day test', 'big bash', 'rugby', 'nrl', 'afl', 'a-league', 'socceroos', 'matildas',
                 'australian open', 'tennis', 'grand prix', 'sydney to hobart', 'box office', 'recipe*', 'horoscope*'),
    'exclusions': {},
    # Sport carries the country's name all summer and says nothing this page is about.
    'not_news': ('cricket', 'the ashes', 'boxing day test', 'big bash', 'socceroos', 'matildas', 'australian open', 'grand prix',
                 'sydney to hobart', 'darts', 'horoscope', 'australian western', 'box office', 'film festival'),
    # Google News carries some papers under a second, longer name.
    'outlet_names': {
        'abc news & headlines – australian broadcasting corporation': 'ABC News',
        'australian broadcasting corporation': 'ABC News', 'abc.net.au': 'ABC News', 'abc news (australia)': 'ABC News',
        'smh.com.au': 'The Sydney Morning Herald', 'sydney morning herald': 'The Sydney Morning Herald',
        'afr': 'Australian Financial Review', 'afr.com': 'Australian Financial Review',
        'theaustralian.com.au': 'The Australian', 'rti 中央廣播電臺': 'Radio Taiwan International',
    },
    'roundups_last': True,
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {a: c['vector'] for a, c in ACTORS.items()},
    'vector_pressure': {'china': 'economic', 'military': 'kinetic', 'pacific': 'diplomatic', 'alliance': 'diplomatic',
                        'resources': 'economic', 'migration': 'humanitarian', 'governance': 'governance'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('Australia reads quiet this cycle. What would change that: a close call with Chinese forces, new trade penalties, '
                      'a Chinese foothold in the Pacific islands, or a US step back from the submarine sale.'),
    'background': MEANINGS['china']['plain'],
    'spokes': [('us', 'us_alliance', 'guarantor_ally', _US_WHY)],
    'spoke_builder': _china_line,
    'hub_names': {'us': 'US', 'china': 'China'},
    'extra_reads': {'migration': migration_read('australia')},
    'fingerprints': {'australia_china_coercion': ['china_retaliation_au'],
                     'australia_china_incident': ['unsafe_encounter_au', 'china_attack_au'],
                     'australia_gas_supply': ['lng_supply_au'],
                     'australia_migration_step': ['mass_deportation_step', 'third_country_deal']},
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_australia_rhetoric(force=False):
    return tracker.scan(force=force)


def register_australia_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=720)
