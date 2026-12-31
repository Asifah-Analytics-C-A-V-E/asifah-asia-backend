"""
hub_spoke_countries.py -- Asifah Analytics -- Asia backend
v1.2.0 -- 24 December 2026 (North Korea's lines: who is meeting whom)

China, North Korea and Russia lines for the Asia trackers: what kind of tie
each one is, and why it matters. hub_spokes.py (shared) does the reading and
grading, on articles each tracker has already fetched.

`why` is shown to the reader under the headline. Facts checked 24 December
2026; a line that names a date should be read again when it ages.
"""
import re

import hub_spokes
from us_spoke_countries import AU_WORDS

# On China's line the big miners and the leased port stand for Australia too.
hub_spokes._COUNTRY['australia'] = re.compile(
    AU_WORDS + r"|\bfortescue\b|\bbhp\b|\brio tinto\b|\bdarwin port\b|\bport of darwin\b", re.I)

# "Fortescue ends pricing dispute with China" is a quarrel settled, not a quarrel. Read on Australia's line only.
_SETTLED = re.compile(r"\b(?:end(?:s|ed|ing)?|resolv\w+|settl\w+)\b[\w\s,'\u2019\-]{0,30}\b(?:dispute|standoff|stand-off|row|fight|feud)\b", re.I)
_shared_threads_in = hub_spokes._threads_in

# The US, South Korea and Japan stand on one side of North Korea's story, so
# hub_spokes does not count one as a third party on another's line. That is
# right for threats and drills, which are aimed at all three. It is wrong for
# things that happen between two countries: "Trump says he may meet Kim
# Jong-un next year, calls trade with S. Korea 'unfair'" was shown as contact
# between North and South Korea. When an ally is in the headline too, these
# kinds of news count only on the line of the country they are about.
_KOREA_SIDE = ('us', 'south_korea', 'japan')
_BETWEEN_TWO = ('talks', 'pullback', 'money', 'penalties', 'arms')
_THREE_WAY = re.compile(r"\b(?:three|four|six)[ -](?:way|party|nation)\b|\btrilateral\b", re.I)
_TOPIC = re.compile(r"\bdiscuss\w*$|\b(?:talks|meeting|summit|dialogue|consultations?|negotiations|call)$", re.I)
_ABOUT = re.compile(r"^\s*(?:on|about|over|regarding)\b", re.I)


def _clauses(unit, names):
    """Split a headline at commas and the like, but not between two countries in a list."""
    out, start = [], 0
    for m in re.finditer(r"[,;:\u2014\u2026]\s+|\s[\u2013|-]\s", unit):
        if any(n.end() == m.start() for rx in names for n in rx.finditer(unit)) and any(rx.match(unit, m.end()) for rx in names):
            continue
        out.append((start, m.start()))
        start = m.end()
    return out + [(start, len(unit))]


def _joined(unit, here, allies):
    """Where 'US and South Korea' or 'Seoul, Tokyo' starts and ends, or None."""
    for h in here.finditer(unit):
        for a in (m for rx in allies for m in rx.finditer(unit)):
            first, second = (h, a) if h.start() < a.start() else (a, h)
            if re.fullmatch(r"[\s,&/\u2013-]*(?:and\s+)?", unit[first.end():second.start()], re.I):
                return first.start(), second.end()
    return None


