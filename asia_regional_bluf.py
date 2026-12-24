"""
asia_regional_bluf.py
Asifah Analytics -- Asia Backend Module
v2.1.0 -- April 2026

Asia-Pacific Regional BLUF (Bottom Line Up Front) Engine.

Reads from China + Taiwan rhetoric tracker Redis caches and synthesizes
a single analyst-prose BLUF paragraph + structured top-line signals.

Architecture mirrors me_regional_bluf.py v2.0 (proven-working pattern).

v2.1.0 changes vs v2.0.0:
- Added compatibility shim _normalize_tracker_data() — handles both
  legacy trackers (free-form so_what) AND v2.0+ trackers self-emitting top_signals[]
- Added _synthesize_top_signals_legacy() — builds canonical signals from
  raw fields when a tracker hasn't been upgraded yet
- Output emits top_signals[] (canonical), max_level, theatre_summary,
  region: 'asia' for GPI consumption
- Top 5 signals (was 6) — matches ME pattern
- Canonical signal categories: red_line_breached, theatre_high,
  deterrence_gap, kinetic_pressure, economic_pressure, mutual_escalation,
  coalition_strong, silence_anomaly
- Forward-compatible with future stability anchors (Singapore-pattern
  influence vector) via INFLUENCE_LABELS/COLORS constants

v2.0.0 changes vs v1.x (already shipped):
- Flask import inside register function (matches ME pattern)
- Removed background refresh thread
- Cache check inside build_regional_bluf()
- Redis SET uses /set/{key} convention

Author: RCGG / Asifah Analytics
"""

import os
import json
import traceback
from datetime import datetime, timezone
import requests

# ── Shared spoke-and-wheel reader (v1.0.4, Jul 25 2026) ──────────────
try:
    from spoke_wheel_reader import build_convergence_panel as _build_wheel_panel
    _WHEEL_READER = True
except ImportError:
    _WHEEL_READER = False
    print("[Asia BLUF] spoke_wheel_reader not available -- convergence panel disabled")


# ============================================================
# CONFIG
# ============================================================
UPSTASH_REDIS_URL   = os.environ.get('UPSTASH_REDIS_URL', '')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN', '')

# Source caches (written by respective trackers)
TRACKER_KEYS = {
    'china':    'rhetoric:china:latest',
    'taiwan':   'rhetoric:taiwan:latest',
    'pakistan': 'rhetoric:pakistan:latest',
    'japan':    'rhetoric:japan:latest',
    'india':    'rhetoric:india:latest',   # Patch 12 (May 2026) — absorber-class tracker
    'vietnam':  'rhetoric:vietnam:latest', # Jun 2026 -- SCS coercion-response tracker
    'afghanistan': 'rhetoric:afghanistan:latest',  # Jul 2026 -- four-wheel contested node
    'dprk':     'rhetoric:dprk:latest',   # Jul 2026 -- leverage-integrity tracker (INVERTED read)
    'philippines': 'rhetoric:philippines:latest',  # Nov 2026 -- WPS coercion + MDT trip-wire tracker
    'south_korea': 'rhetoric:south_korea:latest',  # Dec 24 2026 -- four-way pressure + markets tracker
    'australia': 'rhetoric:australia:latest',  # Dec 24 2026 -- China, the US alliance, the Pacific islands, mines, migration
}

THEATRE_FLAGS = {
    'china':    '\U0001f1e8\U0001f1f3',  # 🇨🇳
    'taiwan':   '\U0001f1f9\U0001f1fc',  # 🇹🇼
    'pakistan': '\U0001f1f5\U0001f1f0',  # 🇵🇰
    'japan':    '\U0001f1ef\U0001f1f5',  # 🇯🇵
    'india':    '\U0001f1ee\U0001f1f3',  # 🇮🇳
    'vietnam':  '\U0001f1fb\U0001f1f3',  # VN
    'afghanistan': '\U0001f1e6\U0001f1eb',  # AF
    'dprk':     '\U0001f1f0\U0001f1f5',  # 🇰🇵
    'philippines': '\U0001f1f5\U0001f1ed',  # PH
    'south_korea': '\U0001f1f0\U0001f1f7',  # KR
    'australia': '\U0001f1e6\U0001f1fa',  # AU
}

THEATRE_DISPLAY = {
    'china':    'CHINA',
    'taiwan':   'TAIWAN',
    'pakistan': 'PAKISTAN',
    'japan':    'JAPAN',
    'india':    'INDIA',
    'vietnam':  'VIETNAM',
    'afghanistan': 'AFGHANISTAN',
    'dprk':     'NORTH KOREA',
    'philippines': 'PHILIPPINES',
    'south_korea': 'SOUTH KOREA',
    'australia': 'AUSTRALIA',
}

# v2.5 (Jun 2026): one-clause "why this theatre matters regionally" -- used as the
# plain-language So-What tail when a tracker is quiet, so every live theatre
# (China, Taiwan, Pakistan, Japan, India, Vietnam) still carries context at baseline.
THEATRE_ROLE = {
    'china':    'the primary driver of regional military and economic pressure',
    'taiwan':   'the central cross-strait flashpoint and the bellwether for US credibility in Asia',
    'pakistan': 'a western-front pressure valve that pulls Indian attention away from the China frontier',
    'japan':    'the alliance anchor whose posture signals how far US-led deterrence extends',
    'india':    'an absorber-class swing state whose alignment tilts the wider regional balance',
    'vietnam':  'a South China Sea claimant tied to the Hormuz energy-import chain, where shocks land as input-cost and sovereignty pressure',
    'afghanistan': 'a four-wheel contested node (Iran friction, Pakistan kinetic, Russia normalization, China extraction) whose instability exports terror risk, refugees, and narcotics pressure across the region',
    'dprk':     'a combatant-tier client of Russia whose leverage decays as the Ukraine war winds down -- and which escalates when sidelined, not when courted, making a quiet Pyongyang a signal rather than a reassurance',
    'philippines': 'the South China Sea claimant with a US treaty trip-wire built in, where a gray-zone incident at a shoal can become an alliance test for Washington',
    'south_korea': 'the US ally pressed from four sides at once, by Pyongyang, Washington, Beijing and its own politics, whose chipmakers and share market carry a shock in Seoul to the rest of Asia',
    'australia': 'the US ally that sells to China, competes with it for the Pacific islands, and supplies much of the iron ore, gas and lithium that Asian industry runs on'
}

# Top-N signals emitted to GPI (matches ME pattern)
TOP_SIGNALS_COUNT = 12      # v2.4.0 May 21 2026 — bumped from 5; supports per-theatre quota
MAX_PER_THEATRE   = 3       # v2.4.0 May 21 2026 — per-tracker quota during selection

# Our synthesis cache
BLUF_CACHE_KEY    = 'rhetoric:asia:regional_bluf'
BLUF_CACHE_TTL    = 14 * 3600    # 14h -- outlasts any individual tracker TTL


# ============================================================
# ESCALATION + INFLUENCE LABELS (canonical across all regional BLUFs)
# ============================================================
# ── CANONICAL LADDER (Oct 3 2026) ────────────────────────────────────
# One vocabulary across all five regional BLUFs, the GPI and every page.
# Before this, L3 was "Direct Threat" here, "Confrontation" on Africa and
# the Asia/WHA pages, and "ELEVATED" on the GPI -- same scan, three words,
# depending which element you looked at.
#
# Every rung describes what the ACTOR is doing, except L0, which honestly
# describes what WE are doing: watching, with nothing above normal.
# "Baseline" would imply we assessed it as normal; "Monitoring" says the
# scan is running and found nothing -- which on a page that sits at L0 for
# months is the difference between reading dead and reading alive.
#
# This dict is CHIP language: it labels a pill sitting next to a legend.
# For PROSE use theatre_state.py, which is axis-aware -- a magnitude-9
# earthquake is a legitimate L5, and calling it "active conflict" is not
# imprecise, it is false.
#
# Mirrored in asifah-standard-shell.js (window.AsifahLadder), which the
# pages read. If you change a word here, change it there.
ESCALATION_LABELS = {
    0: 'Monitoring',
    1: 'Rhetoric',
    2: 'Warning',
    3: 'Confrontation',
    4: 'Coercion',
    5: 'Active Conflict',
}

ESCALATION_COLORS = {
    0: '#6b7280',
    1: '#3b82f6',
    2: '#f59e0b',
    3: '#f97316',
    4: '#ef4444',
    5: '#991b1b',   # Nov 6 2026: site ladder palette (crimson; L4/L5 no longer blur)
    6: '#3b0764',   # red-line breached
}

# ── PLAIN-LANGUAGE STATE VOCABULARY (Oct 3 2026) ─────────────────────
# ESCALATION_LABELS above is CHIP language -- it labels a pill next to a
# legend. It is wrong for PROSE, where "peak escalation L4" tells a reader
# who has never seen this platform precisely nothing.
#
# theatre_state.py carries the axis-aware vocabulary (a magnitude-9
# earthquake is a legitimate L5, and calling it "active war footing" is not
# imprecise, it is false). Rule: the state phrase LEADS, the level follows
# in parentheses. Fails soft -- missing module keeps the old shape rather
# than blanking the page.
try:
    from theatre_state import state_with_level as _ts_level, named_state as _ts_named
