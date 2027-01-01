"""
level_reasons.py -- Asifah Analytics -- Asia backend
v1.1.0 -- 24 December 2026

WHY A COUNTRY IS AT ITS LEVEL, in plain words, for the regional map panel, the
country cards and the regional summary.

The house rule: "Country X is at L3, which means that there is a 'confrontation'
posture, and it's because of Y." The answer comes first, then the reason, then
the source. Short sentences, one idea in each, active voice, common words.

    Pakistan is at L4, a coercion posture.
    Pakistan launched airstrikes in Afghanistan this week.
    The Taliban say they struck back.
    Source: "Pakistan launches airstrikes in Afghanistan, Taliban say 12 killed" (Reuters).

HOW IT STAYS HONEST
  * It reads only the headlines the tracker saved with its result. No fetch.
  * Each headline is read again with the same rules that set the levels
    (asia_signal_matcher.py). A sentence below is used only when a saved
    HEADLINE fires its rule, and that headline is shown as the source.
  * A story louder than the country's level, in one outlet only, is never the
    reason: the level rule held it back. In two or more outlets it can be.
  * "Fewer stories than usual" is never a reason for a level.
  * With no such headline it says so, and quotes the strongest report.
  * A neighbor's level is never the reason. Threats aimed at the country can be
    (threat_pairs.py): a pattern that lifted the level, or one line for a flag.

PUBLIC API
  build(theatre, raw, level, name) -> {'level', 'label', 'lead', 'reason', 'source',
                                       'headline', 'outlet', 'url', 'text', 'pressure_type'}
  'pressure_type' is there only for a country in _TYPES at L2 or higher.
Never raises.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""
import re

import asia_signal_matcher as _m

VERSION = '1.3.0'   # Dec 30 2026: one leader's warning is told as one side's words, with the river, drone and unrest lines.
#                     Dec 30 2026: India's reason states its type of pressure, for the GPI map. Dec 28 2026: politics at home, capped at L2, never explains a higher level. Dec 24 2026: no reason from a neighbor's level; threats aimed at the country (threat_pairs.py)
_WORD = {0: 'monitoring', 1: 'rhetoric', 2: 'warning', 3: 'confrontation', 4: 'coercion', 5: 'active conflict',
         6: 'red line breached'}

# Which of the matcher's rule sets can set each country's level. China's level
# counts only what China does, so its neighbours' answers are left out.
_P = _m.PROFILES
_SETS = {
    'china': {k: v for k, v in _P['china'].items() if k in ('pla_operational', 'tao', 'mfa_globaltimes', 'xi_cmc', 'economic_coercion')},
    'taiwan': _P['taiwan'], 'japan': _P['japan'], 'vietnam': _P['vietnam'], 'philippines': _P['philippines'],
    'dprk': _P['dprk'], 'afghanistan': _P['afghanistan'],
    'pakistan': _m.PAKISTAN_VECTORS, 'india': _m.INDIA_VECTORS,
}

# What each rule means for a general reader. Each line says no more than the
# rule itself requires a headline to say. Most rules look for words, not for who
# did what to whom, so most lines name both sides. Earlier lines win a tie.
_SAY = {
    'nuclear_test': 'North Korea tested a nuclear weapon this week.',
    'lethal': {'vietnam': 'A deadly incident at sea involved China and Vietnam this week.',
               'philippines': 'A deadly incident at sea involved China and the Philippines this week.'},
    'cross_border_strikes': 'India and Pakistan launched strikes across their border this week.',
    'pakistan_strikes': 'Pakistan launched airstrikes in Afghanistan this week.',
    'declared_operation': 'China announced an operation at sea near Taiwan this week.',
    'pla_heavy': 'China held or announced major military activity near Taiwan this week.',
    'mdt_invoked': 'Reports say the US and Philippines defense treaty was invoked this week.',
    'contact': {'vietnam': 'China and Vietnam had a clash at sea this week.',
                'philippines': 'China and the Philippines had a clash at sea this week.'},
    'kinetic_contact': 'Chinese and Japanese forces had a dangerous encounter this week.',
    'senkaku_contact': 'Ships had a dangerous encounter near the Senkaku Islands this week.',
    'missile_at_japan': 'North Korea\u2019s missiles put Japan on watch this week.',
    'long_range_launch': 'North Korea launched a long-range missile or a satellite this week.',
    'lac_clash': 'A clash on the border between India and China is in the news this week.',
    'loc_fire': 'India and Pakistan exchanged fire across the line that divides Kashmir this week.',
    'air_combat': 'India or Pakistan shot down the other\u2019s aircraft this week.',
    'iskp_attack': 'The Islamic State group is linked to an attack this week.',
    'militant_attack': {'philippines': 'Militants attacked in the southern Philippines this week.',
                        'pakistan': 'Militants attacked in northwest Pakistan this week.'},
    'baloch_attack': 'An attack hit Balochistan, in southwest Pakistan, this week.',
    'baloch_claim': 'An armed Baloch group says that it carried out attacks in Pakistan this week. This is the group\u2019s own claim.',
    'ttp_attack': 'The Pakistani Taliban are linked to an attack this week.',
    'attack_on_chinese': 'An attack on Chinese people in Afghanistan is in the news this week.',
    'missile_launch': 'North Korea launched a missile this week.',
    'border_incident': 'North and South Korea had an incident on their border this week.',
    'fighting_for_russia': 'North Korea\u2019s part in Russia\u2019s war in Ukraine is in the news this week.',
    'border_clash': 'Clashes, closures or a truce on the Afghan border are in the news this week.',
    'kashmir_militancy': 'Militants and troops fought in Kashmir this week.',
    'india_pak_threat': 'India and Pakistan traded threats this week.',
    'india_pak_measure': 'India and Pakistan took or announced measures against each other this week.',
    'lac_buildup': 'China and India added troops or works on their border.',
    'pla_presence': 'Chinese ships or aircraft operated near a neighbor this week.',
    'military_presence': 'Chinese ships or aircraft operated near Japan this week.',
    'senkaku_incursion': 'Chinese ships operated near the Senkaku Islands this week.',
    'southwest_military': 'Chinese ships or aircraft operated near Japan\u2019s southwest islands this week.',
    'drills_near_japan': 'Chinese drills near Taiwan came close to Japan this week.',
    'russia_military_japan': 'Russian ships or aircraft operated near Japan this week.',
    'gray_zone': {'vietnam': 'Chinese ships pressed Vietnam at sea this week.',
                  'philippines': 'Chinese ships pressed the Philippines at sea this week.'},
    'sovereignty_claim': 'Claims to disputed waters are in the news this week.',
    'threat_of_force': 'China used the language of force or punishment this week.',
    'beijing_threat': 'China and Taiwan traded warnings or threats this week.',
    'tao_threat': 'China\u2019s Taiwan office used the language of punishment or independence this week.',
    'xi_on_force': 'Xi Jinping or China\u2019s top military body threatened force, set a date or told the troops to get ready this week.',
    'econ_measure': {'china': 'Trade curbs between China and other countries are in the news this week.',
                     'vietnam': 'Trade curbs between China and Vietnam are in the news this week.',
                     'philippines': 'Sanctions or trade curbs between China and the Philippines are in the news this week.'},
    'econ_on_taiwan': 'Sanctions or trade curbs between China and Taiwan are in the news this week.',
    'survival_threatening': 'Japan\u2019s leaders said a crisis over Taiwan could threaten Japan itself.',
    'deployment': 'Japan moved forces, or planned to, this week.',
    'fracture': 'The fight over the Duterte family split Philippine politics this week.',
    'beijing_pull': 'The Duterte camp\u2019s ties to China are in the news this week.',
    'process_strain': 'The peace process in the southern Philippines is under strain this week.',
    'militant_activity': 'Reports name militant activity in the southern Philippines this week.',
    'diplomatic_protest': 'The Philippines and China are in a diplomatic dispute this week.',
    'posture_action': 'Philippine forces were active in disputed waters this week.',
    'alliance_military': 'US forces or weapons in the Philippines are in the news this week.',
    'partner_military': 'The Philippines deepened military ties with other partners this week.',
    'us_trade_coercion': 'US tariffs, sanctions or visa limits on India are in the news this week.',
    'vn_maritime_action': 'Vietnam\u2019s ships or island works are in the news this week.',
    'us_vn_security': 'US and Vietnam military ties are in the news this week.',
    'us_arms_taiwan': 'US arms for Taiwan are in the news this week.',
    'taiwan_military': 'Taiwan\u2019s defense against China is in the news this week.',
    'alliance_commitment': 'US defense of Japan is in the news this week.',
    # L2
    'coercive_words': 'China and Japan traded protests, warnings or trade curbs this week.',
    'mfa_words': 'China traded protests or warnings with another government this week.',
    'beijing_words': {'taiwan': 'China and Taiwan traded protests or warnings this week.',
                      'vietnam': 'China and Vietnam traded protests or warnings this week.',
                      'philippines': 'China and the Philippines traded protests or warnings this week.'},
    'nk_threat_japan': 'North Korea and Japan were at odds this week.',
    'russia_words_japan': 'Russia and Japan were at odds this week.',
    'state_media_threat': 'North Korea used its state media to warn or accuse others this week.',
    'kim_orders': 'Kim Jong Un is in the news on weapons, orders or threats this week.',
    'yo_jong_speaks': 'Kim Yo Jong, Kim Jong Un\u2019s sister, made a new statement this week.',
    'build_up': 'North Korea\u2019s weapons programs are in the news this week.',
    'alliance_posture': 'South Korea and the US spoke or acted on North Korea this week.',
    'pakistan_pressure': 'Pakistan and Afghanistan were at odds over the border, refugees or talks this week.',
    'iran_pressure': 'Iran and Afghanistan dealt with migrants, water or border issues this week.',
    'repression': 'Taliban limits on people\u2019s rights are in the news this week.',
    'china_india_tension': 'China and India argued over their border this week.',
    'india_pak_tension': 'India and Pakistan were at odds this week.',
    'border_drone': 'A drone crossed, or came near, the line between India and Pakistan this week.',
    'river_dispute': 'India and Pakistan are at odds this week over water in the rivers that they share.',
    'kashmir_unrest': 'Protests in Kashmir turned deadly or violent this week.',
    'baloch_unrest': 'Unrest continued in Balochistan, in southwest Pakistan, this week.',
    'wps_presence': 'Chinese ships were in waters the Philippines claims this week.',
    'scs_presence': 'China and Vietnam are both active in the South China Sea this week.',
    'state_on_china': 'Philippine leaders spoke about China or the disputed sea this week.',
    'posture_monitor': 'Philippine forces watched or challenged Chinese ships this week.',
    'court_case': 'The court case against former president Rodrigo Duterte is in the news this week.',
    'faction': 'Politics around the Duterte family are in the news this week.',
    'vn_sovereignty': 'Vietnam spoke up for its claims at sea this week.',
    'senkaku_mention': 'China and Japan argued over the Senkaku Islands this week.',
    'pm_on_china_taiwan': 'Japan\u2019s leaders spoke about China and Taiwan this week.',
    # Ties, talks and mentions: said as such, never as pressure.
    'tao_statement': 'China\u2019s Taiwan office made statements on Taiwan this week.',
    'xi_on_taiwan': 'Xi Jinping and Taiwan are in the news together this week.',
    'econ_pressure': 'China\u2019s trade is under pressure this week.',
    'us_taiwan': 'US support for Taiwan is in the news this week.',
    'resilience': 'Taiwan worked on its civil defense this week.',
    'southwest_mention': 'Japan\u2019s southwest islands and China are in the news together this week.',
    'alliance': {'japan': 'The US and Japan alliance is in the news this week.',
                 'philippines': 'The US and Philippines alliance is in the news this week.'},
    'us_vn': 'US ties with Vietnam are in the news this week.',
    'econ_link': 'Trade between China and the Philippines is in the news this week.',
    'partner_security': 'The Philippines worked with other partners on security this week.',
    'process': 'The peace process in the southern Philippines is in the news this week.',
    'russia_ties': {'dprk': 'North Korea\u2019s ties with Russia are in the news this week.',
                    'afghanistan': 'Russia\u2019s ties with the Taliban are in the news this week.'},
    'china_ties': {'dprk': 'North Korea\u2019s trade or talks with China are in the news this week.',
                   'afghanistan': 'China\u2019s trade, mines or talks in Afghanistan are in the news this week.'},
    'iskp_activity': 'The Islamic State group in Afghanistan is in the news this week.',
    'ttp_activity': 'The Pakistani Taliban are in the news this week.',
    'un_report': 'The UN or rights groups reported on harm or rights in Afghanistan this week.',
    'drugs': 'The Afghan drug trade is in the news this week.',
    'china_claims': 'China\u2019s claims or dams on the Indian border are in the news this week.',
    'us_india_trade': 'US and India trade talks are in the news this week.',
    'tension': 'China and Japan are at odds this week.',
    'routine_response': 'Japan\u2019s forces watched or answered foreign forces this week.',
}
_ORDER = {r: i for i, r in enumerate(_SAY)}
# A tie, a talk or a mention explains a level only when no threat or act does.
_SOFT = set(list(_SAY)[_ORDER['tao_statement']:]) | {'court_case', 'faction'}
_LEADS = re.compile(r"^\s*(?:[(\[](?:\d+\w* )?(?:LEAD|LD|URGENT|BREAKING|EDITORIAL|WATCH|VIDEO|UPDATED?)[)\]]|(?:BREAKING|WATCH|VIDEO|EXCLUSIVE|UPDATED?)\s*[:|])\s*", re.I)

# A headline that names a plain event no rule reads: (level, rule, words).
_CANNON = re.compile(r"\bchin(?:a|ese)\b.{0,60}\bwater[- ]?cannon\w*\b.{0,60}\b(?:philippine\w*|filipino\w*|manila|pcg|bfar|brp)\b"
                     r"|\b(?:philippine\w*|filipino\w*|pcg|bfar|brp)\b.{0,60}\bwater[- ]?cannon\w*\b.{0,60}\bchin(?:a|ese)\b", re.I)
_NAMED = {'philippines': [(3, 'gray_zone', _CANNON), (2, 'wps_presence', re.compile(r"\bchin(?:a|ese)\b.{0,40}\bpatrol\w*\b.{0,30}\b(?:sabina|scarborough|second thomas|thitu)\b", re.I))]}
# China's protest here is to Japan. The Philippines only shares the headline.
_THIRD_PARTY = {('philippines', 'beijing_words'): re.compile(r"\bback\w*\b.{0,20}\bjapan\b", re.I),
                ('philippines', 'diplomatic_protest'): re.compile(r"\bback\w*\b.{0,20}\bjapan\b", re.I)}
# The tracker stops these at a level (ACTOR_LEVEL_CAP), so they never explain a higher one. On Dec 28 a Chinese
# water cannon attack put the Philippines at L3, and the regional page gave Sara Duterte's conviction as the reason.
_STOPS_AT = {('philippines', 'duterte_faction'): 2}
# A more exact first sentence, used only when a saved headline says it.
# When the lead report is the army's own operation, the sentence says so. "Security forces successfully
# ambushed militants in Sibi" (Dec 31 2026) read as "An attack hit Balochistan".
_FORCES_OP = re.compile(r"\b(?:security forces|forces|troops|soldiers|army|police|ctd|fc|frontier corps|counter-?terrorism department)\b"
                        r"(?:\s+\w+){0,3}?\s+(?:ambush\w*|kill\w*|neutrali[sz]\w*|eliminat\w*|raid\w*|foil\w*|repuls\w*|repel\w*|arrest\w*|captur\w*|target\w*)"
                        r"(?:\s+\w+){0,3}?\s+(?:militants?|terrorists?|insurgents?|separatists?|fighters|attackers|khawarij|hideouts?)\b", re.I)
_LEAD_EXACT = {
    'baloch_attack': [(_FORCES_OP, 'Security forces fought militants in Balochistan, in southwest Pakistan, this week.')],
}
_EXACT = {
    'gray_zone': [(_CANNON, 'Chinese ships used a water cannon on a Philippine ship this week.')],
    'wps_presence': [(re.compile(r"\bchin(?:a|ese)\b.{0,40}\bpatrol\w*\b.{0,30}\bsabina\b", re.I),
                      'China patrols near Sabina Shoal, which the Philippines also claims.')],
    'build_up': [(re.compile(r"\b(?:vow\w*|pledg\w*|call\w*|order\w*)\b.{0,60}\b(?:nuclear expansion|expand\w* (?:its )?nuclear|more nuke\w*|more nuclear)\b", re.I),
                  'Kim Jong Un\u2019s government said it will expand its nuclear weapons.')],
    'fracture': [(re.compile(r"\bduterte\b.*\bimpeach\w*\b.*\b(?:convict\w*|verdict)\b|\bconvict\w*\b.*\bduterte\b.*\bimpeach", re.I),
                  'Sara Duterte, who was vice president, was convicted in her impeachment trial.')],
    'india_pak_tension': [
        (re.compile(r"\bsummons?\b.{0,60}\b(?:diplomats?|envoys?|high commissioner)\b.*\b(?:intruder|border|bsf|infiltrat\w*|intrusion|kill\w*|shoot\w*)\b", re.I),
         'India and Pakistan are in dispute over an incident on their border, and a diplomat was summoned.'),
        (re.compile(r"\bbsf\b.{0,40}\b(?:kill\w*|shot|shoots|neutrali[sz]\w*)\b", re.I),
         'Indian border guards shot a man on the border with Pakistan.')],
}
# One leader's warning (kashmir_words.py): said as one side's words, not as threats traded.
_ONE_LEADER = {'pakistan defence minister': 'Pakistan\u2019s defense minister warned India this week.', 'pakistan army chief': 'Pakistan\u2019s army chief warned India this week.',
               'pakistan army spokesman': 'Pakistan\u2019s army warned India this week.', 'pakistan prime minister': 'Pakistan\u2019s prime minister warned India this week.',
               'pakistan foreign minister': 'Pakistan\u2019s foreign ministry warned India this week.', 'pakistan party leader': 'A political leader in Pakistan warned India this week.',
               'india defence minister': 'India\u2019s defense minister warned Pakistan this week.', 'india prime minister': 'India\u2019s prime minister warned Pakistan this week.',
               'india home minister': 'India\u2019s home minister warned Pakistan this week.', 'india foreign minister': 'India\u2019s foreign ministry warned Pakistan this week.',
               'india army chief': 'India\u2019s military chiefs warned Pakistan this week.', 'india security adviser': 'India\u2019s security adviser warned Pakistan this week.',
               '?': 'India or Pakistan warned the other this week.'}
# A second sentence, used only when a saved headline says it.
_ALSO = {
    'build_up': [
        (re.compile(r"\bn(?:orth|\.) korea\b.{0,40}\b(?:accus\w*|warn\w*|threaten\w*)\b.{0,60}\bjapan\b"
                    r"|\bn(?:orth|\.) korea\b.{0,80}\bthreaten\w*\b.{0,30}\bjapan\b", re.I), 'It also made threats about Japan.'),
    ],
    'pakistan_strikes': [
        (re.compile(r"\b(?:afghan\w*|taliban|kabul)\b.{0,60}\b(?:retaliat\w*|hits? back|struck back|strikes? back|claims?)\b.{0,60}"
                    r"\b(?:strikes?|airstrikes?|attacks?)\b", re.I), 'The Taliban say they struck back.'),
    ],
    'declared_operation': [
        (re.compile(r"\bover (?:the )?japan\b|\bjapan[- ](?:and[- ])?philippines?\b", re.I),
         'It came as Japan and the Philippines held talks on their sea boundary.'),
    ],
}
# A headline that doubts or denies the event is a poor source for it.
_DOUBT = re.compile(r"\b(?:den(?:y|ies|ied)|shrugs? off|reject\w*|dismiss\w*|claims?|claimed|hilarious|alleged\w*|fact.?check)\b", re.I)
_FEEDS = re.compile(r"^(?:googlenews|google news|gnews|gdelt|rss|newsapi|brave|bing)\b", re.I)
_NAMES = {'dawn': 'Dawn', 'china military (via scmp)': 'South China Morning Post', 'scmp': 'South China Morning Post',
          'telegram @scmpnews': 'South China Morning Post', 'dw.com': 'DW', 'dw': 'DW', 'reuters': 'Reuters', 'ap': 'AP',
          'globaltimes.cn': 'Global Times', 'kyivpost.com': 'Kyiv Post', 'thenews.com.pk': 'The News', 'aljazeera.com': 'Al Jazeera'}
_SHORT = {'nbc', 'bbc', 'cnn', 'abc', 'cbs', 'npr', 'ani', 'nhk', 'kbs', 'mbc', 'ap', 'afp', 'dw', 'upi', 'nk', 'usni', 'gma', 'un'}
_NONLATIN = _m._NONLATIN


# Dec 30 2026: India's tracker sends no signals, so nothing told the GPI map which type of
# pressure it is under, and the Overlap view counted zero for it at L2. The type goes with the
# reason: the rule that the reason comes from, or else the strongest line that is at the level.
# It names a type and nothing else. No level, score or signal reads it.
_TYPES = {
    'india': {
        'rules': {'lac_clash': 'kinetic', 'lac_buildup': 'kinetic', 'cross_border_strikes': 'kinetic', 'loc_fire': 'kinetic', 'air_combat': 'kinetic',
                  'kashmir_militancy': 'kinetic', 'china_claims': 'diplomatic', 'china_india_tension': 'diplomatic',
                  'india_pak_threat': 'diplomatic', 'india_pak_measure': 'diplomatic', 'india_pak_tension': 'diplomatic',
                  'border_drone': 'kinetic', 'river_dispute': 'diplomatic', 'kashmir_unrest': 'governance',
                  'us_trade_coercion': 'economic', 'us_india_trade': 'economic'},
        'actors': {'adversary_crossreads': 'diplomatic', 'mea': 'diplomatic', 'armed_forces': 'kinetic',
                   'economic_statecraft': 'economic', 'pmo': 'governance', 'opposition': 'governance',
                   'hindutva_ideological': 'governance'},
    },
}


def _pressure_type(theatre, raw, level, rule):
    """The type of pressure behind the level, or '' when nothing states one."""
    types = _TYPES.get(theatre)
    if not types or level < 2:
        return ''
    if rule in types['rules']:
        return types['rules'][rule]
    actors = raw.get('actors') if isinstance(raw.get('actors'), dict) else {}
    at = {}
    for key in types['actors']:
        lv = (actors.get(key) or {}).get('level') if isinstance(actors.get(key), dict) else 0
        at[key] = lv if isinstance(lv, int) else 0
    top = max(at, key=at.get)       # a tie goes to the first in the list
    return types['actors'][top] if at[top] >= 2 else ''


def _s(x):
    if isinstance(x, dict):
        x = x.get('name')
    return ' '.join(str(x or '').split())


def outlet(item):
    """The paper's own name, never a feed's label."""
    title = _s(item.get('title'))
    tail = title.rsplit(' - ', 1)[1].strip() if ' - ' in title else ''
    own = _s(item.get('source')) or _s(item.get('outlet'))
    if tail and len(tail) <= 60 and len(tail.split()) <= 6:
        name = tail
    elif own and not _FEEDS.match(own):
        name = re.sub(r"\s*\((?:PK|IN|JP|PH|VN|KR|AU) query\)$", '', own)
    else:
        name = _s(item.get('outlet'))
        name = '' if _FEEDS.match(name) or name.lower() == 'unknown' else name
    if not name or 'news.google' in name:
        host = re.sub(r'^https?://(?:www\.|en\.|m\.)?', '', _s(item.get('url'))).split('/')[0]
        name = '' if 'google' in host else host
    if name.islower() and '.' not in name:
        name = ' '.join(w.upper() if w in _SHORT else w.capitalize() for w in name.split())
    return _NAMES.get(name.lower(), name)


def _saved(raw):
    """Every headline the tracker saved with its result."""
    out, seen = [], set()

    def add(lst):
        for a in lst if isinstance(lst, list) else []:
            if not isinstance(a, dict):
                continue
            t = _s(a.get('title') or a.get('headline'))
            key = re.sub(r'\W+', '', _m.headline_of({'title': t}).lower())[:90]
            if t and key not in seen:
                seen.add(key)
                out.append(dict(a, title=t))
    cooc = raw.get('cooccurrence') or {}
    for box in ('actors', 'vectors'):
        for r in (cooc.get(box) or {}).values() if isinstance(cooc.get(box), dict) else []:
            add((r or {}).get('examples'))
    add(raw.get('evidence'))
    for lst in (raw.get('vector_matches') or {}).values() if isinstance(raw.get('vector_matches'), dict) else []:
        add(lst)
    for box in ('actors', 'actor_results', 'actor_summaries'):
        for r in (raw.get(box) or {}).values() if isinstance(raw.get(box), dict) else []:
            if isinstance(r, dict):
                add(r.get('top_articles'))
                add(r.get('articles'))
    add(raw.get('top_headlines'))
    add(raw.get('top_articles'))
    return out


def _stored(theatre, raw, level):
    """The article that set an L3 or higher in its text when no headline says it."""
    best = None
    cooc = raw.get('cooccurrence') or {}
    for box in ('actors', 'vectors'):
        for key, r in (cooc.get(box) or {}).items() if isinstance(cooc.get(box), dict) else []:
            for a in (r or {}).get('examples') or []:
                if key in _SETS.get(theatre, {}) and level <= _STOPS_AT.get((theatre, key), 6) and a.get('level') == level and a.get('rule') in _SAY and a.get('title') \
                        and not _m.asking(a) and (r.get('level') or 0) >= level:
                    if best is None or int(r.get('outlets') or 0) > best[2]:
                        best = (a['rule'], [a], int(r.get('outlets') or 0))
    return best[:2] if best else None


def _leaders_heard(theatre, raw):
    """The leaders of India and Pakistan whose warnings are in the saved headlines."""
    out = set()
    if theatre in ('india', 'pakistan'):
        for a in _saved(raw):
            nt = _m.norm(_m.headline_of(a))
            if _m.fire_rules(nt, _m.INDIA_VECTORS['pakistan_loc'], nt)[1] == 'india_pak_threat':
                out.add(_m._K.speaker(_m.headline_of(a)))
    return out - {'?'} if len(out) > 1 else out


def _find(theatre, raw, level):
    """(rule, [headlines]) that best explains the level, or None."""
    groups, louder = {}, {}
    leaders = _leaders_heard(theatre, raw)
    for a in _saved(raw):
        if _m.asking(a):
            continue
        story = _m.story_kind(a) if theatre in ('india', 'pakistan') else {}
        nt = _m.norm(_m.headline_of(a))
        for lv, rule, rx in _NAMED.get(theatre, ()):
            if lv <= level and rx.search(a['title']):
                groups.setdefault((lv, rule), {}).setdefault((outlet(a) or '?').lower(), a)
        for actor, rules in _SETS.get(theatre, {}).items():
            if level > _STOPS_AT.get((theatre, actor), 6):
                continue
            if story.get('skip') and actor in _m._STORY_LINES:
                continue
            lv, rule, _ = _m.fire_rules(nt, rules, nt)
            lv = min(lv, _STOPS_AT.get((theatre, actor), 6))
            if story and actor == 'china_lac':
                lv = min(lv, story['max'])
            if rule == 'india_pak_threat' and len(leaders) < 2:
                lv = min(lv, 2)                 # one leader is one source: the matcher holds it at L2
            if lv and rule in _SAY and not ((theatre, rule) in _THIRD_PARTY and _THIRD_PARTY[(theatre, rule)].search(a['title'])):
                g = (groups if lv <= level else louder).setdefault((lv, rule), {})
                g.setdefault((outlet(a) or '?').lower(), a)
    for box in (groups, louder):    # a claim explains a level only when it set the line: the tracker saved it at L3 then
        for k in [k for k in box if k[1] == 'baloch_claim' and (_m.claim_sources(list(box[k].values())) < 2
                                                                or not any(int(a.get('level') or 0) >= 3 for a in box[k].values()))]:
            del box[k]
    held = {k: g for k, g in louder.items() if len([a for a in g.values() if not _DOUBT.search(a['title'])]) >= 2}
    if level >= 3 and held and not any(lv == level for lv, _ in groups):
        groups = held
    elif level >= 3 and not any(lv == level for lv, _ in groups):
        deep = _stored(theatre, raw, level)
        if deep:
            return deep
    if not groups:
        return None
    # The rule at the country's own level comes first, then the one most outlets carry.
    (lv, rule), g = min(groups.items(), key=lambda kv: (-kv[0][0], kv[0][1] in _SOFT, all(_DOUBT.search(a['title']) for a in kv[1].values()),
                                                       -min(2, len(kv[1])), -len(kv[1]) if kv[0][0] < 3 else 0,
                                                       _ORDER[kv[0][1]]))
    if lv < min(level, 2):
        return None
    arts = sorted(g.values(), key=lambda a: (bool(_DOUBT.search(a['title'])), bool(_NONLATIN.search(a['title'])),
                                             not outlet(a), len(a['title']) > 130))
    return rule, arts


def _cut(t, n=150):
    return t if len(t) <= n else t[:n].rsplit(' ', 1)[0].rstrip(' ,;:') + '\u2026'


def _join(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def _engine_event(raw, level):
    """South Korea and Australia keep their events by name."""
    hits = [t for t in raw.get('tripwires_global') or [] if isinstance(t, dict) and t.get('grade') == 'corroborated'
            and t.get('plain') and not t.get('green')]
    if not hits:
        return None
    order = {'surge': 4, 'high': 3, 'elevated': 2, 'normal': 1, 'low': 0}
    return max(hits, key=lambda x: (order.get(x.get('severity'), 0), len(x.get('outlets') or [])))


def _failed_scan(raw):
    """(first sentence, the rest) when the newest scan failed and an older reading
    stands, else None. scan_health.py writes it into the tracker's own result."""
    box = (raw.get('level_explainer') or {}).get('scan_health') if isinstance(raw.get('level_explainer'), dict) else None
    if not isinstance(box, dict) or box.get('state') not in ('kept', 'no_reading') or not _s(box.get('note')):
        return None
    m = re.match(r"(.+?(?:posture|reading)\.) (.+)$", _s(box['note']))
    return (m.group(1), m.group(2)) if m else (_s(box['note']), '')