def _is_this_pair(thread, unit, hub_rx, here, allies):
    """True when this kind of news in the headline is between North Korea and `here`."""
    if not any(rx.search(unit) for rx in allies) or _THREE_WAY.search(unit):
        return True
    near = lambda rxs, pos: hub_spokes._us._nearest(rxs, unit, pos)
    clauses, pair = _clauses(unit, [hub_rx, here] + allies), _joined(unit, here, allies)
    words = [m for rx in hub_spokes._T[thread] for m in rx.finditer(unit)]
    if thread == 'pullback':
        words += [m for m in hub_spokes._FALLING.finditer(unit)]       # hub_spokes turns falling trade into this
    for m in words:
        contact = thread in ('talks', 'pullback')
        if contact and pair:
            # "US and South Korea discuss North Korea" is about it, not with it.
            # "North Korea open to talks with US and South Korea" is with both.
            if pair[0] > m.start() and any(h.start() < m.start() for h in hub_rx.finditer(unit)):
                return True
            continue
        after = hub_rx.search(unit, m.end())
        gap = unit[m.end():after.start()] if after else ''
        if contact and after and _TOPIC.search(m.group(0)) and (_ABOUT.match(gap) or (
                m.group(0).lower().startswith('discuss') and not gap.strip())):
            continue                                                   # "... to discuss North Korea"
        two = _joined(unit, here, [hub_rx])
        if contact and two and two[1] <= m.start() and not any(rx.search(unit[two[1]:m.start()]) for rx in allies):
            return True                                                # "North Korea, South Korea hold talks as US watches"
        a, b = next(((a, b) for a, b in clauses if a <= m.start() < b), (0, len(unit)))
        part = unit[a:b]
        both = bool(hub_rx.search(part) and here.search(part))
        if both and (pair or not any(rx.search(part) for rx in allies)):
            return True
        far = min(near(allies, m.start()), near(allies, m.end()))
        ours = min(near([here], m.start()), near([here], m.end()))
        hub = min(near([hub_rx], m.start()), near([hub_rx], m.end()))
        if ours <= far and (hub <= far if contact else both):
            return True
    return False


def _threads_in(unit, hub_rx, here, others, hostile, *more):
    found = _shared_threads_in(unit, hub_rx, here, others, hostile, *more)
    if here is hub_spokes._COUNTRY['australia'] and 'friction' in found and _SETTLED.search(unit):
        found = (set(found) - {'friction'}) | {'talks'}
    if hub_rx is hub_spokes.HUBS['dprk'] and found:
        allies = [hub_spokes._COUNTRY[c] for c in _KOREA_SIDE if hub_spokes._COUNTRY[c] is not here]
        if len(allies) < len(_KOREA_SIDE):
            found = {t for t in found if t not in _BETWEEN_TWO or _is_this_pair(t, unit, hub_rx, here, allies)}
    return found


hub_spokes._threads_in = _threads_in