except ImportError:
    def _ts_level(level, category=None, pressure_type=None, upper=False):
        return 'L%s' % level
    def _ts_named(name, level, category=None, pressure_type=None):
        return '%s (L%s)' % (name, level)



# v2.1: forward-compat for future Asia stability anchors (e.g. Singapore as
# diplomatic mediator pattern). Currently no Asia trackers use influence axis.
INFLUENCE_LABELS = {
    0: 'Standby',
    1: 'Engaged',
    2: 'Active',
    3: 'Mediation Engaged',
    4: 'High-Stakes Mediation',
    5: 'Crisis Mediation',
}

INFLUENCE_COLORS = {
    0: '#6b7280',
    1: '#a78bfa',
    2: '#8b5cf6',
    3: '#7c3aed',
    4: '#6d28d9',
    5: '#5b21b6',
}


# ============================================================
# REDIS HELPERS (matching ME BLUF pattern exactly)
# ============================================================
def _redis_get(key):
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return None
    try:
        resp = requests.get(
            f'{UPSTASH_REDIS_URL}/get/{key}',
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=5
        )
        result = resp.json().get('result')
        return json.loads(result) if result else None
    except Exception as e:
        print(f'[Asia BLUF] Redis GET error ({key}): {e}')
        return None


def _redis_set(key, value, ttl=BLUF_CACHE_TTL):
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return False
    try:
        payload = json.dumps(value, default=str)
        params = {'EX': ttl} if ttl else {}
        resp = requests.post(
            f'{UPSTASH_REDIS_URL}/set/{key}',
            headers={
                'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}',
                'Content-Type': 'application/json'
            },
            data=payload,
            params=params,
            timeout=5
        )
        return resp.json().get('result') == 'OK'
    except Exception as e:
        print(f'[Asia BLUF] Redis SET error ({key}): {e}')
        return False


# ============================================================
# SAFE-ACCESS HELPERS (defensive, kept from v1.1.0)
# ============================================================
def _safe_dict(val):
    """Always return a dict -- even if val is None, non-dict, or missing."""
    return val if isinstance(val, dict) else {}

def _safe_list(val):
    """Always return a list -- even if val is None, non-list, or missing."""
    return val if isinstance(val, list) else []

def _safe_int(val, default=0):
    """Always return an int -- even if val is None, str, float, or missing."""
    try:
        return int(val) if val is not None else default
    except (TypeError, ValueError):
        return default

def _safe_str(val, default=''):
    """Always return a string -- even if val is None, int, or missing."""
    return str(val) if val is not None else default


# ============================================================
# COMPATIBILITY SHIM -- v2.1
# ============================================================
# Trackers will gradually be upgraded to emit a canonical shape.
# Until then, this shim normalizes both legacy trackers (China/Taiwan emit
# so_what + red_lines at top-level) AND v2.0+ self-emitting trackers into
# the same internal representation that the BLUF engine consumes.
#
# Canonical internal shape (matches ME BLUF v2.0):
# {
#     'theatre':      str,
#     'flag':         str,
#     'levels': {
#         'threat':         0-5,
#         'influence':      0-5 or None,
#         'green':          0-5 or None,
#         'dominant_axis':  'threat'|'influence'|'green',
#         'dominant_level': 0-5,
#     },
#     'score':        0-100,
#     'so_what':      {...},
#     'red_lines':    {...},
#     'top_signals':  [...],   # NEW v2.0+ -- pre-prioritized
#     'scanned_at':   str,
#     'raw':          <untouched original>,  # for legacy access
# }
# ============================================================

def _normalize_tracker_data(theatre, raw_data):
    """
    Convert raw tracker cache into canonical shape regardless of version.
    """
    if not raw_data:
        return None

    flag = THEATRE_FLAGS.get(theatre, '')
    so_what    = _safe_dict(raw_data.get('so_what'))
    red_lines  = _safe_list(raw_data.get('red_lines'))

    # ---- THREAT LEVEL extraction (China + Taiwan use 'overall_level') ----
    threat = _safe_int(raw_data.get('overall_level'))
    if not threat:
        # Fallbacks for any other Asia tracker (Pakistan + future use 'theatre_level' — ME canonical)
        threat = _safe_int(raw_data.get('theatre_level',
                          raw_data.get('theatre_escalation_level',
                          raw_data.get('threat_level', 0))))

    # ---- SCORE extraction ----
    score = _safe_int(raw_data.get('theatre_score',
                     raw_data.get('rhetoric_score',
                     raw_data.get('overall_score', 0))))

    # ---- INFLUENCE LEVEL (Asia trackers don't currently use this; future-ready) ----
    influence = raw_data.get('influence_level')

    # ---- DOMINANT AXIS ----
    threat_int    = int(threat or 0)
    influence_int = int(influence or 0)
    dominant_level = max(threat_int, influence_int)
    dominant_axis  = 'influence' if influence_int > threat_int else 'threat'

    # ---- TOP SIGNALS (v2.0+ if self-emitted; else synthesize from raw) ----
    if 'top_signals' in raw_data and isinstance(raw_data['top_signals'], list):
        top_signals = list(raw_data['top_signals'])
    else:
        top_signals = _synthesize_top_signals_legacy(
            theatre, raw_data, threat_int, score, so_what, red_lines
        )

    # ALWAYS augment with BLUF-level diplomatic signals (v3.2.0 — mirrors ME pattern).
    # Forward-compatible: today's Asia trackers (China/Taiwan) don't emit diplomatic_track
    # data, so this is a no-op now. When future trackers (Korea peace talks, ASEAN
    # mediation, etc.) emit diplomatic_track in their interpretation block, signals
    # automatically surface to GPI's diplomatic axis with zero additional code.
    diplomatic_sigs = _extract_diplomatic_signals(theatre, raw_data, threat_int)
    existing_categories = {s.get('category') for s in top_signals}
    for ds in diplomatic_sigs:
        if ds.get('category') not in existing_categories:
            top_signals.append(ds)

    return {
        'theatre':      theatre,
        'flag':         flag,
        'levels': {
            'threat':         threat_int,
            'influence':      influence_int if influence is not None else None,
            'green':          None,
            'dominant_axis':  dominant_axis,
            'dominant_level': dominant_level,
        },
        'score':        score,
        'so_what':      so_what,
        'red_lines':    red_lines,
        'top_signals':  top_signals,
        'scanned_at':   _safe_str(raw_data.get('scanned_at') or raw_data.get('timestamp') or raw_data.get('updated_at', '')),
        'raw':          raw_data,
    }


def _extract_diplomatic_signals(theatre, raw_data, threat_int):
    """
    BLUF-level diplomatic signal extractor (v3.2.0 — mirrors ME pattern).

    Reads diplomatic_track + green_lines from a tracker's interpretation block.
    Forward-compatible no-op when trackers don't emit diplomatic data.

    Returns list of signal dicts (possibly empty).
    """
    flag    = THEATRE_FLAGS.get(theatre, '')
    display = THEATRE_DISPLAY.get(theatre, theatre.upper())
    interp  = (raw_data.get('interpretation') or {}) if isinstance(raw_data.get('interpretation'), dict) else {}
    signals = []

    # Green lines / diplomatic de-escalation (UNGATED + dual-schema).
    green_lines = interp.get('green_lines') if interp else None
    if green_lines and isinstance(green_lines, dict):
        if 'count' in green_lines:
            gl_count = green_lines.get('count', 0)
        else:
            gl_count = green_lines.get('active_count', 0) + green_lines.get('signaled_count', 0)
        if gl_count >= 1:
            gl_priority = 6 + min(threat_int, 4)
            signals.append({
                'priority':       gl_priority,
                'category':       'green_line_active',
                'theatre':        theatre,
                'level':          min(threat_int, 4),
                'icon':           '✅',
                'color':          '#10b981',
                'pressure_type':  'diplomatic',
                'short_text':     f'{flag} {display}: De-escalation signals ({gl_count})',
                'long_text':      f'{flag} {display}: {gl_count} green-line de-escalation '
                                  f'trigger{"s" if gl_count != 1 else ""} active.',
            })

    # Diplomatic track — mediation, talks, peace overtures.
    diplomatic_track = interp.get('diplomatic_track') if interp else None
    if diplomatic_track and isinstance(diplomatic_track, dict):
        active_count   = diplomatic_track.get('active_count', 0)
        signaled_count = diplomatic_track.get('signaled_count', 0)
        scenario       = diplomatic_track.get('scenario', '')
        score          = diplomatic_track.get('score', 0)
        if active_count + signaled_count > 0:
            dt_priority = 7 + min(threat_int, 4)
            short_status = 'ACTIVE' if active_count > 0 else 'SIGNALED'
            signals.append({
                'priority':       dt_priority,
                'category':       'diplomatic_track_active',
                'theatre':        theatre,
                'level':          min(threat_int, 4),
                'icon':           '🕊️',
                'color':          '#0ea5e9',
                'pressure_type':  'diplomatic',
                'short_text':     f'{flag} {display}: Diplomatic track {short_status} ({scenario[:40]})',
                'long_text':      f'{flag} {display} diplomatic track: {active_count} active + '
                                  f'{signaled_count} signaled off-ramp triggers. '
                                  f'Scenario: {scenario}.',
                'diplomatic_active_count':   active_count,
                'diplomatic_signaled_count': signaled_count,
                'diplomatic_score':          score,
                'diplomatic_scenario':       scenario,
            })

    return signals


