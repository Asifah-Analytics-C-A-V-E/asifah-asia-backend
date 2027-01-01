"""
rhetoric_tracker_south_korea.py -- South Korea Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- Asia backend -- built Dec 24 2026

Runs on the shared engine (asia_rhetoric_engine.py). This file is the CONFIG.

THE SO WHAT (why South Korea matters)
  Local:    a democracy of 51 million with its capital in range of North
            Korean artillery, a president whose approval has fallen below 30%,
            and a chief justice on trial at the Constitutional Court.
  Regional: Seoul sits between four pressures at once: a North that has
            written the border into its constitution, a US ally that threatens
            to pull its troops, a China that offers trade and holds sanctions
            in reserve, and a Japan it needs and still argues with.
  Global:   its two chipmakers sell about two thirds of the world's DRAM by
            revenue, and its yards win most orders for large LNG carriers. A shock in
            Seoul reaches phones, data centres and gas shipping.
  The unasked question: Seoul has relied on one protector since 1953. If that
            protection now has a price tag, what does Seoul do: pay, arm
            itself, or move closer to Beijing? And what does Tokyo do then?

ACTORS (8) -> VECTORS (8)
  dprk        north_korea_arms
  border      dmz_border
  alliance    us_troops
  trade       us_trade
  china       china_pressure
  japan       japan_ties
  markets     markets_chips      (Rachel, Dec 24 2026: South Korea's growing
                                  influence on the Asian markets is the main
                                  feature)
  governance  president_courts

LEVEL RULES (engine + level_gate, the house rule)
  News volume alone tops out at L2. L3 needs an event confirmed by 2+ separate
  outlets. Cap L4.
  * A North Korean missile TEST is L2 however often it is reported: there were
    21 launches in 2026 to Dec 16. Fire across the border, or a strike on the
    South, is a different thing.
  * A US THREAT to pull troops is L2, a warning to a named target. An order to
    cut them is L3.
  * Market falls top out at L2. A falling index is stress, not confrontation.

SPOKES
  spoke:us:south_korea     us_spokes.py (shared), from the same articles
  spoke:china:south_korea  china_line.py, evidence that names both sides
  spoke:dprk:south_korea   NOT written here. The North Korea tracker writes it.

LANGUAGES: English and Korean (Google News + GDELT). Articles stay in their
original language.

Dated facts (read Dec 24 2026; re-verify ~Feb 2027):
  * 18 Dec 2026, Mar-a-Lago: President Trump told President Lee Jae Myung he
    could withdraw US troops without a deal on trade and military costs, citing
    a $90bn trade deficit (Al Jazeera, Stars and Stripes, 19-21 Dec). About
    28,500 US troops (Congressional Research Service, Sep 2026). On 21 Dec
    Seoul's Defense Ministry said there had been no discussions of a cut.
  * Cost sharing: 1.52 trillion won ($1.1bn) for 2026, a five-year deal to 2030.
  * Wartime command (OPCON): a target year is to be announced at the annual
    defence meeting in early 2027 (Korea Times, 22 Dec 2026).
  * The FY2027 US defence bill, which would bar funds for going below 28,500,
    did not pass before Congress adjourned (ExecutiveGov, Dec 2026).
  * USTR proposed tariffs of up to 15% on Korean goods under Section 301, or up
    to 25% if talks fail; comments due 5 Jan 2027, hearing 25 Jan 2027
    (Federal Register, 3 Dec 2026).
  * North Korea: short-range ballistic missiles 9 and 10 Dec 2026 and
    close-range ones toward the Yellow Sea 16 Dec, the 21st launch of the year
    by Yonhap's count (AeroTime; Clash Report). Kim Jong Un closed a party
    meeting on 21 Dec vowing further nuclear expansion (Korea Times).
  * Constitution adopted Mar 2026, disclosed Nov 2026: Article 2 makes the
    military demarcation line a national border (JoongAng Daily).
  * 21 Sep 2026: two mines in the southern half of the DMZ hurt three South
    Korean officers; Seoul says the North planted them, Pyongyang denies it.
  * China: 18 Nov 2026 Lee-Xi meeting in Shenzhen, trade pact's second phase
    concluded in substance, not signed (JoongAng Daily). China's sanctions on
    five US units of Hanwha Ocean are suspended until January 2027 (The Elec).
    Steel structures in the Yellow Sea remain an open dispute.
  * Japan: 17 Nov 2026, fourth Lee-Takaichi summit, Manila; Lee is due in
    Japan in January 2027 (Seoul Economic Daily).
  * Markets: KOSPI record 9,385.59 on 22 Jun 2026; 5,223.44 on 23 Dec. The won
    closed at 1,338.9 per dollar. Chips were 51.8% of November exports, over
    half for the first time (Ministry of Trade via Seoul Economic Daily).
  * Politics: the Assembly impeached Chief Justice Jo Hee-de in December 2026;
    first hearing 29 Dec, ruling due by 8 Jun 2027 (JoongAng Daily). Next
    Assembly election by 12 Apr 2028, next presidential election 2030.

Asifah does not make its own predictions. This tracker reads what open
sources report, to help inform geopolitical analysts.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

from asia_rhetoric_engine import CountryRhetoricTracker

try:
    from us_spoke_countries import COUNTRIES as _US_LINES
    _US_WHY = _US_LINES['south_korea']['why']
except Exception:
    _US_WHY = 'About 28,500 US troops defend South Korea.'

VERSION = '1.1.0'

# Dec 24 2026, after the first live scan (19:52Z, 302 articles in 7 days, level 2): the
# starting baselines were guesses, and seven of the eight areas read "busier than usual"
# at once. They now sit near what a week of this feed carries. US troops, US trade and
# the courts are left a little below, because that week held real news on each: the
# troop threat of 18 December, the tariff notice, the chief justice's impeachment.

_KR_CONTEXT = [
    'south korea', 'south korean', 'south koreans', 's. korea', 's. korean', 'rok', 'seoul', 'inter-korean',
    'korean peninsula', 'korea', 'korean won', 'kospi', 'kosdaq', 'lee jae-myung', 'lee jae myung', 'dmz',
    'military demarcation line', 'northern limit line', 'usfk', 'us forces korea', 'u.s. forces korea',
    'camp humphreys', 'osan air base', 'samsung electronics', 'samsung heavy', 'sk hynix', 'hanwha', 'hd hyundai', 'yonhap',
    '한국', '서울', '코스피', '원화', '원달러', '이재명', '주한미군', '합참', '휴전선', '군사분계선', '비무장지대',
]
_DPRK = ['north korea', 'north korean', 'n. korea', 'n. korean', 'n.korea', 'dprk', 'pyongyang', 'kim jong un',
         'kim jong-un', 'kim yo jong', 'kim yo-jong', '북한', '김정은', '김여정', '평양']
_US = ['us', 'u.s.', 'united states', 'trump', 'washington', 'pentagon', 'hegseth', 'white house', 'american',
       'usfk', 'ustr', '미국', '트럼프', '주한미군', '한미', '미군']
_CHINA = ['china', 'chinese', 'beijing', 'xi jinping', 'xi', 'pla', 'china-russia', 'russian warplanes',
          'russian military aircraft', 'russian aircraft', 'russian jets', '중국', '시진핑', '한중']
_JAPAN = ['japan', 'japanese', 'tokyo', 'takaichi', 'dokdo', 'takeshima', '일본', '독도', '한일', '다카이치']

ACTORS = {
    'north_korea_arms': {
        'name': 'North Korea: Missiles & Nuclear Arms', 'flag': '🇰🇵', 'icon': '🚀', 'vector': 'dprk',
        'role': 'Ballistic and cruise missile tests, artillery that can reach Seoul, nuclear forces, and what Kim Jong Un '
                'and his sister say about the South',
        'baseline': 22,
        'keywords': ['missile', 'missiles', 'ballistic', 'icbm', 'nuclear', 'warhead', 'projectile', 'projectiles',
                     'artillery', 'rocket launcher', 'cruise missile', 'hypersonic', 'spy satellite', 'military parade',
                     'kim jong un', 'kim jong-un', 'kim yo jong', 'kim yo-jong', '미사일', '핵', '탄도', '방사포'],
        'requires_any': _DPRK,
        'tripwires': [
            ('missile_test_kr', 2, ['fires ballistic missile', 'fires ballistic missiles', 'fired ballistic missiles',
                                    'fired a ballistic missile', 'fires missile', 'fires missiles', 'fired missiles',
                                    'fires projectile', 'fires projectiles', 'fires short-range', 'fires close-range',
                                    'fires cruise missiles', 'fires several', 'fires 2 ballistic', 'fires two ballistic',
                                    'fired two ballistic', 'fired 2 ballistic', 'fires 3 ballistic', 'fires three ballistic',
                                    'projectiles flew', 'projectile flew', 'launches ballistic missile',
                                    'launches ballistic missiles', 'launched ballistic missiles', 'launches missile',
                                    'launches missiles', 'launched missiles', 'missile launch', 'test-fires', 'test-fired',
                                    '탄도미사일 발사', '미사일 발사', '발사체']),
            ('icbm_test_kr', 3, ['fires icbm', 'fired an icbm', 'launches icbm', 'launched an icbm', 'icbm launch',
                                 'fires intercontinental ballistic missile', 'launches intercontinental ballistic missile']),
            ('nuclear_test_kr', 4, ['conducts nuclear test', 'conducted a nuclear test', 'carried out a nuclear test',
                                    'nuclear test detected', '핵실험 실시']),
            ('attack_on_south', 4, ['shells south korea', 'shelled south korea', 'shelled a south korean', 'attacks south korea',
                                    'opened fire on south korean', 'opens fire on south korean', 'killed south korean soldiers',
                                    'sinks south korean', 'sank a south korean']),
        ],
    },
    'dmz_border': {
        'name': 'The Border: DMZ & the Yellow Sea Line', 'flag': '🚧', 'icon': '🚧', 'vector': 'border',
        'role': 'The military demarcation line the North now calls a national border, mines and wall-building in the DMZ, '
                'crossings and warning shots, the disputed sea line in the west, and whether any hotline is answered',
        'baseline': 10,
        'keywords': ['dmz', 'demilitarized zone', 'demilitarised zone', 'military demarcation line', 'mdl', 'landmine',
                     'landmines', 'land mines', 'mine blast', 'border', 'northern limit line', 'nll', 'balloon', 'balloons',
                     'loudspeaker', 'gps jamming', 'hostile state', 'hostile states', 'two hostile states', 'hotline',
                     'inter-korean', 'unification ministry', 'unification minister', 'reunification',
                     '군사분계선', '비무장지대', '지뢰', '통일부', '북방한계선', '남북'],
        'requires_any': _DPRK + ['inter-korean', 'dmz', '남북'],
        'tripwires': [
            ('border_crossing_kr', 2, ['crossed the military demarcation line', 'crosses the military demarcation line',
                                       'crossed the mdl', 'crossed the border', 'crossed into south korea', 'warning shots',
                                       'broadcast warnings and fired', '군사분계선 침범', '경고사격']),
            # A new blast, not talk about the September one ("FM outlines Seoul's position on DMZ mine blast").
            ('mine_blast_kr', 2, ['mine blast injures', 'mine blast hurts', 'mine blast wounds', 'mine blast kills',
                                  'injured in mine blast', 'injured in a mine blast', 'hurt in mine blast', 'wounded in mine blast',
                                  'killed in mine blast', 'landmine explosion injures', 'landmine explosion wounds',
                                  'landmine explodes', 'mine explodes', 'mine explosion injures', 'mines explode', '지뢰 폭발']),
            ('border_fire_kr', 3, ['exchange fire', 'exchanged fire', 'exchange of fire', 'trade fire', 'traded fire',
                                   'opened fire across', 'shots across the border', 'fired across the border', '총격전', '교전']),
            ('naval_clash_kr', 4, ['naval clash', 'clash near the northern limit line', 'exchanged fire at sea',
                                   'naval skirmish']),
            ('hotline_restored_kr', 1, ['restores hotline', 'restored the hotline', 'answers hotline', 'inter-korean talks resume',
                                        'north and south korea hold talks', 'inter-korean summit agreed', '남북 통신선 복원']),
        ],
    },
    'us_troops': {
        'name': 'US Alliance: Troops, Costs & Command', 'flag': '🇺🇸', 'icon': '🛡️', 'vector': 'alliance',
        'role': 'About 28,500 US troops led from Camp Humphreys, what Seoul pays for them, who commands in wartime, joint '
                'drills, the nuclear umbrella and nuclear-powered submarines',
        'baseline': 45,
        'keywords': ['us troops', 'u.s. troops', 'american troops', 'troop', 'troops', 'withdrawal', 'pullout', 'usfk',
                     'us forces korea', 'u.s. forces korea', 'camp humphreys', 'cost-sharing', 'cost sharing', 'defense costs',
                     'defence costs', 'special measures agreement', 'opcon', 'wartime operational control', 'joint drills',
                     'joint exercise', 'joint exercises', 'freedom shield', 'nuclear consultative group',
                     'extended deterrence', 'nuclear umbrella', 'nuclear-powered submarine', 'nuclear submarine', 'alliance',
                     'security consultative meeting', '28,500', '주한미군', '전작권', '방위비', '한미동맹', '연합훈련', '핵잠수함'],
        'requires_any': _US,
        'tripwires': [
            ('troop_threat_kr', 2, ['pull us troops', 'pull u.s. troops', 'pull american troops', 'pulling us troops',
                                    'withdraw us troops', 'withdraw u.s. troops', 'withdraw american troops',
                                    'withdraw troops from south korea', 'pull troops from south korea',
                                    'troop pullout', 'u.s. troop withdrawal', 'us troop withdrawal', 'withdrawing us troops',
                                    'withdrawing u.s. troops', 'us troops from south korea', 'u.s. troops from south korea',
                                    '주한미군 철수', '주한미군 감축']),
            ('troop_cut_ordered_kr', 3, ['orders troop reduction in south korea', 'orders withdrawal of us troops',
                                         'orders withdrawal of u.s. troops', 'announces us troop cut in south korea',
                                         'begins withdrawing us troops', 'begins withdrawing u.s. troops',
                                         'us troops begin leaving south korea', 'pentagon announces troop reduction in korea']),
            ('drills_cut_kr', 1, ['suspends joint drills', 'suspend joint drills', 'cancels joint drills', 'scale back joint',
                                  'scales back joint', 'drills postponed', 'shortened the exercise']),
            ('opcon_date_kr', 1, ['opcon target year', 'target year for opcon', 'opcon transfer date', '전작권 전환 연도']),
        ],
    },
    'us_trade': {
        'name': 'US Trade: Tariffs, Chips & Investment', 'flag': '💵', 'icon': '🧾', 'vector': 'trade',
        'role': 'The Section 301 tariff case, the $350 billion Seoul promised to invest, chip export rules that reach Korean '
                'plants in China, and the trade gap President Trump ties to troops',
        'baseline': 45,
        'keywords': ['tariff', 'tariffs', 'section 301', 'section 232', 'ustr', 'trade deficit', 'trade surplus', 'trade deal',
                     'trade talks', 'investment', '$350 billion', 'export controls', 'export control', 'chip curbs',
                     'match act', 'chip bill', 'validated end user', 'coupang', 'overcapacity', '관세', '무역', '대미 투자', '수출통제'],
        'requires_any': _US,
        'tripwires': [
            ('tariff_raised_kr', 2, ['raises tariffs on south korea', 'raises tariffs on korean', 'tariffs on south korean goods',
                                     'tariff on south korean goods', '25% tariff on south korea', '25% tariffs on south korea',
                                     '25 percent tariff on south korea', 'imposes tariffs on south korea',
                                     'tariff hike on south korea', 'new tariffs on south korea', 'tariffs on korean goods']),
            ('chip_licence_kr', 2, ['license renewals for samsung', 'licence renewals for samsung', 'licenses for samsung',
                                    'revokes samsung', 'revokes license', 'revokes licence', 'samsung and sk hynix plants in china',
                                    'samsung, sk hynix plants in china', "samsung's china plants", 'chip bill clouds']),
            ('tariff_deal_kr', 1, ['keeps 15% tariff', 'tariffs held at 15%', 'tariff capped at 15%', 'agree on tariffs',
                                   'reach trade deal', 'reached a trade deal', '관세 협상 타결']),
        ],
    },
    'china_pressure': {
        'name': 'China: Trade, the Yellow Sea & the Air Zone', 'flag': '🇨🇳', 'icon': '🌊', 'vector': 'china',
        'role': 'Beijing as Seoul\'s biggest trading partner and as a source of pressure: sanctions held in reserve on Hanwha '
                'Ocean, steel structures in the Yellow Sea, rare earths, limits on Korean culture, and Chinese and Russian '
                'warplanes in the air defence zone',
        'baseline': 34,
        'keywords': ['china', 'chinese', 'beijing', 'xi jinping', 'yellow sea', 'west sea', 'steel structure', 'steel structures',
                     'provisional measures zone', 'pmz', 'kadiz', 'air defense identification zone',
                     'air defence identification zone', 'rare earth', 'rare earths', 'hallyu', 'thaad', 'hanwha ocean',
                     'warplanes', 'coast guard', '중국', '서해', '구조물', '한한령', '희토류', '카디즈'],
        'requires_any': _CHINA,
        'tripwires': [
            ('china_sanctions_kr', 2, ['china sanctions', 'beijing sanctions', 'china imposes sanctions', 'china bans exports',
                                       'china restricts exports', 'china curbs exports', 'china halts exports',
                                       'china blacklists', 'sanctions on hanwha', 'countermeasures against hanwha',
                                       'reinstates sanctions']),
            ('yellow_sea_kr', 2, ['blocked a south korean', 'blocks south korean', 'standoff in the yellow sea',
                                  'new structure in the yellow sea', 'new steel structure', 'chinese buoys', 'chinese buoy',
                                  '서해 구조물 추가']),
            ('kadiz_kr', 2, ['entered south korea\'s air defense', 'enters south korea\'s air defense', 'entered the kadiz',
                             'enter kadiz', 'entered kadiz', 'enters kadiz', 'enter air defense zone', 'entered air defense zone',
                             'air defense identification zone', 'air defence identification zone', '카디즈 진입']),
            ('china_opening_kr', 1, ['trade pact signed', 'fta signed', 'sign fta', 'lifts ban on korean', 'lifts hallyu ban',
                                     'removes steel structure', 'removes structure', 'removed the structure']),
        ],
    },
    'japan_ties': {
        'name': 'Japan: Security Ties & Old Wounds', 'flag': '🇯🇵', 'icon': '🤝', 'vector': 'japan',
        'role': 'Regular leaders\' visits, missile-warning data shared with Tokyo and Washington, and the quarrels that can '
                'break it: Dokdo/Takeshima, wartime labour, the Yasukuni shrine',
        'baseline': 32,
        'keywords': ['japan', 'japanese', 'tokyo', 'takaichi', 'dokdo', 'takeshima', 'comfort women', 'forced labor',
                     'forced labour', 'yasukuni', 'sado mine', 'shuttle diplomacy', 'gsomia', 'trilateral',
                     '일본', '독도', '다카이치', '한일', '야스쿠니'],
        'requires_any': _JAPAN,
        'tripwires': [
            ('japan_rift_kr', 2, ['summons japanese ambassador', 'summoned the japanese ambassador', 'summons japanese diplomat',
                                  'recalls ambassador',
                                  'suspends gsomia', 'cancels visit to japan', 'deep regret over yasukuni', '일본 대사 초치']),
            ('japan_pact_kr', 1, ['sign security pact', 'signs security pact', 'acquisition and cross-servicing',
                                  'defense pact with japan', 'defence pact with japan', 'join cptpp', 'joins cptpp']),
        ],
    },
    'markets_chips': {
        'name': 'Markets, Chips & Shipyards', 'flag': '📈', 'icon': '📈', 'vector': 'markets',
        'role': 'The KOSPI and the won, Samsung and SK hynix (most of the world\'s memory chips), the shipyards that win most '
                'orders for large LNG carriers, and how moves in Seoul travel through Asia',
        'baseline': 95,
        'keywords': ['kospi', 'kosdaq', 'korean won', 'won closes', 'won falls', 'won weakens', 'won strengthens',
                     'bank of korea', 'samsung electronics', 'sk hynix', 'memory chip', 'memory chips', 'dram', 'hbm',
                     'chip exports', 'chip stocks', 'shipbuilder', 'shipbuilders', 'shipbuilding', 'shipyard',
                     'hanwha ocean', 'hd hyundai', 'samsung heavy', 'lng carrier', 'lng carriers', 'foreign investors',
                     'circuit breaker', 'sidecar', 'asian shares', '코스피', '환율', '반도체', '삼성전자', 'sk하이닉스', '조선업', '외국인 순매도'],
        'tripwires': [
            ('trading_halt_kr', 2, ['circuit breaker', 'halts trading', 'trading halted', 'kospi halts', 'sidecar triggered',
                                    'sidecar activated', '서킷브레이커', '사이드카 발동']),
            ('kospi_plunge_kr', 2, ['kospi plunges', 'kospi plunged', 'kospi sinks', 'kospi sank', 'kospi tumbles', 'kospi tumbled',
                                    'kospi crashes', 'kospi slumps', 'kospi slumped', 'kospi dives', 'korean stocks plunge',
                                    'korean shares plunge', 'seoul shares plunge', '코스피 급락', '코스피 폭락']),
            ('won_stress_kr', 2, ['won hits weakest', 'won falls to lowest', 'won at its weakest', 'won slides past',
                                  'currency intervention', 'verbal intervention', 'emergency market meeting', '환율 급등', '구두개입']),
            ('chip_supply_kr', 2, ['samsung strike', 'strike at samsung', 'halts chip production', 'fab shutdown',
                                   'memory chip shortage', 'power outage at samsung', 'power outage at sk hynix']),
        ],
    },
    'president_courts': {
        'name': 'The President, the Assembly & the Courts', 'flag': '🇰🇷', 'icon': '🏛️', 'vector': 'governance',
        'role': 'President Lee Jae Myung and his Democratic Party majority, the impeached chief justice, the People Power Party, '
                'street protests, and a push to amend the constitution in 2027',
        'baseline': 26,
        'keywords': ['lee jae-myung', 'lee jae myung', 'president lee', 'national assembly', 'constitutional court',
                     'impeachment', 'impeached', 'chief justice', 'people power party', 'democratic party', 'martial law',
                     'yoon suk yeol', 'yoon suk-yeol', 'approval rating', 'protest', 'protests', 'referendum',
                     'constitutional amendment', 'constitutional reform', '이재명', '헌법재판소', '탄핵', '국회', '대법원장', '개헌'],
        'requires_any': _KR_CONTEXT,
        'tripwires': [
            ('martial_law_kr', 4, ['declares martial law', 'declared martial law over']),
            # Dec 27 2026, the ripple sets the level (leader_exit.py):
            # L3 if North Korea acts, or if US or Japanese cooperation stops. Martial law stays at L4.
            ('president_impeached_kr', 2, ['impeaches president lee', 'president lee impeached', 'votes to impeach president lee',
                                           'impeachment motion against president lee passes', '이재명 대통령 탄핵안 가결']),
            ('chief_justice_ruling_kr', 2, ['removes chief justice', 'chief justice removed', 'upholds impeachment of chief justice',
                                            'rejects impeachment of chief justice', 'dismisses impeachment of chief justice',
                                            'chief justice reinstated', '대법원장 파면', '대법원장 탄핵 기각']),
            ('mass_protest_kr', 2, ['mass protest in seoul', 'mass protests in seoul', 'tens of thousands rally', 'general strike',
                                    'hundreds of thousands rally', 'students march to the national assembly']),
        ],
    },
}

VECTORS = {
    'dprk': {'name': 'North Korea: Missiles & Nuclear Arms', 'plain': 'North Korea\'s missile tests',
             'actors': ['north_korea_arms']},
    'border': {'name': 'The Border: DMZ & the Yellow Sea Line', 'plain': 'the border', 'actors': ['dmz_border']},
    'alliance': {'name': 'US Alliance: Troops, Costs & Command', 'plain': 'US troops and what they cost',
                 'actors': ['us_troops']},
    'trade': {'name': 'US Trade: Tariffs, Chips & Investment', 'plain': 'US tariffs and chip rules',
              'actors': ['us_trade']},
    'china': {'name': 'China: Trade, the Yellow Sea & the Air Zone', 'plain': 'China\'s pressure',
              'actors': ['china_pressure']},
    'japan': {'name': 'Japan: Security Ties & Old Wounds', 'plain': 'ties with Japan', 'actors': ['japan_ties']},
    'markets': {'name': 'Markets, Chips & Shipyards', 'plain': 'Korean markets and chips',
                'actors': ['markets_chips']},
    'governance': {'name': 'The President, the Assembly & the Courts', 'plain': 'the president and the courts',
                   'actors': ['president_courts']},
}

RED_LINES = [
    {'id': 'attack', 'label': 'North Korea attacks people or territory in the South',
     'tripwires': ['attack_on_south', 'naval_clash_kr'],
     'why': ('It has happened before: in 2010 a warship was sunk and Yeonpyeong Island was shelled. Seoul has warned since '
             'then that it would answer, so a repeat could climb fast.')},
    {'id': 'border_fire', 'label': 'The two armies exchange fire across the border', 'tripwires': ['border_fire_kr'],
     'why': ('The North\'s constitution now calls the line a national border, and the hotlines are silent. Shots with nobody '
             'on the phone are how an accident becomes a crisis.')},
    {'id': 'nuclear', 'label': 'North Korea tests a nuclear weapon', 'tripwires': ['nuclear_test_kr'],
     'why': 'The last test was in September 2017. A new one would end hopes of a Trump-Kim meeting on arms limits as they stand.'},
    {'id': 'troops', 'label': 'Washington orders a cut in US troops', 'tripwires': ['troop_cut_ordered_kr'],
     'why': ('President Trump raised it on 18 December 2026 over trade. An order, not a threat, would change what Pyongyang, '
             'Beijing and Tokyo each assume about who defends the South.')},
    {'id': 'tariff', 'label': 'The US raises tariffs on Korean goods', 'tripwires': ['tariff_raised_kr'],
     'why': ('The proposal is up to 15%, or up to 25% if talks fail, with a hearing on 25 January 2027. Cars, steel and chips '
             'are what keeps the Korean economy running.')},
    {'id': 'china_sanctions', 'label': 'China puts new sanctions or export bans on Korean firms',
     'tripwires': ['china_sanctions_kr'],
     'why': ('Beijing has done it twice: over the THAAD missile shield in 2016-17, and to Hanwha Ocean\'s US units in October 2025. '
             'That second set is only suspended, until January 2027.')},
]
GREEN_LINES = [
    {'id': 'hotline', 'label': 'North and South Korea talk again', 'tripwires': ['hotline_restored_kr'],
     'why': 'The hotlines have gone unanswered since 2023. A picked-up phone is the cheapest way to stop an accident spreading.'},
    {'id': 'tariff_deal', 'label': 'Washington and Seoul settle the tariff dispute', 'tripwires': ['tariff_deal_kr'],
     'why': 'President Trump ties troops to trade, so a trade settlement also takes pressure off the alliance.'},
    {'id': 'china_opening', 'label': 'China signs the trade pact or removes a Yellow Sea structure',
     'tripwires': ['china_opening_kr'],
     'why': 'It would show Beijing trying to win Seoul over rather than press it. That is influence too, of a quieter kind.'},
    {'id': 'japan_pact', 'label': 'Seoul and Tokyo sign a security or trade pact', 'tripwires': ['japan_pact_kr'],
     'why': 'The two host most US forces in Asia. The closer they work, the harder either is to pick off.'},
]

MEANINGS = {
    'dprk': {
        'plain': ('North Korea has tested ballistic missiles 21 times in 2026 by Yonhap\'s count, most recently on 16 December '
                  'toward the Yellow Sea. Its artillery can reach Seoul without a missile at all.'),
        'global': ('Tests are how Pyongyang gets noticed. They matter most when they coincide with doubts about US protection, '
                   'as now: Japan, 28,500 US troops and a large share of the world\'s memory chips sit within range.'),
        'not_implied': 'A missile test is routine by now. It is not a sign that an attack is coming.',
    },
    'border': {
        'plain': ('North Korea now treats the ceasefire line as a national border and has dropped reunification from its '
                  'constitution. In September 2026 two mines in the southern half of the DMZ hurt three South Korean officers.'),
        'global': ('The Korean War never formally ended. A border both sides see differently, with no working hotline, is where a '
                   'small incident could pull in the US and China.'),
        'not_implied': 'Northern soldiers cross the line often while working near it. Most crossings end with a warning broadcast.',
    },
    'alliance': {
        'plain': ('About 28,500 US troops are based in South Korea, led from Camp Humphreys, the largest US base overseas. '
                  'On 18 December 2026 President Trump said he could pull them out without a deal on trade and costs.'),
        'global': ('Allies from Tokyo to Warsaw read Korea as the test case: if troops there can be bargained against a trade gap, '
                   'so can troops elsewhere.'),
        'not_implied': 'A threat is not an order. Seoul\'s Defense Ministry says no cut has been discussed.',
    },
    'trade': {
        'plain': ('Washington has proposed tariffs of up to 15% on Korean goods, or 25% if talks fail, with a hearing on 25 January '
                  '2027. Seoul has promised $350 billion of US investment and had sent about $10 billion by 18 December.'),
        'global': ('Two Korean firms make most of the world\'s DRAM, and about 40% of SK hynix\'s DRAM comes from one plant in '
                   'China. US chip rules and tariffs on Korea therefore reach the price of memory everywhere.'),
        'not_implied': 'A proposed tariff is not in force. The notice gives no start date.',
    },
    'china': {
        'plain': ('China is South Korea\'s biggest export market. The two said in November 2026 that the second phase of their trade '
                  'pact was concluded in substance, while Chinese steel structures stay in the disputed Yellow Sea.'),
        'global': ('Beijing gains if Seoul drifts from Washington without a shot fired. It can offer market access and hold '
                   'sanctions in reserve at the same time.'),
        'not_implied': 'More trade with China is not a change of alliance.',
    },
    'japan': {
        'plain': ('President Lee and Prime Minister Takaichi met for the fourth time in November 2026, and Lee is due in Japan in '
                  'January 2027. Old quarrels over Dokdo/Takeshima and wartime labour have broken this before.'),
        'global': ('Japan and South Korea host most US forces in Asia and share missile-warning data. If US protection weakens, '
                   'how well these two work together decides how much of it can be replaced.'),
        'not_implied': 'A protest over Dokdo or a shrine visit is regular business between the two.',
    },
    'markets': {
        'plain': ('Samsung and SK hynix made up 44.6% of the KOSPI\'s value on 11 December 2026, so the index moves with the price '
                  'of memory chips. It hit a record 9,385.59 on 22 June 2026 and stood at 5,223.44 on 23 December.'),
        'global': ('South Korea is about a fifth of the main emerging-markets share index, so funds that sell Korea often sell '
                   'other markets with it. On 11 December the KOSPI and Taiwan\'s index each fell more than 5% and Tokyo\'s nearly '
                   '4% on the same shock, a sell-off on Wall Street.'),
        'not_implied': 'Falling together does not prove that Seoul caused the others to fall. Often one shock hits all of them.',
    },
    'governance': {
        'plain': ('President Lee\'s approval fell to 28 to 29% in December 2026 polls after his party impeached the chief justice. '
                  'The Constitutional Court holds its first hearing on 29 December and must rule by 8 June 2027.'),
        'global': ('A weak president has less room to pay Washington, talk to Pyongyang or face down Beijing, and each of them '
                   'knows it.'),
        'not_implied': 'This is a fight between institutions inside the law, not a repeat of the December 2024 martial law attempt.',
    },
}

TRIPWIRE_PLAIN = {
    'missile_test_kr': ('North Korea firing missiles', 'kinetic'),
    'icbm_test_kr': ('North Korea launching an intercontinental missile', 'kinetic'),
    'nuclear_test_kr': ('a North Korean nuclear test', 'kinetic'),
    'attack_on_south': ('a North Korean attack on the South', 'kinetic'),
    'border_crossing_kr': ('Northern soldiers crossing the line or warning shots', 'kinetic'),
    'mine_blast_kr': ('a mine blast in the DMZ', 'kinetic'),
    'border_fire_kr': ('an exchange of fire across the border', 'kinetic'),
    'naval_clash_kr': ('a naval clash in the Yellow Sea', 'kinetic'),
    'hotline_restored_kr': ('North and South Korea talking again', 'diplomatic'),
    'troop_threat_kr': ('a US threat to pull troops out', 'diplomatic'),
    'troop_cut_ordered_kr': ('an order to cut US troops', 'diplomatic'),
    'drills_cut_kr': ('joint drills being cut back', 'diplomatic'),
    'opcon_date_kr': ('a date for Seoul to take wartime command', 'diplomatic'),
    'tariff_raised_kr': ('new US tariffs on Korean goods', 'economic'),
    'chip_licence_kr': ('doubt over US licences for Korean chip plants in China', 'economic'),
    'tariff_deal_kr': ('a US-Korea tariff settlement', 'economic'),
    'china_sanctions_kr': ('Chinese sanctions or export bans', 'economic'),
    'yellow_sea_kr': ('a new dispute in the Yellow Sea', 'kinetic'),
    'kadiz_kr': ('Chinese or Russian warplanes in South Korea\'s air defence zone', 'kinetic'),
    'china_opening_kr': ('an opening from China', 'economic'),
    'japan_rift_kr': ('a diplomatic rift with Japan', 'diplomatic'),
    'japan_pact_kr': ('a pact with Japan', 'diplomatic'),
    'trading_halt_kr': ('trading being halted in Seoul', 'economic'),
    'kospi_plunge_kr': ('a sharp fall in Korean shares', 'economic'),
    'won_stress_kr': ('stress on the won', 'economic'),
    'chip_supply_kr': ('a hit to chip supply', 'economic'),
    'martial_law_kr': ('martial law', 'governance'),
    'president_impeached_kr': ('the president being impeached', 'governance'),
    'chief_justice_ruling_kr': ('a ruling on the chief justice', 'governance'),
    'mass_protest_kr': ('mass protests', 'governance'),
}

TRIPWIRE_MEANING = {tid: ACTORS[a]['vector'] for a in ACTORS for tid, _sev, _p in ACTORS[a]['tripwires']}

SO_WHAT_RULES = [
    {'tripwires': ['attack_on_south', 'naval_clash_kr'], 'weight': 9.0,
     'confirmed': ('North Korean fire has hit the South, confirmed by 2+ outlets. Watch three things: whether Seoul answers in '
                   'kind, whether Washington says its troops are committed, and whether Beijing restrains Pyongyang.'),
     'single': 'One outlet reports North Korean fire on the South; not yet corroborated.'},
    {'tripwires': ['nuclear_test_kr'], 'weight': 8.5,
     'confirmed': ('North Korea has tested a nuclear weapon, the first since 2017, confirmed by 2+ outlets. The question in Seoul '
                   'turns to whether South Korea should have its own.')},
    {'tripwires': ['border_fire_kr'], 'weight': 7.5,
     'confirmed': ('The two armies have exchanged fire, confirmed by 2+ outlets. With no working hotline, watch the next 48 hours '
                   'for a second incident: that is the difference between an accident and a campaign.')},
    {'tripwires': ['troop_cut_ordered_kr'], 'weight': 8.0,
     'confirmed': ('Washington has ordered a cut in US troops, confirmed by 2+ outlets. Watch Tokyo\'s defence budget, talk in Seoul '
                   'of its own nuclear weapons, and whether Pyongyang tests the gap.')},
    {'tripwires': ['troop_threat_kr'], 'weight': 6.0,
     'confirmed': ('The US threat to pull troops is in the news, reported by 2+ outlets. It is tied to money, so the tariff '
                   'hearing on 25 January 2027 is the date to watch, not a troop movement.')},
    {'tripwires': ['tariff_raised_kr', 'chip_licence_kr'], 'weight': 5.8,
     'confirmed': ('US trade pressure on Korean firms is confirmed by 2+ outlets. Memory chips are the channel to everyone else: '
                   'what raises costs for Samsung and SK hynix raises them for phones and data centres.')},
    {'tripwires': ['china_sanctions_kr'], 'weight': 6.2,
     'confirmed': ('China is using trade against Korean firms, confirmed by 2+ outlets. Hanwha Ocean is the likeliest target '
                   'because it builds ships for the US Navy: the message is aimed at Washington as much as Seoul.')},
    {'tripwires': ['trading_halt_kr', 'kospi_plunge_kr'], 'weight': 5.5,
     'confirmed': ('Korean shares have fallen sharply, confirmed by 2+ outlets. Check Taipei and Tokyo next. If all three fell, '
                   'read it as a chip or Wall Street shock; if only Seoul fell, the cause is Korean.')},
    {'tripwires': ['missile_test_kr'], 'weight': 4.2,
     'confirmed': ('North Korea has fired missiles, confirmed by 2+ outlets. Look at the timing rather than the range: tests cluster '
                   'around summits, drills and moments when Pyongyang feels ignored.')},
    {'tripwires': ['kadiz_kr', 'yellow_sea_kr'], 'weight': 4.0,
     'confirmed': ('Chinese or Russian forces are testing the edges of South Korea\'s air or sea space, confirmed by 2+ outlets. '
                   'Neither zone is sovereign territory, which is why it is a cheap way to press.')},
    {'tripwires': ['chief_justice_ruling_kr', 'president_impeached_kr'], 'weight': 5.0,
     'confirmed': ('A ruling that reshapes who holds power in Seoul is confirmed by 2+ outlets. Watch the won and the streets first, '
                   'then whether talks with Washington stall.')},
]
VECTOR_SO_WHAT = {
    'markets': (3.4, 'Reporting on Korean markets and chips is busier than usual. ' + MEANINGS['markets']['not_implied']),
    'alliance': (3.3, 'Reporting on the US alliance is up. ' + MEANINGS['alliance']['global']),
    'dprk': (3.0, 'Reporting on North Korean arms is up. ' + MEANINGS['dprk']['not_implied']),
    'trade': (3.0, 'Reporting on US trade pressure is up. ' + MEANINGS['trade']['not_implied']),
    'border': (3.0, 'Reporting on the border is up. ' + MEANINGS['border']['not_implied']),
    'china': (2.9, 'Reporting on China is up. ' + MEANINGS['china']['global']),
    'governance': (2.8, 'Reporting on the president and the courts is up. ' + MEANINGS['governance']['global']),
    'japan': (2.6, 'Reporting on Japan is up. ' + MEANINGS['japan']['not_implied']),
}
STANDING_SO_WHAT = [
    'How Seoul moves Asian markets: South Korea is about a fifth of the main emerging-markets share index, and two chipmakers were '
    '44.6% of the KOSPI on 11 December 2026. Funds that need to sell Korea often sell Taiwan and others with it. That link is our '
    'reading of how index funds work, not something the price data proves.',
    'What a pullout threat is worth: President Trump tied US troops to a $90 billion trade gap on 18 December 2026. Even unfulfilled, '
    'it tells Pyongyang and Beijing that the guarantee has a price, and it tells Tokyo to plan for a day without it.',
    'What Pyongyang wants from Seoul: by its new constitution, nothing. It treats the South as a foreign enemy and prefers to deal '
    'with Washington directly, which leaves Seoul watching talks about its own security.',
    'What Beijing wants, as we read it: a South Korea that trades with China, stays quiet on Taiwan and hosts no more US missiles. It can get part '
    'of that without pressure if Washington does the pushing.',
]


def _china_line(kept):
    """spoke:china:south_korea, from articles that name both sides."""
    try:
        import china_line
    except ImportError:
        return []
    return ['china'] if china_line.update('south_korea', kept, source='rhetoric_tracker_south_korea') else []


CONFIG = {
    'slug': 'south_korea', 'name': 'South Korea', 'flag': '🇰🇷', 'version': VERSION, 'facts_as_of': '2026-12-24',
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {
        'kbs_world': {'url': 'http://world.kbs.co.kr/rss/rss_news.htm?lang=e', 'name': 'KBS World', 'language': 'en', 'max': 30},
    },
    'google_queries': [
        ('"South Korea" military OR missile OR border', 'en-US', 'US'),
        ('North Korea missile South Korea JCS', 'en-US', 'US'),
        ('DMZ OR "demarcation line" Korea', 'en-US', 'US'),
        ('USFK OR "Forces Korea" OR "Camp Humphreys"', 'en-US', 'US'),
        ('Trump "South Korea" troops OR OPCON OR alliance', 'en-US', 'US'),
        ('"South Korea" tariff OR "Section 301" OR USTR', 'en-US', 'US'),
        ('Samsung "SK hynix" China export controls OR license', 'en-US', 'US'),
        ('"South Korea" China "Yellow Sea" OR sanctions OR KADIZ', 'en-US', 'US'),
        ('"South Korea" Japan Takaichi OR Dokdo OR trilateral', 'en-US', 'US'),
        ('KOSPI won foreign investors', 'en-US', 'US'),
        ('KOSPI Nikkei Taiex Asian shares', 'en-US', 'US'),
        ('Korean shipbuilders OR "Hanwha Ocean" OR "HD Hyundai"', 'en-US', 'US'),
        ('"Constitutional Court" OR "National Assembly" "Lee Jae Myung"', 'en-US', 'US'),
        ('site:en.yna.co.kr', 'en-US', 'US'),
        ('북한 미사일 OR 군사분계선', 'ko', 'KR'), ('주한미군 OR 전작권', 'ko', 'KR'), ('대미 관세 협상', 'ko', 'KR'),
        ('코스피 환율 외국인', 'ko', 'KR'), ('서해 구조물 OR 한중', 'ko', 'KR'), ('대법원장 탄핵 헌법재판소', 'ko', 'KR'),
    ],
    'gdelt_langs': (('eng', 'gdelt_en'), ('kor', 'gdelt_ko')),
    'gdelt_en': ['"South Korea" (missile OR troops OR border)', '"South Korea" (tariff OR KOSPI OR chips)',
                 '"South Korea" China ("Yellow Sea" OR sanctions)'],
    'gdelt_ko': ['북한 미사일', '코스피 OR 관세'],
    'newsapi_queries': ['"South Korea" AND (troops OR missile OR tariff OR KOSPI)'],
    'brave_queries': ['South Korea troops tariff missile KOSPI'],
    'bluesky_target': 'south_korea',
    'context_terms': tuple(_KR_CONTEXT),
    'own_outlets': ('yonhap', 'korea times', 'korea herald', 'korea joongang', 'koreajoongangdaily', 'chosun', 'hankyoreh',
                    'dong-a', 'kbs world', 'seoul economic', 'sedaily', 'businesskorea', 'maeil', 'aju press', 'yna.co.kr'),
    'own_tld': '.co.kr/',
    # One publisher, two titles: together they are one outlet, so they never confirm each other.
    'outlet_names': {'nk news': 'NK News / Korea Pro', 'nknews.org': 'NK News / Korea Pro',
                     'korea pro': 'NK News / Korea Pro', 'koreapro.org': 'NK News / Korea Pro'},
    # A video game with a "DMZ" mode is not news about the border.
    'not_news': ('call of duty', 'modern warfare', 'warzone', 'video game', 'playstation', 'xbox', 'gameplay'),
    # K-pop, drama and sport carry the country's name and nothing this page is about.
    'foreign_markers': ('k-pop', 'kpop', 'k-drama'),
    'statement_events': ('troop_threat_kr',),
    'exclusions': {
        'troop_threat_kr': ('no discussions', 'no plan to withdraw', 'rules out', 'denies', '논의 없', '사실무근'),
        'troop_cut_ordered_kr': ('denies', 'no plan', 'no discussions', 'could', 'threatens'),
        'attack_on_south': ('exercise', 'drill', 'simulation', 'anniversary', '2010', 'cyberattack', 'cyber attack', 'war game'),
        'naval_clash_kr': ('anniversary', '1999', '2002', '2010', 'drill'),
        'border_fire_kr': ('exercise', 'drill', 'anniversary', '2010', '2014', 'thailand', 'cambodia', 'ukraine', 'gaza', 'israel'),
        'nuclear_test_kr': ('since 2017', 'anniversary', 'could conduct', 'ready to conduct', 'preparing'),
        'icbm_test_kr': ('minuteman', 'us air force', 'u.s. air force'),
        'missile_test_kr': ('japan test-fires', 'us test-fires', 'south korea test-fires', 'south korea test-fired', 'taiwan',
                            'hyunmoo'),
        'martial_law_kr': ('2024', 'yoon', 'anniversary', 'trial', 'sentenced', 'insurrection'),
        'kadiz_kr': ('japan\'s air defense', 'taiwan\'s air defense', 'taiwan'),
        'china_sanctions_kr': ('suspends', 'suspended', 'suspension', 'lifts', 'extends pause'),
        'yellow_sea_kr': ('removes', 'removed'),
        'chip_supply_kr': ('averted', 'called off'),
        'mass_protest_kr': ('2024', '2025'),
        'mine_blast_kr': ('anniversary', 'fishing', 'coal', 'ukraine', 'cambodia', 'thailand'),
    },
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {a: c['vector'] for a, c in ACTORS.items()},
    'vector_pressure': {'dprk': 'kinetic', 'border': 'kinetic', 'alliance': 'diplomatic', 'trade': 'economic', 'china': 'economic',
                        'japan': 'diplomatic', 'markets': 'economic', 'governance': 'governance'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('South Korea reads quiet this cycle. What would change that: fire across the border, an order to cut US '
                      'troops, new tariffs, or Chinese sanctions on Korean firms.'),
    'background': MEANINGS['alliance']['plain'],
    'spokes': [('us', 'us_troops', 'guarantor_ally', _US_WHY)],
    'spoke_builder': _china_line,
    'hub_names': {'us': 'US', 'china': 'China'},
    'fingerprints': {'south_korea_attack': ['attack_on_south', 'naval_clash_kr', 'border_fire_kr'],
                     'south_korea_troops': ['troop_threat_kr', 'troop_cut_ordered_kr'],
                     'south_korea_market_shock': ['trading_halt_kr', 'kospi_plunge_kr']},
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_south_korea_rhetoric(force=False):
    return tracker.scan(force=force)


def register_south_korea_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=600)