LINES = {
    # ── China's wheel ──
    ('china', 'taiwan'): {
        'node_class': 'adversary', 'hostile': True,
        'why': ('Beijing claims Taiwan and has never ruled out force. Taiwan makes most of the world\u2019s advanced chips, so '
                'a blockade would hit nearly every economy and could pull in the US and Japan.'),
    },
    ('china', 'japan'): {
        'node_class': 'adversary', 'hostile': True,
        'why': ('China has cut exports to Japan since its prime minister said in November 2025 that an attack on Taiwan '
                'could bring in Japanese forces. The two still trade heavily.'),
    },
    ('china', 'india'): {
        'node_class': 'adversary', 'hostile': True,
        'why': ('Two nuclear powers share a disputed border where soldiers died in 2020. New face-offs in 2026 are testing '
                'a slow thaw, and China also arms India\u2019s rival, Pakistan.'),
    },
    ('china', 'vietnam'): {
        'node_class': 'friction', 'hostile': True,
        'why': ('China is Vietnam\u2019s biggest trading partner and its rival at sea, where both claim the Paracel and Spratly '
                'islands. Hanoi tries to keep the trade and hold its ground.'),
    },
    ('china', 'philippines'): {
        'node_class': 'adversary', 'hostile': True,
        'why': ('China\u2019s coast guard presses Philippine ships and reefs at sea. The US is bound by treaty to defend the '
                'Philippines, so one bad collision could draw Washington in.'),
    },
    ('china', 'pakistan'): {
        'node_class': 'bri_corridor',
        'why': ('China supplies most of Pakistan\u2019s imported weapons and built the road and port route to Gwadar. Attacks on '
                'Chinese workers there test how far Beijing will go to protect it.'),
    },
    ('china', 'afghanistan'): {
        'node_class': 'bri_corridor',
        'why': ('China deals with the Taliban without formally recognizing them. It wants minerals, and it wants no '
                'militants crossing toward its own western border.'),
    },
    ('china', 'dprk'): {
        'node_class': 'client',
        'why': ('China handles nearly all of North Korea\u2019s official trade. That makes Beijing the one capital that could '
                'squeeze Pyongyang hard, though Russia\u2019s payments now give Kim another option.'),
    },
    ('china', 'australia'): {
        'node_class': 'friction', 'hostile': True,
        'why': ('China buys close to a third of Australia\u2019s exports and competes with it for influence in the Pacific islands. '
                'Watch iron ore, the port of Darwin and ships near the coast.'),
    },
    # ── North Korea's wheel ──
    ('dprk', 'russia'): {
        'node_class': 'expeditionary_supplier',
        'why': ('North Korea sends Russia troops, shells and missiles for the war in Ukraine. It earns money and possibly '
                'weapons know-how, which makes sanctions bite less.'),
    },
    ('dprk', 'china'): {
        'node_class': 'lifeline',
        'why': ('China is North Korea\u2019s economic lifeline: nearly all its official trade crosses that border. When the '
                'two are close, sanctions leak. When they cool, Kim leans harder on Russia.'),
    },
    ('dprk', 'south_korea'): {
        'node_class': 'adversary', 'hostile': True,
        'why': ('The Korean War ended in a truce, not a peace. Pyongyang now calls the South a hostile state, and greater '
                'Seoul, home to half the country, is within range of its guns.'),
    },
    ('dprk', 'japan'): {
        'node_class': 'adversary', 'hostile': True,
        'why': ('North Korean missiles have flown over Japan, which hosts the US bases that would support a war in Korea. '
                'Japanese citizens abducted decades ago still block normal ties.'),
    },
    ('dprk', 'us'): {
        'node_class': 'adversary', 'hostile': True,
        'why': ('North Korea builds missiles meant to reach US cities, and about 28,500 US troops are in South Korea. '
                'President Trump said in December 2026 that he will meet Kim next year.'),
    },
    ('dprk', 'iran'): {
        'node_class': 'proliferation_peer',
        'why': ('Iran\u2019s early long-range missiles were built on North Korean designs. New help would let Tehran rebuild '
                'faster after the 2026 war and give Pyongyang a paying customer.'),
    },
    # ── Russia's wheel ──
    ('russia', 'dprk'): {
        'node_class': 'peer',
        'why': ('North Korean troops, shells and missiles help Russia keep fighting in Ukraine. The 2024 treaty between '
                'them promises military help if either is attacked.'),
    },
    ('russia', 'india'): {
        'node_class': 'arms_client',
        'why': ('Much of India\u2019s military runs on Russian equipment, and India is a top buyer of Russian oil. That money helps '
                'Moscow and strains India\u2019s ties with Washington.'),
    },
    ('russia', 'afghanistan'): {
        'node_class': 'recognised_government',
        'why': ('In July 2025 Russia became the first country to formally recognize the Taliban government, and the '
                'two signed a military cooperation deal in May 2026. Neither wants US forces back.'),
    },
}


def run(hub, country, articles, **extra):
    """Write spoke:<hub>:<country>. Returns the payload, or None. Never raises."""
    try:
        cfg = dict(LINES.get((hub, country), {}), **extra)
        if (hub, country) == ('china', 'taiwan'):
            # Dec 31 2026: "China is preparing to attack Taiwan. Is the world ready?" is a column, and it led this line.
            import asia_signal_matcher as _asm
            articles = [a for a in articles or [] if not _asm.asking(a)]
        return hub_spokes.update(hub, country, articles, source=extra.get('source') or 'hub_spoke_countries', **{k: v for k, v in cfg.items() if k != 'source'})
    except Exception as e:
        print('[Hub spokes] %s:%s skipped: %s' % (hub, country, str(e)[:120]))
        return None