def _synthesize_top_signals_legacy(theatre, raw_data, threat_int, score, so_what, red_lines):
    """
    For Asia trackers (China, Taiwan) that haven't been upgraded to v2.0+
    self-emit pattern. Synthesize top_signals[] from raw fields.
    Returns list of canonical signal dicts.
    """
    flag    = THEATRE_FLAGS.get(theatre, '')
    display = THEATRE_DISPLAY.get(theatre, theatre.upper())
    signals = []

    # ---- 1. RED LINES BREACHED ----
    for rl in red_lines:
        rl = _safe_dict(rl)
        status = _safe_str(rl.get('status'))
        label  = _safe_str(rl.get('label'))
        is_positive = _safe_str(rl.get('color')) == '#22c55e'
        if status == 'BREACHED':
            if is_positive:
                # Taiwan deterrence-positive red line
                signals.append({
                    'priority':   9,
                    'category':   'green_line_active',
                    'theatre':    theatre,
                    'level':      threat_int,
                    'icon':       '🟢',
                    'color':      '#22c55e',
                    'short_text': f'{flag} {display}: DETERRENCE-POSITIVE — {label[:50]}',
                    'long_text':  f'{flag} {display}: Positive red line breached — {label}.',
                })
            else:
                signals.append({
                    'priority':   12,
                    'category':   'red_line_breached',
                    'theatre':    theatre,
                    'level':      threat_int,
                    'icon':       rl.get('icon', '🔴'),
                    'color':      '#dc2626',
                    'short_text': f'{flag} {display}: BREACH — {label[:55]}',
                    'long_text':  f'{flag} {display} red line breached at L{threat_int}: {label}.',
                })
        elif status == 'APPROACHING':
            signals.append({
                'priority':   8,
                'category':   'red_line_approaching',
                'theatre':    theatre,
                'level':      threat_int,
                'icon':       '🟠',
                'color':      '#f97316',
                'short_text': f'{flag} {display}: Approaching — {label[:50]}',
                'long_text':  f'{flag} {display} approaching red line: {label}.',
            })

    # ---- 2. THEATRE HIGH (overall L4+) ----
    # L5 GATE (v3.3.0 — May 21 2026): Per platform L5 Reservation Contract,
    # L5 "Active Conflict" requires an explicit kinetic/humanitarian/economic/
    # diplomatic trigger. If tracker emits l5_gate dict, we honor its decision.
    # If tracker doesn't emit l5_gate (legacy trackers), we trust their level
    # as-is until they're upgraded per the weekend audit.
    # LABEL PRESERVATION: prefer tracker's own theatre_label + signal_text_short
    # if emitted. Falls back to ESCALATION_LABELS dict for legacy trackers.
    effective_level = threat_int
    l5_gate = raw_data.get('l5_gate')
    if threat_int >= 5 and isinstance(l5_gate, dict):
        # If tracker emits l5_gate, cap at L4 unless at least one axis gate is True
        if not any(l5_gate.get(axis) for axis in ('kinetic', 'humanitarian', 'economic', 'diplomatic')):
            effective_level = 4
            print(f"[Asia BLUF] L5 gate enforced: {theatre} capped at L4 "
                  f"(no l5_gate axes fired; tracker score {score})")

    if effective_level >= 4:
        # Prefer tracker's own label; fall back to canonical dict
        tracker_label = raw_data.get('theatre_label') or ESCALATION_LABELS.get(effective_level, '')
        signals.append({
            'priority':   9 + effective_level,
            'category':   'theatre_high',
            'theatre':    theatre,
            'level':      effective_level,
            'icon':       '🔴',
            'color':      ESCALATION_COLORS.get(effective_level, '#6b7280'),
            'short_text': raw_data.get('signal_text_short') or
                          f'{flag} {display} L{effective_level} — {tracker_label}',
            'long_text':  raw_data.get('signal_text_long') or
                          f'{flag} {display} at {_ts_level(effective_level)} -- {tracker_label}',
        })

    # ---- 3. CHINA-SPECIFIC: kinetic + economic vectors ----
    if theatre == 'china':
        kinetic = _safe_int(so_what.get('kinetic_pressure'))
        econ    = _safe_int(so_what.get('economic_pressure'))
        domestic_fracture = _safe_int(so_what.get('domestic_fracture'))
        coalition_pushback = _safe_int(so_what.get('coalition_pushback'))

        if kinetic >= 3:
            pla_lvl = _safe_int(raw_data.get('pla_level'))
            signals.append({
                'priority':   8 + kinetic,
                'category':   'kinetic_pressure',
                'theatre':    'china',
                'level':      kinetic,
                'icon':       '⚔️',
                'color':      '#ef4444',
                'short_text': f'{flag} CHINA: Kinetic vector L{kinetic} (PLA L{pla_lvl})',
                'long_text':  f'CHINA kinetic pressure at {_ts_level(kinetic)} — PLA operational level {_ts_level(pla_lvl)}; cross-strait coercion active.',
            })
        if econ >= 3:
            signals.append({
                'priority':   7 + econ,
                'category':   'economic_pressure',
                'theatre':    'china',
                'level':      econ,
                'icon':       '💰',
                'color':      '#f97316',
                'short_text': f'{flag} CHINA: Economic coercion L{econ}',
                'long_text':  f'CHINA economic coercion at {_ts_level(econ, pressure_type="economic")} — trade/investment pressure tools active.',
            })
        if domestic_fracture >= 3:
            signals.append({
                'priority':   6 + domestic_fracture,
                'category':   'domestic_fracture',
                'theatre':    'china',
                'level':      domestic_fracture,
                'icon':       '🏚️',
                'color':      '#a855f7',
                'short_text': f'{flag} CHINA: Domestic fracture L{domestic_fracture}',
                'long_text':  f'CHINA domestic fracture indicators at {_ts_level(domestic_fracture)} — internal stress accelerates external posturing risk.',
            })
        if coalition_pushback >= 3:
            signals.append({
                'priority':   5 + coalition_pushback,
                'category':   'coalition_pushback',
                'theatre':    'china',
                'level':      coalition_pushback,
                'icon':       '🛡️',
                'color':      '#10b981',
                'short_text': f'{flag} CHINA: Coalition pushback L{coalition_pushback}',
                'long_text':  f'CHINA-facing coalition activity at {_ts_level(coalition_pushback, pressure_type="diplomatic")} — US/Japan/Australia coordinated signaling detected.',
            })

    # ---- 4. TAIWAN-SPECIFIC: deterrence gap + coalition strength ----
    if theatre == 'taiwan':
        gap            = _safe_int(so_what.get('deterrence_gap'))
        deterrence_str = _safe_int(so_what.get('deterrence_strength'))
        inbound        = _safe_int(so_what.get('inbound_pressure'))
        domestic_resv  = _safe_int(so_what.get('domestic_resolve'))
        us_lvl         = _safe_int(raw_data.get('us_level'))
        def_lvl        = _safe_int(raw_data.get('defense_level'))

        if gap >= 3:
            signals.append({
                'priority':   11,
                'category':   'deterrence_gap',
                'theatre':    'taiwan',
                'level':      gap,
                'icon':       '⚠️',
                'color':      '#dc2626',
                'short_text': f'{flag} TAIWAN: Deterrence gap L{gap}',
                'long_text':  f'TAIWAN deterrence gap L{gap} — inbound pressure at {_ts_level(inbound)} exceeds coalition response at {_ts_level(deterrence_str)}. Coercion-into-weakness pattern.',
            })
        elif gap >= 2:
            signals.append({
                'priority':   7,
                'category':   'deterrence_gap',
                'theatre':    'taiwan',
                'level':      gap,
                'icon':       '📉',
                'color':      '#f59e0b',
                'short_text': f'{flag} TAIWAN: Deterrence gap L{gap}',
                'long_text':  f'TAIWAN deterrence gap L{gap} — coalition signaling lagging inbound pressure; reinforcement window open.',
            })

        if us_lvl >= 3 and def_lvl >= 3 and gap < 2:
            signals.append({
                'priority':   6,
                'category':   'coalition_strong',
                'theatre':    'taiwan',
                'level':      max(us_lvl, def_lvl),
                'icon':       '🤝',
                'color':      '#10b981',
                'short_text': f'{flag} TAIWAN: Coalition strong (US L{us_lvl}, ROC L{def_lvl})',
                'long_text':  f'TAIWAN coalition posture strong — US partnership L{us_lvl}, ROC defense L{def_lvl}; deterrence coordinated.',
            })

        if domestic_resv >= 4:
            signals.append({
                'priority':   6,
                'category':   'domestic_resolve',
                'theatre':    'taiwan',
                'level':      domestic_resv,
                'icon':       '🏛️',
                'color':      '#0ea5e9',
                'short_text': f'{flag} TAIWAN: Domestic resolve L{domestic_resv}',
                'long_text':  f'TAIWAN domestic resolve L{domestic_resv} — Lai presidential signaling and asymmetric resilience aligned.',
            })

    # ---- 5. DPRK-SPECIFIC: leverage (inverted) + nuclear tripwire + expeditionary ----
    # The DPRK instrument is INVERTED: a low leverage_integrity is the DANGEROUS
    # reading, because Pyongyang escalates when it is negotiated around, not when
    # it is courted. A generic score read would call this "high pressure" and stop;
    # these vectors surface WHY -- the leverage-decay logic, the discrete Black
    # Swan (a seventh test), and the expeditionary transfer convergence.
    if theatre == 'dprk':
        lev = _safe_dict(raw_data.get('leverage_integrity'))
        lev_state = _safe_str(lev.get('state'))
        lev_score = _safe_int(lev.get('integrity'))

        if lev_state in ('decaying', 'collapsed'):
            signals.append({
                'priority':   11,
                'category':   'leverage_decay',
                'theatre':    'dprk',
                'level':      4 if lev_state == 'decaying' else 5,
                'icon':       '🎰',
                'color':      '#ef4444' if lev_state == 'decaying' else '#dc2626',
                'short_text': f'{flag} DPRK: Leverage {lev_state.upper()}',
                'long_text':  (f'DPRK leverage {lev_state} — the relevance-'
                               f'signal band. Pyongyang historically escalates FOR ATTENTION '
                               f'when its war-rent is switched off, not when it is courted. '
                               f'Read a provocation here as a bid for relevance, not advantage.'),
            })

        trip = _safe_str(_safe_dict(raw_data.get('nuclear_tripwire')).get('state'))
        if trip in ('APPROACHING', 'BREACHED'):
            signals.append({
                'priority':   13 if trip == 'BREACHED' else 10,
                'category':   'nuclear_tripwire',
                'theatre':    'dprk',
                'level':      5 if trip == 'BREACHED' else 4,
                'icon':       '☢️',
                'color':      '#dc2626' if trip == 'BREACHED' else '#ef4444',
                'short_text': f'{flag} DPRK: Nuclear test tripwire {trip}',
                'long_text':  (f'DPRK nuclear-test tripwire {trip} — the discrete Black Swan. '
                               f'A seventh test resets the baseline for every downstream read.'),
            })

        prov_class = _safe_str(raw_data.get('provocation_class'))
        if raw_data.get('provocation_active') and prov_class:
            signals.append({
                'priority':   9,
                'category':   'nuclear_signaling',
                'theatre':    'dprk',
                'level':      3,
                'icon':       '🚀',
                'color':      '#f59e0b',
                'short_text': f'{flag} DPRK: {prov_class.replace("_", " ").title()} signaling',
                'long_text':  (f'DPRK provocation active — class {prov_class.replace("_", " ")}. '
                               f'Location is the audience: type and site carry the message.'),
            })

        exped = _safe_dict(raw_data.get('expeditionary_footprint'))
        if exped.get('tunnel_convergence'):
            hosts = ', '.join(_safe_list(exped.get('hosts'))[:3])
            signals.append({
                'priority':   10,
                'category':   'expeditionary_footprint',
                'theatre':    'dprk',
                'level':      4,
                'icon':       '🔨',
                'color':      '#a855f7',
                'short_text': f'{flag} DPRK: Expeditionary convergence ({hosts})',
                'long_text':  (f'DPRK labor + tunnel-construction + malign-actor co-location '
                               f'({hosts}) converging — the compound pattern that has preceded '
                               f'documented transfers of DPRK tunnelling expertise.'),
            })

    # Sort descending; BLUF will dedupe + globally rank with other regions
    signals.sort(key=lambda s: s['priority'], reverse=True)
    return signals


