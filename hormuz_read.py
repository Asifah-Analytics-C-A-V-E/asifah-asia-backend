"""
hormuz_read.py -- Asifah Analytics -- Asia backend
v1.0.0 -- 27 December 2026.

China, Japan, Taiwan, India and Vietnam buy oil and gas that passes the Strait
of Hormuz. This file gives all of them the SAME answer to "is the strait under
pressure?", from the Iran tracker's fingerprint (hormuz_signal.py on the Middle
East backend: ship counts, or attacks reported by two outlets).

IT NEVER MOVES A LEVEL (the Dec 24 2026 rule). The note it adds to a country is
capped at NOTE_LEVEL and ranks below that country's own news.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

NOTE_LEVEL = 2          # context, so it cannot lift the regional or global reading
NOTE_PRIORITY = 6       # under the country's own signals, which start at 7


def pressure(iran_fp):
    """(is it on, the reason in plain words)."""
    fp = iran_fp if isinstance(iran_fp, dict) else {}
    hz = fp.get('hormuz') if isinstance(fp.get('hormuz'), dict) else {}
    if fp.get('iran_hormuz_pressure'):
        return True, str(hz.get('text') or '').strip()
    # The older test stays, for a fingerprint written before the shared answer existed.
    named = any(t in (fp.get('named_targets') or []) for t in ('hormuz', 'strait of hormuz', 'persian gulf'))
    strong = int(fp.get('theatre_score') or 0) >= 60 and int(fp.get('irgc_level') or 0) >= 3
    if named or strong:
        return True, "Iran's own forces are named with the strait." if named else "Iran's readings are high."
    return False, ''


def note(country_name, flag, category, amps, exposure, watch):
    """The signal a country shows when the strait is under pressure."""
    why = str(amps.get('iran_hormuz_reason') or '').strip()
    return {
        'priority': NOTE_PRIORITY, 'category': category, 'theatre': country_name.lower(), 'level': NOTE_LEVEL,
        'icon': '🛢️', 'color': '#f59e0b',
        'short_text': '%s %s: trouble at the Strait of Hormuz puts its oil imports at risk' % (flag, country_name.upper()),
        'long_text': ' '.join(x for x in ('Trouble at the Strait of Hormuz puts %s\'s oil imports at risk.' % country_name, why, exposure, 'Watch: %s.' % watch,
                                          'This is background. It does not change %s\'s level.' % country_name) if x),
        category + '_active': True,
        'convergence_states': {category: {'active': True, 'iran_score': amps.get('iran_theatre_score', 0) or 0,
                                          'iran_irgc': amps.get('iran_irgc_level', 0) or 0, 'alert_level': 'elevated'}},
    }