def build(theatre, raw, level, name):
    try:
        return _build(theatre, raw if isinstance(raw, dict) else {}, int(level or 0), name)
    except Exception as e:
        print('[Level reasons] %s skipped: %s' % (theatre, str(e)[:120]))
        return None


def _build(theatre, raw, level, name):
    level = max(0, min(6, level))
    word = _WORD[level]
    lead = ('%s is at L0. The scan is running.' % name if level == 0 else
            '%s is at L6. A red line is breached.' % name if level == 6 else
            '%s is at L%d, %s %s posture.' % (name, level, 'an' if word[0] in 'aeiou' else 'a', word))
    # A failed scan: say when the reading was taken. The newest headlines can't explain it.
    old = _failed_scan(raw)
    if old:
        ex = raw['level_explainer']
        return {'level': level, 'label': word, 'lead': old[0], 'reason': old[1], 'source': '', 'headline': _s(ex.get('headline')),
                'outlet': _s(ex.get('outlet')), 'url': '', 'text': ' '.join(x for x in old if x)}
    reason, item, kind = '', None, ''
    found = _find(theatre, raw, level) if level and theatre in _SETS else None
    # Threats aimed at the country (SCORING_NOTES.md): a pattern that set the level is the reason.
    lift, watch = None, ''
    try:
        import threat_pairs
        lift, watch = threat_pairs.lift_reason(raw, level), threat_pairs.watch_line(raw) if level else ''
    except Exception:
        pass
    fell, fell_too = None, ''
    try:
        import leader_exit
        fell, fell_too = leader_exit.reason(raw, level), leader_exit.also(raw, level)
    except Exception:
        pass
    if level == 0:
        reason = 'No report shows pressure above normal this week.'
    elif fell:                      # Dec 27 2026: a leader's exit set the level (leader_exit.py)
        reason, item = fell
        kind = 'governance'
    elif lift:
        reason, item = lift
        kind = 'diplomatic'         # words aimed at the country, not an act
    elif found:
        rule, arts = found
        say = _SAY[rule]
        reason = say.get(theatre) if isinstance(say, dict) else say
        if reason:
            if rule in _LEAD_EXACT:     # a real attack leads before the army's own operation
                arts = sorted(arts, key=lambda a: any(rx.search(_m.headline_of(a)) for rx, _ in _LEAD_EXACT[rule]))
            item, kind = arts[0], _pressure_type(theatre, raw, level, rule)
            heard = _leaders_heard(theatre, raw) if rule == 'india_pak_threat' else ()
            if len(heard) == 1:
                reason = _ONE_LEADER.get(next(iter(heard)), reason)
            elif len(heard) > 1:            # two leaders of one country: nobody traded threats
                side = {w.split()[0] for w in heard}
                if len(side) == 1:
                    reason = {'pakistan': 'Two or more leaders in Pakistan warned India this week.',
                              'india': 'Two or more leaders in India warned Pakistan this week.'}.get(next(iter(side)), reason)
            for rx, exact in _EXACT.get(rule, ()):
                hit = next((a for a in arts if rx.search(_m.headline_of(a)) and not _DOUBT.search(a['title'])), None)
                if hit:
                    reason, item = exact, hit
            for rx, exact in _LEAD_EXACT.get(rule, ()):
                if rx.search(_m.headline_of(item)):
                    reason = exact
            for rx, more in _ALSO.get(rule, ()):
                if any(rx.search(a['title']) for a in _saved(raw)):
                    reason += ' ' + more
    if not reason:
        ev = _engine_event(raw, level)
        if ev:
            reason = 'More than one outlet reports %s.' % _s(ev['plain']).rstrip('.')
            items = [i for i in ev.get('items') or [] if isinstance(i, dict) and i.get('title')]
            item = min(items, key=lambda i: (';' in i['title'], bool(_NONLATIN.search(i['title'])), i['title'].rstrip().endswith('?')),
                       default=None)
    if not reason and level == 1:
        reason = 'Reports show talk, but no new threat or act this week.'
    if not reason:
        ex = raw.get('level_explainer') or {}
        reason = 'This week\u2019s reports together set the level. No single event stands out.'
        if ex.get('headline'):
            item = {'title': ex['headline'], 'outlet': ex.get('outlet')}
    if fell_too:
        reason += ' ' + fell_too
    if watch:
        reason += ' ' + watch       # threats were counted, and the level did not move
    head = _LEADS.sub('', _m.headline_of(item).strip()) if item else ''
    first = re.match(r"(.{40,}?[a-z)]{3})\. [A-Z]", head)          # a post: its first sentence is the headline
    head = _cut(first.group(1) if first else head)
    paper = outlet(item) if item else ''
    source = 'Source: \u201c%s\u201d%s.' % (head, ' (%s)' % paper if paper else '') if head else ''
    url = _s(item.get('url') or item.get('link')) if item else ''
    out = {'level': level, 'label': word, 'lead': lead, 'reason': reason, 'source': source, 'headline': head,
           'outlet': paper, 'url': url if url.startswith('https://') else '',
           'text': ' '.join(x for x in (lead, reason, source) if x)}
    if theatre in _TYPES and level >= 2:
        kind = kind or _pressure_type(theatre, raw, level, '')
        if kind:
            out['pressure_type'] = kind
    return out