# ============================================================
# TRACKER READERS
# ============================================================
def _no_reading(raw):
    """True when a country has had no healthy scan for 48 hours (scan_health.py,
    Dec 24 2026). It has no reading then. It is not calm, and it is not L0."""
    try:
        import scan_health
        return scan_health.no_reading(raw)
    except Exception:
        return False


def _read_all_trackers():
    """
    Read all Asia tracker caches and normalize via shim.
    Returns dict of tracker_name -> NORMALIZED data.
    Missing caches are simply omitted (graceful degradation).
    """
    trackers = {}
    for theatre, redis_key in TRACKER_KEYS.items():
        raw = _redis_get(redis_key)
        if _no_reading(raw):
            print('[Asia BLUF] %s: no healthy scan for 48 hours, so no reading' % theatre)
            continue
        if raw:
            normalized = _normalize_tracker_data(theatre, raw)
            if normalized:
                trackers[theatre] = normalized
                lvls = normalized['levels']
                axis_str = (f"T{lvls['threat']}" +
                            (f"/I{lvls['influence']}" if lvls['influence'] is not None else ''))
                print(f'[Asia BLUF] {theatre}: loaded ({axis_str}, score={normalized["score"]})')
        else:
            print(f'[Asia BLUF] {theatre}: no cache available')
    return trackers


# ============================================================
# POSTURE DETERMINATION
# ============================================================
def _determine_regional_posture(trackers):
    """
    Roll up posture across ALL live Asia trackers (v2.5, Jun 2026).
    Previously China + Taiwan only -- which meant a Pakistan/Japan/India spike
    could never lift max_level (the value GPI reads at altitude 3). Now max_level
    and breached_count span every live tracker, and the peak theatre is named.
    China/Taiwan extras (deterrence_gap, kinetic_pressure) are preserved as
    additional ladder triggers and for the cross-strait synthesis.
    """
    trackers = _safe_dict(trackers)

    levels      = {}
    breached_by = {}
    for theatre, data in trackers.items():
        data = _safe_dict(data)
        levels[theatre]      = _safe_int(_safe_dict(data.get('levels')).get('threat'))
        breached_by[theatre] = sum(
            1 for r in _safe_list(data.get('red_lines'))
            if _safe_dict(r).get('status') == 'BREACHED'
        )

    max_level      = max(levels.values()) if levels else 0
    total_breached = sum(breached_by.values())
    # Peak theatre = highest level (canonical-order tie-break via dict order)
    peak_theatre   = max(levels, key=lambda t: levels[t]) if levels else None

    # China/Taiwan extras (preserved for backward compat + cross-strait synthesis)
    cn_so_what       = _safe_dict(_safe_dict(trackers.get('china')).get('so_what'))
    tw_so_what       = _safe_dict(_safe_dict(trackers.get('taiwan')).get('so_what'))
    deterrence_gap   = _safe_int(tw_so_what.get('deterrence_gap'))
    kinetic_pressure = _safe_int(cn_so_what.get('kinetic_pressure'))
    inbound_pressure = _safe_int(tw_so_what.get('inbound_pressure'))
    cn_level         = _safe_int(levels.get('china'))
    tw_level         = _safe_int(levels.get('taiwan'))

    # ── Scenario ladder (max_level now spans ALL trackers) ──
    if total_breached >= 2 or max_level >= 5:
        label, color = 'CRITICAL -- MULTI-BREACH OR ACTIVE CONFLICT', '#dc2626'
    elif total_breached >= 1 or max_level >= 4 or deterrence_gap >= 3:
        label, color = 'ELEVATED -- RED LINE OR DETERRENCE GAP', '#ef4444'
    elif max_level >= 3 or kinetic_pressure >= 3:
        label, color = 'ELEVATED -- CONFRONTATION', '#f97316'
    elif max_level >= 2 or deterrence_gap >= 2:
        label, color = 'WARNING', '#f59e0b'
    elif max_level >= 1:
        label, color = 'MONITORING -- RHETORIC', '#3b82f6'
    else:
        label, color = 'BASELINE', '#6b7280'

    return {
        'label':             label,
        'color':             color,
        'peak_level':        max_level,
        'peak_theatre':      peak_theatre,
        'levels_by_theatre': levels,
        'cn_level':          cn_level,
        'tw_level':          tw_level,
        'breached_count':    total_breached,
        'deterrence_gap':    deterrence_gap,
        'kinetic_pressure':  kinetic_pressure,
        'inbound_pressure':  inbound_pressure,
    }


