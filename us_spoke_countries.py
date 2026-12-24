"""
us_spoke_countries.py -- Asifah Analytics -- Asia backend
v1.1.0 -- 24 December 2026 (South Korea and Australia added)

US lines for the Asia trackers: what kind of tie each one is, and why it
matters. us_spokes.py (shared) does the reading and grading, on articles each
tracker has already fetched.

`why` is shown to the reader under the headline. Facts checked 24 December
2026; a line that names a date should be read again when it ages.
"""
import re

import us_spokes

# Korean papers write "Korea" and "S. Korea" where others write "South Korea".
# Same dictionary, read on this backend only; "North Korea", the peninsula and
# the Korean War stay out.
us_spokes._RX['south_korea'] = re.compile(
    us_spokes.WORDS['south_korea'] + r"|\bs\. ?korean?s?\b|(?<!north )(?<!n\. )(?<!n\.)\bkorean?s?\b(?!\s+(?:peninsula|war)\b)", re.I)

# Not in the shared word list yet. The UN rapporteur Francesca Albanese is not the prime minister.
AU_WORDS = r"\baustralia(?:n|ns)?\b|\baussies?\b|\bcanberra\b|\baukus\b|\bpine gap\b|\bhmas\b|(?<!francesca )\balbanese\b"
us_spokes._RX['australia'] = re.compile(AU_WORDS, re.I)

COUNTRIES = {
    'taiwan': {
        'node_class': 'security_assistance',
        'why': ('Taiwan\u2019s defense rests on US weapons, and a $14 billion package has waited on President Trump since March '
                '2026. A sale moving, or not, is the signal both sides of the strait read.'),
    },
    'japan': {
        'node_class': 'guarantor_ally',
        'why': ('Japan hosts more US troops than any other country and is sharply raising its own defense budget. Any '
                'US defense of Taiwan would run through bases there.'),
    },
    'philippines': {
        'node_class': 'guarantor_ally',
        'why': ('A 1951 treaty commits the US to defend the Philippines, and US missile launchers now sit on Luzon. A '
                'clash at sea with China could draw Washington in.'),
    },
    'india': {
        'node_class': 'security_partner',
        'why': ('Washington wants India as a counterweight to China. An interim trade deal in December 2026 eased the '
                'tariff fight that had strained ties. India still buys Russian arms.'),
    },
    'vietnam': {
        'node_class': 'security_partner',
        'why': ('The US is Vietnam\u2019s biggest export market, and the two signed a trade deal in December 2026. Hanoi uses '
                'the tie to balance China without joining either side.'),
    },
    'pakistan': {
        'node_class': 'mediation',
        'why': ('Pakistan helped broker the US-Iran agreement in June 2026, which put Islamabad back in favor in '
                'Washington. That worries India and tests Pakistan\u2019s reliance on China.'),
    },
    'south_korea': {
        'node_class': 'guarantor_ally',
        'why': ('About 28,500 US troops defend South Korea. In December 2026 President Trump said he could pull them over trade, '
                'so allies from Tokyo to Warsaw are watching what protection costs.'),
    },
    'australia': {
        'node_class': 'guarantor_ally',
        'why': ('Australia plans to buy US nuclear-powered submarines and hosts US Marines and the Pine Gap listening post. '
                'A war over Taiwan would lean on its bases, so doubts on either side reach all of Asia.'),
    },
    'afghanistan': {
        'node_class': 'unrecognised_government',
        'why': ('Washington does not recognize the Taliban government and in March 2026 named Afghanistan a state sponsor of '
                'wrongful detention. Talks turn on Americans it says were taken there.'),
    },
}


def run(country, articles, **extra):
    """Write spoke:us:<country>. Returns the payload, or None. Never raises."""
    try:
        cfg = dict(COUNTRIES.get(country, {}), **extra)
        return us_spokes.update(country, articles, source='rhetoric_tracker_%s' % country, **cfg)
    except Exception as e:
        print('[US spokes] %s skipped: %s' % (country, str(e)[:120]))
        return None