# ============================================================
# BLUF PROSE SYNTHESIS
# ============================================================
def _country_line(theatre, data):
    """One plain-language sentence for a single tracker (v2.5, Jun 2026).
    Active theatres (level >= 2 or a breached red line) speak in their own voice
    -- the tracker's own bluf or top-signal long_text. Quiet theatres fall back to
    a static regional-role clause, so every live theatre still carries a 'why it
    matters' tail (this is what guarantees India / Japan are never silent)."""
    data = _safe_dict(data)
    name = THEATRE_DISPLAY.get(theatre, theatre.upper())
    flag = THEATRE_FLAGS.get(theatre, '')
    lvl  = _safe_int(_safe_dict(data.get('levels')).get('threat'))
    lvl_label = ESCALATION_LABELS.get(lvl, 'Monitoring').lower()
    raw  = _safe_dict(data.get('raw'))
    sigs = _safe_list(data.get('top_signals'))
    breached = sum(
        1 for r in _safe_list(data.get('red_lines'))
        if _safe_dict(r).get('status') == 'BREACHED'
    )
    # The theatre's own plain-language line, if it publishes one. v2.6 (Nov
    # 2026): a tracker's plain-language top_indicator outranks its bluf (the
    # bluf is a level readout; the top indicator is the sentence a reader needs).
    own = _safe_str(raw.get('top_indicator')).strip() or _safe_str(raw.get('bluf')).strip()
    # Dec 24 2026: the headline behind the level says more to a reader than the
    # tracker's stock sentence ("composite coercion posture").
    ex = _safe_dict(raw.get('level_explainer'))
    if lvl >= 2 and not _safe_str(raw.get('top_indicator')).strip():
        outlet = _safe_str(ex.get('outlet')).strip()
        if outlet.lower().startswith(('googlenews', 'gnews', 'gdelt', 'rss')):
            outlet = ''
        if ex.get('headline'):
            own = '"%s"%s' % (_safe_str(ex['headline']).strip(), ' (%s)' % outlet if outlet else '')
        elif " because " in _safe_str(ex.get('sentence')) and 'of the reporting' not in ex['sentence']:
            own = ex['sentence'].split(' because ', 1)[1].strip()
            own = own[3:] if own.startswith('of ') else own
    if not own and sigs:
        own = _safe_str(_safe_dict(sigs[0]).get('long_text')).strip()
    role = THEATRE_ROLE.get(theatre, '')
    top_sig_lvl = _safe_int(_safe_dict(sigs[0]).get('level')) if sigs else 0
    # Active (own voice) if escalated, breached, OR carrying a high-level signal
    # (e.g. a cross-theater convergence) even while the headline level is low.
    active = (lvl >= 2 or breached or top_sig_lvl >= 3)
    tail = own if (active and own) else (role or own)
    lead = f"{flag} {name}: {lvl_label}"
    line = f"{lead} -- {tail}" if tail else f"{lead}."
    if line[-1] not in '.!?':
        line += '.'
    return line


def _build_bluf_prose(posture, trackers):
    """Generate the regional prose paragraph in plain language (v2.5, Jun 2026).
    Multi-country: every live tracker contributes a sentence (was China + Taiwan
    only). The So-What pops because each theatre speaks in its own voice when
    active and carries a regional-role clause when quiet. Ordered most-active first.
    """
    trackers = _safe_dict(trackers)
    date_str = datetime.now(timezone.utc).strftime('%b %d, %Y')
    parts = [f"Asia-Pacific Rhetoric Monitor ({date_str}):"]

    # Plain posture line, naming the peak theatre
    plain_posture = posture['label'].split('--')[0].strip().title() or 'Baseline'
    peak      = posture.get('peak_theatre')
    peak_name = THEATRE_DISPLAY.get(peak, '')
    peak_flag = THEATRE_FLAGS.get(peak, '')
    peak_lvl  = _safe_int(posture.get('peak_level'))
    if peak_lvl >= 1 and peak_name:
        parts.append(
            f"Regional posture {plain_posture} -- the sharpest signal is "
            f"{peak_flag} {peak_name} at {ESCALATION_LABELS.get(peak_lvl, '').lower()} (L{peak_lvl})."
        )
    else:
        parts.append(f"Regional posture {plain_posture} -- all Asia-Pacific trackers at or near baseline.")

    # One sentence per live tracker, most active first
    levels = _safe_dict(posture.get('levels_by_theatre'))
    order  = sorted(trackers.keys(), key=lambda t: -_safe_int(levels.get(t)))
    for theatre in order:
        parts.append(_country_line(theatre, trackers[theatre]))

    # Cross-country convergence -- most specific first
    cn_l   = _safe_int(levels.get('china'))
    tw_l   = _safe_int(levels.get('taiwan'))
    l3plus = [THEATRE_DISPLAY.get(t, t.upper()) for t in trackers
              if _safe_int(levels.get(t)) >= 3]
    if cn_l >= 3 and tw_l >= 3:
        parts.append(
            "China and Taiwan are both at L%d or higher at once. What to watch next is how closely "
            "the US, Taiwan and Japan act together." % min(cn_l, tw_l)
        )
    elif len(l3plus) >= 2:
        parts.append(
            f"Multiple theaters elevated at once ({', '.join(l3plus)}) -- the combination compounds "
            f"risk beyond any single front; watch for cross-theater coordination."
        )
    elif _safe_int(posture.get('breached_count')) >= 1:
        parts.append(
            f"{posture['breached_count']} red line(s) breached across Asia-Pacific -- "
            f"adjacent categories warrant elevated monitoring for cascade."
        )

    return ' '.join(parts)


# ============================================================
# TOP SIGNALS COLLECTOR (v2.1)
# ============================================================
def _build_signals(posture, trackers):
    """
    v2.1 NEW PIPELINE.
    Each tracker — whether v2.0+ self-emitting or legacy shimmed —
    arrives normalized with a 'top_signals' array attached. This function:
      1. Collects all top_signals[] from all trackers
      2. Adds an Asia-specific cross-tracker MUTUAL ESCALATION signal if applicable
      3. Globally sorts by priority (descending)
      4. Dedupes by (theatre, category) key
      5. Returns top TOP_SIGNALS_COUNT (5)
    """
    all_signals = []
    for theatre, data in trackers.items():
        for sig in data.get('top_signals', []):
            sig.setdefault('priority', 5)
            sig.setdefault('category', 'unknown')
            sig.setdefault('theatre', theatre)
            sig.setdefault('icon', '•')
            sig.setdefault('color', '#6b7280')
            sig.setdefault('short_text', '')
            sig.setdefault('long_text', sig.get('short_text', ''))
            all_signals.append(sig)

    # Cross-tracker: Mutual cross-strait escalation
    cn_level = posture.get('cn_level', 0)
    tw_level = posture.get('tw_level', 0)
    if cn_level >= 3 and tw_level >= 3:
        all_signals.append({
            'priority':   13,
            'category':   'mutual_escalation',
            'theatre':    'regional',
            'level':      max(cn_level, tw_level),
            'icon':       '🌀',
            'color':      '#dc2626',
            'short_text': 'CROSS-STRAIT: Mutual escalation L3+',
            'long_text':  'CROSS-STRAIT MUTUAL ESCALATION: Both sides simultaneously at L3+ — coordination window compressed; US/Taiwan/Japan tempo decisive.',
        })

    # Global sort
    all_signals.sort(key=lambda x: x.get('priority', 0), reverse=True)
    # Dedupe by (theatre, category) AND enforce per-theatre quota (v2.4.0 May 21 2026)
    # Per-tracker quota: max MAX_PER_THEATRE signals per country tracker.
    # Cross-tracker signals (theatre='regional') bypass the quota — they're
    # platform-level convergence signals, not per-country emissions.
    seen           = set()
    theatre_counts = {}
    deduped        = []
    for s in all_signals:
        theatre = s.get('theatre', '')
        key     = f'{theatre}:{s.get("category", "")}'
        if key in seen:
            continue
        if theatre != 'regional' and theatre_counts.get(theatre, 0) >= MAX_PER_THEATRE:
            continue
        seen.add(key)
        theatre_counts[theatre] = theatre_counts.get(theatre, 0) + 1
        deduped.append(s)
    # Baseline fallback if absolutely nothing
    if not deduped:
        deduped.append({
            'priority':   1,
            'category':   'baseline',
            'theatre':    'regional',
            'level':      0,
            'icon':       '🌏',
            'color':      '#6b7280',
            'short_text': 'Asia-Pacific at baseline',
            'long_text':  'All Asia-Pacific theaters at baseline — monitoring for coercion escalation.',
        })

    return deduped     # v2.3.0: full deduped pool (caller caps for display)


# ============================================================
# MAIN BUILD FUNCTION (matches ME pattern -- cache check inside)
# ============================================================
# ── Multi-axis tagging + structured BLUF blocks (Jun 13 2026, approach B) ──
# Mirrors the GPI's NARRATIVE_AXIS_SETS so regional signals declare their axis
# set; the front-end renders one pill per axis. Primary axis first.
_REGIONAL_AXIS_SETS = {
    'kinetic_pressure': ['kinetic'], 'red_line_breached': ['kinetic'],
    'theatre_high': ['kinetic'], 'theatre_active': ['kinetic'],
    'mutual_escalation': ['kinetic'], 'deterrence_gap': ['kinetic'],
    'china_two_front_convergence': ['kinetic', 'diplomatic'],
    'scs_red_line': ['kinetic'], 'kinetic_threshold': ['kinetic'],
    'sovereignty_erosion': ['kinetic', 'diplomatic'],
    'economic_stress': ['economic'], 'sovereign_default': ['economic'],
    'commodity': ['economic'], 'commodity_coupling': ['economic'],
    'hormuz_japan_oil_dependency': ['economic'],
    'green_line_active': ['diplomatic'], 'diplomatic_track_active': ['diplomatic'],
    'diplomatic_active': ['diplomatic'], 'coalition_positive': ['diplomatic'],
    # Nov 6 2026: alignment drift is a diplomatic read; it was defaulting to KINETIC
    # and Afghanistan's "Drifting" put an L4 on the Asia kinetic axis.
    'alignment_drift': ['diplomatic'],
    'humanitarian': ['humanitarian'], 'displacement': ['humanitarian'],
    'health_emergency': ['humanitarian'], 'food_price_crisis': ['humanitarian'],
}
_AXIS_KEYWORD_HINTS = [
    ('economic', ['economic', 'default', 'reserves', 'oil', 'commodity', 'trade', 'currency', 'sanction']),
    ('humanitarian', ['humanitarian', 'displace', 'refugee', 'famine', 'health', 'outbreak']),
    ('diplomatic', ['diplomatic', 'coalition', 'partnership', 'deterrence-positive', 'mediation', 'negotiat']),
]

def _axes_for_signal(sig):
    """Ordered axis list for a regional signal. category map > keyword hint >
    kinetic default."""
    cat = _safe_str(_safe_dict(sig).get('category')).lower()
    if cat in _REGIONAL_AXIS_SETS:
        return list(_REGIONAL_AXIS_SETS[cat])
    blob = (cat + ' ' + _safe_str(sig.get('short_text')) + ' ' +
            _safe_str(sig.get('long_text'))).lower()
    for axis, kws in _AXIS_KEYWORD_HINTS:
        if any(k in blob for k in kws):
            return [axis]
    return ['kinetic']

def _tag_signal_axes(signals):
    """Attach 'axes' (and align primary 'pressure_type') to each signal."""
    out = []
    for s in _safe_list(signals):
        s2 = dict(s)
        axes = _axes_for_signal(s2)
        s2['axes'] = axes
        s2.setdefault('pressure_type', axes[0])
        out.append(s2)
    return out

def _build_bluf_blocks(posture, trackers):
    """Structured paragraph blocks for the front-end (approach B).
    Returns a list of {label, text} dicts. label='' renders as a plain
    paragraph; a non-empty label renders bold/highlighted (e.g. the header).
    Built from the same parts as _build_bluf_prose so the two stay in sync."""
    trackers = _safe_dict(trackers)
    date_str = datetime.now(timezone.utc).strftime('%b %d, %Y')
    plain_posture = posture['label'].split('--')[0].strip().title() or 'Baseline'
    peak      = posture.get('peak_theatre')
    peak_name = THEATRE_DISPLAY.get(peak, '')
    peak_flag = THEATRE_FLAGS.get(peak, '')
    peak_lvl  = _safe_int(posture.get('peak_level'))

    blocks = []
    # Block 1: header (highlighted label, no body)
    blocks.append({'label': f'Asia-Pacific Rhetoric Monitor ({date_str})', 'text': ''})

    # Block 2: Regional posture (highlighted)
    if peak_lvl >= 1 and peak_name:
        posture_txt = (f"{plain_posture} -- the sharpest signal is {peak_flag} "
                       f"{peak_name} at {ESCALATION_LABELS.get(peak_lvl, '').lower()} (L{peak_lvl}).")
    else:
        posture_txt = f"{plain_posture} -- all Asia-Pacific trackers at or near baseline."
    blocks.append({'label': 'Regional Posture', 'text': posture_txt})

    # Block 3: Theatre Reads -- one sentence per live tracker, most active first
    levels = _safe_dict(posture.get('levels_by_theatre'))
    order  = sorted(trackers.keys(), key=lambda t: -_safe_int(levels.get(t)))
    country_lines = [_country_line(theatre, trackers[theatre]) for theatre in order]
    if country_lines:
        blocks.append({'label': 'Theatre Reads', 'text': ' '.join(country_lines)})

    # Block 4: Convergence closer (highlighted) -- same logic as prose builder
    cn_l   = _safe_int(levels.get('china'))
    tw_l   = _safe_int(levels.get('taiwan'))
    l3plus = [THEATRE_DISPLAY.get(t, t.upper()) for t in trackers
              if _safe_int(levels.get(t)) >= 3]
    closer = None
    if cn_l >= 3 and tw_l >= 3:
        closer = ("Mutual cross-strait escalation -- China and Taiwan are both at Direct-Threat "
                  "level or higher at the same time; the US / Taiwan / Japan coordination tempo "
                  "becomes the decisive variable.")
    elif len(l3plus) >= 2:
        closer = (f"Multiple theaters elevated at once ({', '.join(l3plus)}) -- the combination "
                  f"compounds risk beyond any single front; watch for cross-theater coordination.")
    elif _safe_int(posture.get('breached_count')) >= 1:
        closer = (f"{posture['breached_count']} red line(s) breached across Asia-Pacific -- "
                  f"adjacent categories warrant elevated monitoring for cascade.")
    if closer:
        blocks.append({'label': 'Convergence Watch', 'text': closer})

    return blocks


# ══════════════════════════════════════════════════════════════════════
# SHAPE-DERIVED FIELD READERS  (ported from europe_regional_bluf v3.5.x)
# ══════════════════════════════════════════════════════════════════════
# Trackers disagree on field names for the same concepts. Reading one name
# renders a blank banner for every tracker that chose differently -- which
# looks like a Redis failure and is really a vocabulary mismatch. Oman is the
# ME case: a dual-axis stability anchor with NO theatre_score, NO alert_level,
# NO theatre_label, and articles under `articles_scanned`.
def _extract_article_count(raw):
    """Article count across every field name in the wild."""
    if not isinstance(raw, dict):
        return 0
    for field in ('article_count', 'total_articles', 'articles_scanned',
                  'articles_analyzed', 'articles_count', 'total_signals'):
        v = raw.get(field)
        if isinstance(v, int) and v > 0:
            return v
    for holder in ('articles_by_source', 'source_counts'):
        d = raw.get(holder)
        if isinstance(d, dict):
            tot = sum(v for v in d.values() if isinstance(v, int))
            if tot:
                return tot
    arts = raw.get('articles')
    if isinstance(arts, list):
        return len(arts)
    return 0


_BAND_TO_LEVEL = {
    'quiet': 0, 'off': 0, 'none': 0, 'dormant': 0, 'baseline': 0, 'normal': 0,
    'low': 0, 'stable': 0, 'holding': 0, 'alignment': 0, 'unknown': 0,
    'inactive': 0,
    'watch': 1, 'rhetorical': 1, 'tilting': 1, 'drifting': 1, 'friction': 1,
    'approaching': 1,
    'contested': 2, 'simmering': 2, 'elevated': 2, 'warning': 2, 'strained': 2,
    'high': 3, 'active': 3, 'fracturing': 3, 'eroding': 3,
    'acute': 4, 'severe': 4, 'critical': 4, 'breached': 4, 'rupture': 4,
    'surge': 5, 'conflict': 5, 'war': 5,
}

_LEVEL_FIELDS_INT   = ('level', 'escalation_level', 'rung', 'threat_level')
_LEVEL_FIELDS_BAND  = ('band', 'threat_band', 'posture', 'state',
                       'relationship', 'class', 'tier', 'mode')
_LEVEL_FIELDS_STAGE = ('stage', 'chain_stage')

_NON_VECTOR_KEYS = {
    'so_what', 'red_lines', 'green_lines', 'diplomatic_track', 'delta',
    'interpretation', 'articles_by_source', 'source_counts', 'actor_summaries',
    'actors', 'rumint', 'dyad_read', 'cross_theater_fingerprints',
    'cross_theater_signals', 'cross_theater_boosts', 'contradiction_flags',
    'corpus_health', 'compound_layers', 'compound_convergence', 'levels',
    'spoke_reads', 'wheel_convergence', 'patron_subtags', 'raw',
    # Dec 23 2026: added by the shared level_gate.py / cadence block to every
    # tracker -- they carry a 'level' but are not vectors.
    'level_gate', 'level_explainer', 'scan_cadence',
}

# Calendar / clock / window vectors are MULTIPLIERS, never standalone signals
# (Black Swan master plan, canonical). They may render as pills but must not
# lift a theatre's level on their own.
_MULTIPLIER_SUFFIXES = ('_clock', '_calendar', '_window', '_season')
_MULTIPLIER_NAMES = {'election_clock', 'referendum_clock', 'winter_calendar',
                     'ramadan_calendar', 'anniversary_window'}


def _is_multiplier_vector(name):
    n = str(name).lower()
    return n in _MULTIPLIER_NAMES or n.endswith(_MULTIPLIER_SUFFIXES)


def _level_from_vector_obj(v):
    """Read a vector object's level across every dialect. None if it has none."""
    if not isinstance(v, dict):
        return None
    for f in _LEVEL_FIELDS_INT:
        x = v.get(f)
        if isinstance(x, bool):
            continue
        if isinstance(x, (int, float)):
            return max(0, min(5, int(x)))
    candidates = []
    for f in _LEVEL_FIELDS_BAND:
        x = v.get(f)
        if isinstance(x, str) and x.strip():
            mapped = _BAND_TO_LEVEL.get(x.strip().lower())
            if mapped is not None:
                candidates.append(mapped)
    for f in _LEVEL_FIELDS_STAGE:
        x = v.get(f)
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            candidates.append(max(0, min(5, int(x))))
        elif isinstance(x, str):
            digits = ''.join(c for c in x if c.isdigit())
            if digits:
                candidates.append(max(0, min(5, int(digits[0]))))
    act = v.get('active')
    if isinstance(act, bool):
        candidates.append(2 if act else 0)
    return max(candidates) if candidates else None


def _extract_vector_levels(raw):
    """Vector levels from a tidy dict, else derived from payload shape."""
    if not isinstance(raw, dict):
        return {}
    vl = raw.get('vector_levels')
    if isinstance(vl, dict) and vl:
        return vl
    derived = {}
    for k, v in raw.items():
        if k in _NON_VECTOR_KEYS or not isinstance(v, dict):
            continue
        lvl = _level_from_vector_obj(v)
        if lvl is not None:
            derived[k] = lvl
    if derived:
        return derived

    # LAST RESORT -- actor-model trackers. Oman, Yemen and the Gulf trio carry
    # no top-level vector objects at all; their reads live inside `actors`, one
    # escalation_level per actor. For those trackers the actors ARE the vectors,
    # so decompose rather than reporting a tracker with nothing to say. Only
    # reached when no other shape yielded anything.
    actors = raw.get('actors')
    if isinstance(actors, dict):
        for k, v in actors.items():
            if not isinstance(v, dict):
                continue
            lvl = _level_from_vector_obj(v)
            if lvl is not None:
                derived[k] = lvl
    return derived


def _peak_signal_level(vector_levels):
    """Highest level among SIGNAL vectors, excluding calendar multipliers."""
    sig = {k: v for k, v in (vector_levels or {}).items()
           if not _is_multiplier_vector(k)}
    return max(sig.values()) if sig else 0


def _extract_display_label(raw):
    """A tracker's own headline label, across dialects.

    Oman (dual-axis stability anchor) emits `banner_label` / `banner_mode`
    rather than `theatre_label`, so the hub rendered its default '---' even on
    a clean 200. Returns '' when the tracker publishes none, letting the
    canonical ladder supply the word.
    """
    if not isinstance(raw, dict):
        return ''
    for f in ('theatre_label', 'banner_label', 'scenario', 'alert_label',
              'composite_label', 'banner_mode', 'alert_level'):
        v = raw.get(f)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ''


# ============================================================
# CONVERGENCE PANEL  (spoke & wheel -- TWO resident hubs)
# ============================================================
# Asia hosts the platform's LARGEST wheel and one of its smallest.
#
#   CHINA -- first-island-chain adversaries (Taiwan, Philippines, Japan,
#            India), BRI corridors reaching three continents (Pakistan,
#            Kazakhstan, Myanmar, Laos, Cambodia, Sri Lanka, Afghanistan),
#            resource clients (Venezuela, Sudan, DRC) and Pacific clients.
#            Most of that rim lives on OTHER backends -- shared Redis is what
#            makes reading it from here possible at all.
#
#   DPRK  -- a small wheel, Israel-sized. Its Russia link INVERTED after
#            Kursk: client became expeditionary supplier. That polarity flip
#            is the read, and it is why DPRK earns a hub rather than sitting
#            as a spoke on China's.
#
# Meanwhile Asian countries feed hubs living ELSEWHERE -- Iran's touch in
# Pakistan, Russia's in Afghanistan. Those EMANATE outward to the global read.
RESIDENT_HUBS = ['china', 'dprk']


def _fetch_commodity_pressure_asia(commodity_id):
    """Commodity pressure for a Layer 2 commodity gate.

    Asia has no local commodity_tracker -- commodity data has exactly one
    producer, on the ME backend, and this backend reads it through the shared
    Redis bus rather than keeping a second copy. One writer, many readers.

    Returns None when the bundle cannot be read, and None is NOT 'normal':
    convergence_layer2 reports an unreadable commodity as unreadable rather
    than letting it pass as quiet.

    No Asia registry entry is commodity-driven today, so this is unused on this
    backend right now. It exists because the day a commodity-driven Asia entry
    is written -- rice is the obvious one -- the gate must already work, rather
    than failing in a way that looks like the commodity is calm.
    """
    if not commodity_id:
        return None
    try:
        bundle = _redis_get('commodity_tracker_cache')
        if not isinstance(bundle, dict):
            return None
        summaries = bundle.get('commodity_summaries') or {}
        if isinstance(summaries, list):
            summaries = {c.get('id') or c.get('commodity'): c
                         for c in summaries if isinstance(c, dict)}
        entry = summaries.get(commodity_id)
        if not isinstance(entry, dict):
            return None
        return {
            'alert_level':  entry.get('alert_level', 'normal'),
            'signal_count': entry.get('signal_count', 0),
            'source':       'ME commodity bundle via shared Redis',
        }
    except Exception as e:
        print('[Asia BLUF] commodity read failed for %s: %s'
              % (commodity_id, str(e)[:120]))
        return None


def _build_convergence_panel():
    """Bidirectional wheel read for the Asia payload. Never raises."""
    if not _WHEEL_READER:
        return None
    try:
        return _build_wheel_panel(
            resident_hubs=RESIDENT_HUBS,
            local_countries=list(TRACKER_KEYS.keys()),
            region='asia',
        )
    except Exception as e:
        print(f"[Asia BLUF] Convergence panel failed (non-fatal): {str(e)[:140]}")
        return None


# ── v-SWR (Nov 5 2026): SERVE OLD, REFRESH BEHIND ───────────────────────
# Before: once the cache expired, the NEXT VISITOR paid for the rebuild (page
# stuck on LOADING; the GPI's 20s fetch could give up and mark the region
# UNAVAILABLE). Now the last BLUF is kept 48h; a visitor always gets it at once,
# a stale one triggers ONE background rebuild, and a timer rebuilds every 2h.
# ?force=true still rebuilds while you wait (never calls Claude).
import threading as _swr_threading
import time as _swr_time
BLUF_KEEP_TTL = 48 * 3600
BLUF_TIMER_SEC = 2 * 3600
_swr_lock = _swr_threading.Lock()
_swr_timer = {'v': False}


def _rebuild_in_background():
    if not _swr_lock.acquire(blocking=False):
        return
    def run():
        try:
            _build_fresh_impl(force=True)
        except Exception as e:
            print('[Asia BLUF] background rebuild failed: %s' % str(e)[:120])
        finally:
            _swr_lock.release()
    _swr_threading.Thread(target=run, daemon=True).start()


def _start_timer():
    if _swr_timer['v']:
        return
    _swr_timer['v'] = True
    def loop():
        # Dec 24 2026: built once soon after a deploy and again when the trackers'
        # first scans are in. Before, a summary built 25 seconds ahead of a corrected
        # scan kept the old level on the page for two hours.
        _swr_time.sleep(90)
        _rebuild_in_background()
        _swr_time.sleep(9 * 60)
        while True:
            _rebuild_in_background()
            _swr_time.sleep(BLUF_TIMER_SEC)
    _swr_threading.Thread(target=loop, daemon=True).start()
    print('[Asia BLUF] background rebuild every %dh' % (BLUF_TIMER_SEC // 3600))


def build_regional_bluf(force=False):
    """A visitor never waits for a rebuild (Nov 5 2026)."""
    if force:
        with _swr_lock:
            return _build_fresh_impl(force=True)
    cached = _redis_get(BLUF_CACHE_KEY)
    if cached and cached.get('generated_at') and cached.get('success', True) is not False:
        try:
            age = (datetime.now(timezone.utc) -
                   datetime.fromisoformat(cached['generated_at'])).total_seconds()
        except Exception:
            age = None
        due = cached.get('refresh_after_sec') or BLUF_CACHE_TTL
        cached['from_cache'] = True
        cached['age_minutes'] = round(age / 60) if age is not None else None
        if age is None or age >= due:
            _rebuild_in_background()
            cached['refreshing'] = True
        return cached
    with _swr_lock:
        return _build_fresh_impl(force=True)


def _build_fresh_impl(force=False):
    """
    Build the Asia regional BLUF. Reads China + Taiwan caches, synthesizes,
    caches result in Redis. Returns dict.

    Cache check is inside this function (matches ME pattern). The endpoint
    handler simply calls this and returns the result.
    """
    # Cache-first unless forced
    if not force:
        cached = _redis_get(BLUF_CACHE_KEY)
        if cached and cached.get('generated_at'):
            try:
                age = (datetime.now(timezone.utc) -
                       datetime.fromisoformat(cached['generated_at'])).total_seconds()
                if age < BLUF_CACHE_TTL:
                    cached['from_cache'] = True
                    return cached
            except Exception:
                pass

    print('[Asia BLUF v2.1] Building regional BLUF from all Asia tracker caches...')

    try:
        trackers = _read_all_trackers()

        if not trackers:
            return {
                'success': False,
                'error':   'No tracker data available',
                'bluf':    'BLUF unavailable -- no tracker caches loaded.',
                'signals': [],
                'top_signals': [],
                'posture_label': 'UNAVAILABLE',
                'posture_color': '#6b7280',
            }

        posture = _determine_regional_posture(trackers)
        bluf    = _build_bluf_prose(posture, trackers)
        # v2.3.0: signals collector returns full pool; cap separately for display
        all_signals = _build_signals(posture, trackers)            # full pool — for GPI axis aggregation
        all_signals = _tag_signal_axes(all_signals)                # Jun 13 2026: multi-axis pills

        # ── LAYER 2 CONVERGENCE ENRICHMENT (v3.3.0 -- Oct 6 2026) ──────
        # Asia has carried four registry entries since May and has never had a
        # Layer 2, so none of them could ever fire: the GPI's Layer 1 looks for
        # an `{id}_active` flag that nothing on this backend was setting.
        #
        # It is NOT a port of the ME implementation. All four Asia entries are
        # regime-axis (commodity: None), and ME's Layer 2 begins by fetching a
        # commodity and skipping when there isn't one -- so copying it here
        # would have produced a function that considers four convergences,
        # enriches zero, and says nothing. convergence_layer2 carries both
        # gates: commodity threshold where there is a commodity, trigger-signal
        # level where there is not.
        #
        # Runs on the FULL pool before the display cap, so a convergence can be
        # triggered by a signal that does not make the top five.
        #
        # Soft import: no module, no enrichment, no crash. A BLUF that fails to
        # publish is worse than one that publishes without convergence flags.
        try:
            from convergence_layer2 import enrich_signals, log_report
            _l2 = enrich_signals(
                all_signals, 'asia',
                commodity_fetch=_fetch_commodity_pressure_asia,
                redis_get=_redis_get, redis_set=_redis_set,
            )
            log_report(_l2, 'Asia BLUF Layer2')
        except ImportError:
            print('[Asia BLUF] convergence_layer2 not deployed -- no convergence '
                  'flags set this cycle. Registry entries for Asia cannot fire '
                  'until it is.')
            _l2 = None
        except Exception as _l2_err:
            print('[Asia BLUF] Layer 2 error (non-fatal): %s' % str(_l2_err)[:200])
            _l2 = None

        top_signals = all_signals[:TOP_SIGNALS_COUNT]                # capped for display
        bluf_blocks = _build_bluf_blocks(posture, trackers)         # approach B structured blocks

        trackers_live = len(trackers)

        # v2.1: Per-theatre summary (canonical — matches ME BLUF output shape)
        theatre_summary = {}
        for t, data in trackers.items():
            lvls       = _safe_dict(data.get('levels'))
            threat_lvl = _safe_int(lvls.get('threat'))
            infl_lvl   = lvls.get('influence')
            theatre_summary[t] = {
                'level':            threat_lvl,
                'label':            ESCALATION_LABELS.get(threat_lvl, 'Unknown'),
                'color':            ESCALATION_COLORS.get(threat_lvl, '#6b7280'),
                'score':            data.get('score', 0),
                'flag':             data.get('flag', THEATRE_FLAGS.get(t, '')),
                'timestamp':        data.get('scanned_at', ''),
                # Hub-render fields (Jul 25 2026) -- let the regional page draw
                # a full banner without calling each tracker's own /summary.
                'display':          THEATRE_DISPLAY.get(t, t.replace('_', ' ').title()),
                'article_count':    _extract_article_count(data.get('raw', {}) or {}),
                'vector_levels':    _extract_vector_levels(data.get('raw', {}) or {}),
                'tracker_label':    _extract_display_label(data.get('raw', {}) or {}),
                # Dual-axis fields:
                'threat_level':     threat_lvl,
                'influence_level':  infl_lvl,
                'green_level':      lvls.get('green'),
                'dominant_axis':    lvls.get('dominant_axis', 'threat'),
                'dominant_level':   lvls.get('dominant_level', threat_lvl),
                'is_dual_axis':     infl_lvl is not None,
                'influence_label':  INFLUENCE_LABELS.get(infl_lvl, '') if infl_lvl is not None else None,
                'influence_color':  INFLUENCE_COLORS.get(infl_lvl, '#6b7280') if infl_lvl is not None else None,
            }

        # Theatres at L3+ (matches ME pattern for GPI consumption)
        theatres_at_l3plus = sum(
            1 for t in theatre_summary.values() if t.get('threat_level', 0) >= 3
        )

        # Average score across live trackers
        scores = [t.get('score', 0) for t in theatre_summary.values()]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0

        result = {
            'success':            True,
            'from_cache':         False,
            'bluf':               bluf,
            'bluf_v2':            bluf_blocks,           # Jun 13 2026: structured paragraph blocks (approach B)
            'signals':            all_signals,           # v2.3.0: FULL signal pool — for GPI axis aggregation
            'top_signals':        top_signals,           # v2.3.0: capped — for display + prose synthesis
            # v3.3.0 (Oct 6 2026) -- THE LAYER 2 REPORT, ON THE PAYLOAD.
            #
            # It was stdout-only for about twenty minutes, and in that time
            # Render ate one of its five lines: the first scan logged "0/4
            # convergence(s) activated" above exactly THREE dark entries, with
            # pla_pressure_japan_response missing. The code emits four; five
            # lines hit stdout in the same millisecond and one did not survive
            # the transport.
            #
            # Which is the whole argument. A diagnostic that lives only in a log
            # is a diagnostic you cannot verify is complete, and this platform
            # has already lost months to audits wired to a print() -- the ME
            # convergence audit, cluster_status, trigger_confirmed. Putting the
            # report on the payload makes "four entries are waiting on an
            # emitter" a thing you can query, count and render, rather than a
            # thing you have to catch scrolling past.
            'layer2':             _l2,

            'posture_label':      posture['label'],
            'posture_color':      posture['color'],
            'peak_level':         posture['peak_level'], # legacy alias
            'max_level':          posture['peak_level'], # canonical (GPI reads this)
            'avg_score':          avg_score,
            'cn_level':           posture['cn_level'],
            'tw_level':           posture['tw_level'],
            'deterrence_gap':     posture['deterrence_gap'],
            'kinetic_pressure':   posture['kinetic_pressure'],
            'red_lines_breached': posture['breached_count'],
            'trackers_live':      trackers_live,
            'theatres_live':      trackers_live,         # canonical alias
            'theatres_at_l3plus': theatres_at_l3plus,    # canonical
            'trackers_total':     len(TRACKER_KEYS),
            'convergence_panel':  _build_convergence_panel(),
            'theatre_summary':    theatre_summary,       # canonical
            'generated_at':       datetime.now(timezone.utc).isoformat(),
            'version':            '2.1.0',
            'region':             'asia',                # canonical (GPI reads this)
            'top_signals_count':  len(top_signals),
        }

        result['refresh_after_sec'] = BLUF_CACHE_TTL
        _redis_set(BLUF_CACHE_KEY, result, ttl=BLUF_KEEP_TTL)
        print(f"[Asia BLUF v2.1] Built: posture={posture['label']}, "
              f"max_level=L{posture['peak_level']}, "
              f"breached={posture['breached_count']}, "
              f"signals={len(top_signals)}, "
              f"deterrence_gap=L{posture['deterrence_gap']}")
        return result

    except Exception as e:
        # Full traceback to Render logs
        print(f"[Asia BLUF] SYNTHESIS EXCEPTION: {e}")
        print(f"[Asia BLUF] Traceback follows:")
        print(traceback.format_exc())
        return {
            'success': False,
            'error':   f'{type(e).__name__}: {str(e)[:300]}',
            'bluf':    'BLUF synthesis failed -- check backend logs for traceback.',
            'signals': [],
            'posture_label': 'ERROR',
            'posture_color': '#6b7280',
        }


# ============================================================
# ROUTE REGISTRATION (matches ME pattern -- imports inside)
# ============================================================
def register_asia_bluf_routes(app):
    """Register Asia BLUF endpoints on the given Flask app."""
    from flask import jsonify, request as flask_request
    _start_timer()

    @app.route('/api/rhetoric/asia/bluf', methods=['GET'])
    def asia_regional_bluf():
        force = flask_request.args.get('force', 'false').lower() == 'true'
        result = build_regional_bluf(force=force)
        return jsonify(result)

    @app.route('/api/rhetoric/asia/bluf/debug', methods=['GET'])
    def asia_regional_bluf_debug():
        """
        Diagnostic endpoint -- reveals what's actually in Redis.
        Does NOT attempt synthesis. Safe to hit even when synthesis is broken.
        """
        try:
            china  = _redis_get(CHINA_CACHE_KEY)
            taiwan = _redis_get(TAIWAN_CACHE_KEY)
            bluf   = _redis_get(BLUF_CACHE_KEY)

            def _describe(obj, name):
                if obj is None:
                    return {'status': 'MISSING', 'name': name}
                if not isinstance(obj, dict):
                    return {'status': 'BAD_TYPE', 'name': name, 'type': type(obj).__name__}
                return {
                    'status':          'OK',
                    'name':            name,
                    'top_level_keys':  sorted(obj.keys()),
                    'has_so_what':     isinstance(obj.get('so_what'), dict),
                    'so_what_keys':    sorted(_safe_dict(obj.get('so_what')).keys()),
                    'has_red_lines':   isinstance(obj.get('red_lines'), list),
                    'red_lines_count': len(_safe_list(obj.get('red_lines'))),
                    'overall_level':   obj.get('overall_level'),
                    'scanned_at':      obj.get('scanned_at'),
                    'version':         obj.get('version'),
                }

            return jsonify({
                'success':          True,
                'redis_configured': bool(UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN),
                'china_cache':      _describe(china,  CHINA_CACHE_KEY),
                'taiwan_cache':     _describe(taiwan, TAIWAN_CACHE_KEY),
                'bluf_cache':       _describe(bluf,   BLUF_CACHE_KEY),
                'module_version':   '2.0.0-asia-bluf',
            })
        except Exception as e:
            return jsonify({
                'success':   False,
                'error':     f'{type(e).__name__}: {str(e)[:300]}',
                'traceback': traceback.format_exc()[:1500],
            }), 500

    print('[Asia BLUF] Routes registered: /api/rhetoric/asia/bluf + /bluf/debug')
