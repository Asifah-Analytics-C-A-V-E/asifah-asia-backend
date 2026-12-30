"""
Asifah Analytics — Asia Backend v1.2.0
March 2026 (v1.0.0)  |  September 21, 2026 (v1.2.0)

Asia-Pacific Conflict Probability Dashboard Backend
Targets: Afghanistan, Australia, China, India, Japan, North Korea, Pakistan, Philippines, South Korea, Taiwan, Vietnam

Architecture modeled on Europe backend (app.py v1.1.0)
Adapted for Asia-Pacific geopolitical monitoring with:
  - Asia-Pacific source weights (SCMP, Nikkei, The Hindu, Yonhap, etc.)
  - GDELT languages: English, Mandarin (zho), Korean (kor), Urdu (urd), Dari (prs)
  - Asia-Pacific Reddit subreddits
  - NOTAM monitoring (FAA NOTAM API — ICAO regions)
  - Flight disruption tracking
  - Military posture integration hooks

v1.8.0 — December 23, 2026
  - Background refresh: the loop wakes every 30 minutes and scans only the
    countries whose stored 7-day read in Redis is 12h old or more (twice a
    day per country). Before, every boot re-scanned all 10 countries after
    30s, then repeated every 6h (4x a day). A Redis lock per country
    (refresh_lock:asia:threat:<t>) stops two workers scanning the same one.
  - Travel advisories: refreshed once a day under a lock, saved to Redis,
    served from Redis on a cold start.
  - ?force gate is per country AND per window, so a 7-day scan no longer
    blocks the 24h / 48h / 30-day buttons. A refused force now says so
    (force_refused: true) and returns the stored read with its date.
  - Page loads never start a scan: with nothing stored, the threat endpoint
    returns a pending_scan placeholder (probability null).
  - Rate-limited and error replies carry probability null, not 0, and say
    "Daily limit" (the window is 24h). Every threat reply carries 'days'.

v1.3.0 — September 27, 2026
  - Brave routed through the shared brave_gateway (was calling the API
    directly, so Asia spent from the 6,000/month plan without appearing in
    any budget and without standing down on a 402 — the same gap Africa
    had). Direct path kept as the fallback.
  - RSS feeds report to feed_health: a retired feed now announces itself
    instead of quietly shrinking the corpus. Both RSS fetchers also had NO
    else branch on status_code == 200, so every 403/429/503 vanished in
    silence; they are recorded now.
  - /health carries 'feeds', 'brave_budget' and which gateways loaded.

v1.2.0 — September 21, 2026
  - ONE version constant (ASIA_BACKEND_VERSION). Seven hardcoded version
    strings had drifted: the scan said 1.1.0 while /health, /, the dashboard,
    NOTAMs, flights and advisories all still said 1.0.0. Every payload now
    reads the same constant, so a deploy is identifiable from any endpoint.
  - Reddit: search.json -> search.rss, one request per subreddit instead of
    three (~504 -> ~168 per sweep), 30-min cooldown kept, per-target outcome
    counts surfaced on /health under 'reddit'.

v1.0.0 — Initial build
  - All threat/NOTAM/flight data cached in memory with 4-hour TTL
  - Background thread refreshes all caches automatically (since v1.8.0:
    each country when its stored read is 12h old)
  - Normal page loads return cached data in <100ms
  - Force fresh scan with ?force=true query parameter
  - /api/asia/dashboard endpoint returns all country scores in one call

© 2026 Asifah Analytics. All rights reserved.
"""

# If a compiled library ever crashes the process, print which line of ours was
# running, on every thread, to the log. Costs nothing until then.
import faulthandler
faulthandler.enable()

# Keep memory level between scans (Africa ran out of its 512 MB on Dec 26 2026).
# Must run before the other imports. See memory_care.py; MEMORY_CARE=0 turns it off.
try:
    import memory_care
    memory_care.start()
except Exception as _mc_e:
    print(f"[Memory] memory_care unavailable: {_mc_e}")

# Dec 26 2026: watch Google News searches so a failed search can't lower a level.
# Installed before any tracker loads (search_health.py, scan_health.py v1.1.0).
try:
    import search_health
    search_health.install()
except Exception as _sh_err:
    print('[Search Health] not installed: %s' % _sh_err)
# Dec 30 2026: a large Redis value that has not changed is not downloaded again
# (redis_saver.py). REDIS_SAVER=0 turns it off.
try:
    import redis_saver
    redis_saver.install()
except Exception as _rs_err:
    print('[Redis saver] not installed: %s' % _rs_err)

from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
from datetime import datetime, timezone, timedelta
import os
import time
import re
import xml.etree.ElementTree as ET
import threading
import json

# ── v1.7.1 (Nov 5 2026, source census): lenient feed parsing ──
# Ariana News failed with "XML declaration not at start" (a blank line before
# <?xml). Tolerates that, a BOM, control characters and bare '&'.
_BAD_XML_CHARS = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')
_BARE_AMP = re.compile(r'&(?!#?[A-Za-z0-9]+;)')


def _lenient_root(content):
    try:
        return ET.fromstring(content)
    except ET.ParseError:
        text = content.decode('utf-8', 'replace') if isinstance(content, bytes) else content
        text = _BAD_XML_CHARS.sub('', text.lstrip('\ufeff \r\n\t'))
        text = _BARE_AMP.sub('&amp;', text)
        return ET.fromstring(text.encode('utf-8'))


# ── Shared gateways + feed health (Sep 27 2026) ──────────────────────
# Optional imports: a missing module changes nothing except the honesty of
# the /health payload, which says so rather than implying all is well.
try:
    from brave_gateway import brave_fetch as _gw_brave, brave_stats as _gw_brave_stats
    _BRAVE_GATEWAY = True
    print("[Asia Brave] Shared Brave gateway loaded (daily budget enforced)")
except ImportError:
    _gw_brave = None
    _gw_brave_stats = None
    _BRAVE_GATEWAY = False
    print("[Asia Brave] brave_gateway not available -- direct calls, NO shared budget")

try:
    from feed_health import record_fetch as _feed_record, feed_report as _feed_report
    _FEED_HEALTH = True
except ImportError:
    _feed_record = None
    _feed_report = None
    _FEED_HEALTH = False
    print("[Asia RSS] feed_health not available -- feed deaths will stay silent")

# v1.2.0 — the ONE place the backend version lives. Bump this, nothing else.
ASIA_BACKEND_VERSION = '1.8.4'   # Dec 26 2026: Vietnam's searches ask for the last 7 days, and VnExpress and Tuoi Tre reach its page list | 1.8.3 Dec 24 2026 (c): a card with few scored news stories fills from the news list | 1.8.2 Dec 24 2026 (b): headline lists show news outlets only (saved reads too) | 1.8.1 Dec 24 2026: on-topic article list; Dec 23 2026: twice-daily per-country refresh, per-window force gate, cards read stored scans | Nov 5 2026: source census -- 12 blocked/dead feeds via Google News site: queries, lenient XML parsing (Ariana) | Nov 2 2026 (pm): Philippines tracker + co-occurrence sensors | Nov 2 2026: Asia Actor Matrix | Nov 1 2026: Flight Watch

try:
    from telegram_signals_asia import fetch_asia_telegram_signals
    TELEGRAM_AVAILABLE = True
    print("[Asia Backend] ✅ Telegram signals available")
except ImportError:
    TELEGRAM_AVAILABLE = False
    print("[Asia Backend] ⚠️ Telegram signals not available")

# v1.1.0 (April 2026) — Bluesky as alternate source to Telegram.
# When 13/18 Telegram channels are flood-waited, Bluesky fills the gap.
# Graceful fallback: if module missing, just skip.
try:
    from bluesky_signals_asia import fetch_bluesky_for_target
    BLUESKY_AVAILABLE = True
    print("[Asia Backend] ✅ Bluesky signals available")
except ImportError:
    BLUESKY_AVAILABLE = False
    print("[Asia Backend] ⚠️ Bluesky signals not available")

try:
    from rhetoric_tracker_china import register_china_rhetoric_endpoints
    CHINA_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ China rhetoric tracker loaded")
except ImportError:
    CHINA_RHETORIC_AVAILABLE = False
    print("[Asia Backend] ⚠️ China rhetoric tracker not available")

try:
    from rhetoric_tracker_taiwan import register_taiwan_rhetoric_endpoints
    TAIWAN_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ Taiwan rhetoric tracker loaded")
except Exception as e:
    # v2.1: catch ALL exceptions (not just ImportError) and print full traceback
    # so any underlying NameError / SyntaxError / runtime error is visible in Render logs
    import traceback
    TAIWAN_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Taiwan rhetoric tracker not available — {type(e).__name__}: {e}")
    print("[Asia Backend] === FULL TAIWAN IMPORT TRACEBACK ===")
    traceback.print_exc()
    print("[Asia Backend] === END TAIWAN IMPORT TRACEBACK ===")

try:
    from rhetoric_tracker_afghanistan import register_afghanistan_rhetoric_endpoints
    AFGHANISTAN_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ Afghanistan rhetoric tracker loaded")
except Exception as e:
    AFGHANISTAN_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Afghanistan rhetoric tracker not available — {type(e).__name__}: {e}")

try:
    from rhetoric_tracker_pakistan import register_pakistan_rhetoric_endpoints
    PAKISTAN_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ Pakistan rhetoric tracker loaded")
except Exception as e:
    import traceback
    PAKISTAN_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Pakistan rhetoric tracker not available — {type(e).__name__}: {e}")
    traceback.print_exc()

try:
    from rhetoric_tracker_japan import register_japan_rhetoric_endpoints
    JAPAN_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ Japan rhetoric tracker loaded")
except Exception as e:
    import traceback
    JAPAN_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Japan rhetoric tracker not available — {type(e).__name__}: {e}")
    traceback.print_exc()

try:
    from rhetoric_tracker_vietnam import register_vietnam_rhetoric_endpoints
    VIETNAM_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ Vietnam rhetoric tracker loaded")
except Exception as e:
    import traceback
    VIETNAM_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Vietnam rhetoric tracker not available — {type(e).__name__}: {e}")
    traceback.print_exc()

try:
    from rhetoric_tracker_philippines import register_philippines_rhetoric_endpoints
    PHILIPPINES_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ Philippines rhetoric tracker loaded")
except Exception as e:
    import traceback
    PHILIPPINES_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Philippines rhetoric tracker not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# South Korea (Dec 24 2026 -- asia_rhetoric_engine, config-driven like Finland on Europe)
try:
    from rhetoric_tracker_south_korea import register_south_korea_rhetoric_endpoints
    SOUTH_KOREA_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ South Korea rhetoric tracker loaded")
except Exception as e:
    import traceback
    SOUTH_KOREA_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ South Korea rhetoric tracker not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# Australia (Dec 24 2026 -- same engine; a migration lane built to sit beside Honduras's)
try:
    from rhetoric_tracker_australia import register_australia_rhetoric_endpoints
    from asia_migration_watch import register_asia_migration_endpoints
    AUSTRALIA_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ Australia rhetoric tracker and migration read loaded")
except Exception as e:
    import traceback
    AUSTRALIA_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Australia rhetoric tracker not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# DPRK Leverage Tracker (v1.0 -- Jul 13, 2026)
# Instrument: LEVERAGE INTEGRITY, and the read is INVERTED -- the DPRK escalates
# when its leverage DECAYS, not when it peaks. A test is a RELEVANCE signal.
# Emits crosstheater:dprk:fingerprint AND spoke:china:dprk -- the second China
# spoke, which is what finally justifies building the China wheel reader.
# Tempo target: mode='actor'. Pyongyang ANNOUNCES; silence from a claiming actor
# is the signal. This is the canonical case the tempo engine was built for.
try:
    from rhetoric_tracker_dprk import (
        register_dprk_rhetoric_endpoints,
        start_dprk_rhetoric_scanner,
    )
    DPRK_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ DPRK leverage tracker loaded")
except Exception as e:
    import traceback
    DPRK_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ DPRK leverage tracker not available — {type(e).__name__}: {e}")
    traceback.print_exc()

try:
    from asia_regional_bluf import register_asia_bluf_routes
    ASIA_BLUF_AVAILABLE = True
    print("[Asia Backend] ✅ Asia regional BLUF loaded")
except ImportError:
    ASIA_BLUF_AVAILABLE = False
    print("[Asia Backend] ⚠️ Asia regional BLUF not available")

try:
    from china_stability import register_china_stability_endpoints
    CHINA_STABILITY_AVAILABLE = True
    print("[Asia Backend] ✅ China stability module loaded")
except ImportError:
    CHINA_STABILITY_AVAILABLE = False
    print("[Asia Backend] ⚠️ China stability module not available")

try:
    from pakistan_stability import register_pakistan_stability_endpoints
    PAKISTAN_STABILITY_AVAILABLE = True
    print("[Asia Backend] ✅ Pakistan stability module loaded")
except Exception as e:
    import traceback
    PAKISTAN_STABILITY_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Pakistan stability module not available — {type(e).__name__}: {e}")
    traceback.print_exc()

try:
    from china_humanitarian import register_china_humanitarian_endpoints
    CHINA_HUMANITARIAN_AVAILABLE = True
    print("[Asia Backend] ✅ China humanitarian module loaded")
except ImportError:
    CHINA_HUMANITARIAN_AVAILABLE = False
    print("[Asia Backend] ⚠️ China humanitarian module not available")

# Afghanistan humanitarian / disaster + refugee SENSOR (Jul 2026)
# USGS Hindu Kush bounding-box + IOM DTM + UNHCR population API + GDACS +
# ReliefWeb. Publishes humanitarian:afghanistan:latest for the stability
# page and the future rhetoric tracker's L5 humanitarian gate.
try:
    from afghanistan_humanitarian import register_afghanistan_humanitarian_endpoints
    AFGHANISTAN_HUMANITARIAN_AVAILABLE = True
    print("[Asia Backend] ✅ Afghanistan humanitarian sensor loaded")
except ImportError:
    AFGHANISTAN_HUMANITARIAN_AVAILABLE = False
    print("[Asia Backend] ⚠️ Afghanistan humanitarian sensor not available")

# Convergence Proxy — pulls cross-regional convergence stacks from ME backend
# (mirrors commodity_proxy_europe.py pattern: 12hr Redis cache + passthrough endpoints)
try:
    from convergence_proxy_asia import register_convergence_proxy
    CONVERGENCE_PROXY_AVAILABLE = True
    print("[Asia Backend] ✅ Convergence proxy module loaded")
except Exception as e:
    import traceback
    CONVERGENCE_PROXY_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Convergence proxy not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# Commodity Proxy — fetches per-country commodity exposure from ME backend
# (commodity_tracker.py lives there with COUNTRY_COMMODITY_EXPOSURE for china/japan/taiwan).
# 12hr Redis cache; stability pages call /api/asia/commodity/<target>.
try:
    from commodity_proxy_asia import register_commodity_proxy
    COMMODITY_PROXY_AVAILABLE = True
    print("[Asia Backend] ✅ Commodity proxy module loaded")
except Exception as e:
    import traceback
    COMMODITY_PROXY_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Commodity proxy not available — {type(e).__name__}: {e}")
    traceback.print_exc()

try:
    from asia_market_quotes import register_asia_market_endpoints
    ASIA_MARKET_AVAILABLE = True
    print("[Asia Backend] ✅ Asia market quotes module loaded")
except Exception as e:
    import traceback
    ASIA_MARKET_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Asia market quotes not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# Absorption proxy — forwards detection requests to ME backend's /api/absorption/detect.
# Used by rhetoric_tracker_india.py (and future absorber-class trackers) to fire
# absorption signatures via the shared ME-hosted absorption_detector + catalog.
try:
    from absorption_proxy_asia import register_absorption_proxy
    ABSORPTION_PROXY_AVAILABLE = True
    print("[Asia Backend] ✅ Absorption proxy module loaded")
except Exception as e:
    import traceback
    ABSORPTION_PROXY_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Absorption proxy not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# Jawboning proxy — forwards detection requests to ME backend's /api/jawboning/detect.
# Used by rhetoric_tracker_india.py (and future trackers) to fire jawboning
# signatures from the shared ME-hosted catalog (jawboning_signatures.py +
# jawboning_detector.py). Phase 3 strangler-fig: Modi flags currently computed
# BOTH inline (in india tracker) AND via this proxy (dry-run mode) for
# comparison logging. After ≥3 cycles of matching output, Phase 5 cuts inline.
# Auth retrofit pending — see SECURITY TODO in jawboning_detector.py.
try:
    from jawboning_proxy_asia import register_jawboning_proxy
    JAWBONING_PROXY_AVAILABLE = True
    print("[Asia Backend] ✅ Jawboning proxy module loaded")
except Exception as e:
    import traceback
    JAWBONING_PROXY_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ Jawboning proxy not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# India rhetoric tracker — three-dashboard absorber-class tracker.
# Platform's FIRST absorber-node (is_absorber_node: True in fingerprint).
# Reads upstream Iran/China/Pakistan/US fingerprints, calls absorption proxy
# every 6h, writes India fingerprint to both Redis key conventions.
try:
    from rhetoric_tracker_india import register_india_rhetoric_endpoints
    INDIA_RHETORIC_AVAILABLE = True
    print("[Asia Backend] ✅ India rhetoric tracker module loaded")
except Exception as e:
    import traceback
    INDIA_RHETORIC_AVAILABLE = False
    print(f"[Asia Backend] ⚠️ India rhetoric not available — {type(e).__name__}: {e}")
    traceback.print_exc()

# In-memory Telegram cache — fetched ONCE per refresh cycle, shared across all country scans
_telegram_cache = {'messages': [], 'fetched_at': None, 'ttl_seconds': 4 * 3600}  # v1.1.0 — 4h TTL (was 1h)

app = Flask(__name__)
# Belt-and-suspenders CORS: both flask_cors AND after_request handler
CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=False)

# ========================================
# CONFIGURATION
# ========================================
NEWSAPI_KEY = os.environ.get('NEWSAPI_KEY')
BRAVE_API_KEY = os.environ.get('BRAVE_API_KEY')
BRAVE_NEWS_URL = "https://api.search.brave.com/res/v1/news/search"
GDELT_BASE_URL = "http://api.gdeltproject.org/api/v2/doc/doc"

# Cache TTL in seconds
# v1.1.0 (April 2026) — 12h → 6h. With self-caching working and GDELT
# cooldowns preventing wasted cycles, 4 refreshes/day gives better
# recovery from transient failures and fresher data for users.
# v1.8.0 (Dec 23 2026) -- 6h -> 12h. The refresh loop now re-scans each
# country when its stored read is 12h old, so twice a day, not four times.
CACHE_TTL = 12 * 60 * 60

# NOTAM cache TTL (2 hours)
NOTAM_CACHE_TTL = 2 * 60 * 60

# Upstash Redis (persistent cache across Render cold starts)
UPSTASH_REDIS_URL = os.environ.get('UPSTASH_REDIS_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN')
NOTAM_REDIS_KEY = 'asia_notam_cache'
# FLIGHT_REDIS_KEY retired Nov 1 2026 -- flight_watch.py uses flights:asia:latest
FLIGHT_CACHE_TTL = 12 * 60 * 60  # 12 hours
THREAT_REDIS_PREFIX = 'asia_threat_'  # e.g. asia_threat_taiwan_7d
THREAT_CACHE_TTL = 12 * 60 * 60  # 12 hours -- a stored read younger than this is "fresh"
# v1.8.0: the Redis key itself lives longer than the freshness window, so a
# card always has the last read to show (with its date) between refreshes.
THREAT_REDIS_EXPIRY = 48 * 60 * 60
REFRESH_CHECK_SECONDS = 30 * 60      # how often the loop looks for countries that are due

# Rate limiting
RATE_LIMIT = 100
RATE_LIMIT_WINDOW = 86400
rate_limit_data = {
    'requests': 0,
    'reset_time': time.time() + RATE_LIMIT_WINDOW
}

# ========================================
# IN-MEMORY RESPONSE CACHE
# ========================================
_cache = {}
_cache_lock = threading.Lock()


def cache_get(key):
    """Get a cached response if it exists and is fresh."""
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            return None
        if time.time() - entry['timestamp'] > CACHE_TTL:
            del _cache[key]
            return None
        return entry['data']


def cache_set(key, data):
    """Store a response in the in-memory cache."""
    with _cache_lock:
        _cache[key] = {
            'data': data,
            'timestamp': time.time()
        }


def cache_age(key):
    """Return age of cache entry in seconds, or None if not cached."""
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            return None
        return time.time() - entry['timestamp']


# ========================================
# REDIS HELPERS
# ========================================

def _redis_request(method, path, **kwargs):
    """Make a request to Upstash Redis REST API."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return None
    try:
        url = f"{UPSTASH_REDIS_URL}{path}"
        caller_headers = kwargs.pop('headers', {})
        headers = {"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}"}
        headers.update(caller_headers)
        resp = requests.request(method, url, headers=headers, timeout=5, **kwargs)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"[Redis] Error: {str(e)[:100]}")
    return None

def _get_rhetoric_level(target):
    """Read rhetoric tracker level from Redis crosstheater fingerprint."""
    try:
        if target in ('south_korea', 'australia'):   # Dec 24 2026: engine trackers, read from their own saved result
            result = _redis_request('GET', f'/get/rhetoric:{target}:latest')
            if result and result.get('result'):
                return int(json.loads(result['result']).get('theatre_level') or 0)
            return 0
        key = 'rhetoric:crosstheater:fingerprints'
        result = _redis_request('GET', f'/get/{key}')
        if result and result.get('result'):
            fingerprints = json.loads(result['result'])
            # Nov 2 2026: one generic read. Vietnam and Japan had live trackers
            # but were never wired here, so their cards got no rhetoric boost;
            # Japan writes 'overall_level' rather than 'level'.
            fp_key = {'north_korea': 'north_korea'}.get(target, target)
            if fp_key in ('china', 'taiwan', 'north_korea', 'india', 'pakistan',
                          'japan', 'vietnam', 'philippines'):
                fp = fingerprints.get(fp_key, {}) or {}
                return int(fp.get('level', fp.get('overall_level', 0)) or 0)
    except Exception as e:
        print(f"[Rhetoric Boost] Redis read error: {str(e)[:80]}")
    return 0


# Rhetoric level → probability boost (matches Europe pattern)
RHETORIC_BOOST_TABLE = {
    0: 0,
    1: 2,
    2: 5,
    3: 10,
    4: 18,
    5: 25,
}

# Military posture alert_level → probability boost
MILITARY_POSTURE_BOOST_TABLE = {
    'normal':   0,
    'elevated': 4,
    'high':     9,
    'surge':    15,
}


def _get_military_level(target):
    """
    Read military posture alert_level string for a target FROM REDIS.
    military_tracker.py lives only on ME backend and writes to Redis.
    Asia reads from that shared Redis cache — no duplicate scans.
    Returns (alert_level_str, boost_int) tuple.
    """
    try:
        if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
            return 'normal', 0
        resp = requests.get(
            f'{UPSTASH_REDIS_URL}/get/military_cache',
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=4
        )
        result = resp.json().get('result')
        if not result:
            return 'normal', 0
        data = json.loads(result)
        actors = data.get('actors', {})
        # Try exact match first, then partial (e.g. "china" → "china_pla")
        actor_data = actors.get(target, {})
        if not actor_data:
            for k, v in actors.items():
                if target in k or k in target:
                    actor_data = v
                    break
        alert_level = actor_data.get('alert_level', 'normal')
        boost = MILITARY_POSTURE_BOOST_TABLE.get(alert_level, 0)
        print(f'[Asia v1.1] Military posture {target}: {alert_level} (+{boost})')
        return alert_level, boost
    except Exception as e:
        print(f"[Military Boost] {target} read error: {str(e)[:80]}")
        return 'normal', 0
  
def load_threat_cache_redis(target, days=7):
    """Load threat cache from Redis."""
    key = f"{THREAT_REDIS_PREFIX}{target}_{days}d"
    result = _redis_request('GET', f"/get/{key}")
    if result and result.get('result'):
        try:
            return json.loads(result['result'])
        except Exception:
            pass
    return None


def save_threat_cache_redis(target, data, days=7):
    """Save threat cache to Redis with TTL."""
    key = f"{THREAT_REDIS_PREFIX}{target}_{days}d"
    try:
        payload = json.dumps(data, default=str)
        # Upstash REST: SET key value EX seconds
        _redis_request('POST', f"/set/{key}",
                       data=payload,
                       params={'EX': THREAT_REDIS_EXPIRY},
                       headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}",
                                "Content-Type": "application/json"})
    except Exception as e:
        print(f"[Redis] Save error: {str(e)[:100]}")

def is_threat_cache_fresh_redis(target, days=7):
    """Check if Redis threat cache is fresh. Returns (is_fresh, data)."""
    cached = load_threat_cache_redis(target, days)
    if not cached:
        return False, None
    cached_at = cached.get('cached_at', '')
    if cached_at:
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(
                cached_at.replace('Z', '+00:00'))).total_seconds()
            if age < THREAT_CACHE_TTL:
                return True, cached
        except Exception:
            pass
    return False, None










def upstash_lock(key, ttl_seconds):
    """SET key 1 NX EX ttl -- True if this process got the lock (or Redis is
    unreachable, so work is never blocked by a missing cache)."""
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return True
    try:
        r = requests.post(UPSTASH_REDIS_URL,
                          headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}",
                                   "Content-Type": "application/json"},
                          json=['SET', key, '1', 'NX', 'EX', str(int(ttl_seconds))], timeout=5)
        return r.json().get('result') == 'OK'
    except Exception:
        return True


def _age_seconds(cached_at):
    """Seconds since an ISO timestamp, or None."""
    if not cached_at:
        return None
    try:
        at = datetime.fromisoformat(str(cached_at).replace('Z', '+00:00'))
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - at).total_seconds()
    except Exception:
        return None


def _stored_scan_age(target, days=7):
    """(seconds since this country's stored scan was saved, stored read) --
    (None, None) if nothing is stored."""
    cached = load_threat_cache_redis(target, days)
    if not isinstance(cached, dict):
        return None, None
    return _age_seconds(cached.get('cached_at')), cached


# ========================================
# RATE LIMITING
# ========================================

def check_rate_limit():
    """Simple daily rate limiter."""
    now = time.time()
    if now > rate_limit_data['reset_time']:
        rate_limit_data['requests'] = 0
        rate_limit_data['reset_time'] = now + RATE_LIMIT_WINDOW
    rate_limit_data['requests'] += 1
    return rate_limit_data['requests'] <= RATE_LIMIT


def get_rate_limit_info():
    return {
        'requests_today': rate_limit_data['requests'],
        'limit': RATE_LIMIT,
        'reset_time': rate_limit_data['reset_time']
    }


# ========================================
# BACKGROUND REFRESH THREAD
# ========================================

try:
    from boot_gate import first_scan as _boot_slot, status as _boot_gate_status   # Dec 22 2026
except Exception:
    from contextlib import nullcontext as _boot_slot
    _boot_gate_status = None


def _refresh_all_caches():
    """
    Keep every country's 7-day read no more than 12h old.

    v1.8.0 (Dec 23 2026) -- twice a day PER COUNTRY, not on every boot.
    Before: every boot waited 30s and re-scanned all 10 countries, then
    repeated every 6h (4x a day), so a day with several deploys cost several
    full re-scans. Now the loop wakes every 30 minutes, reads each country's
    stored 7-day scan from Redis, and scans only the countries whose stored
    read is 12h old or more. A Redis lock per country stops a second worker
    (or an overlapping instance during a deploy) scanning the same country.
    """
    print("[Background Refresh] Waiting 30s for app to stabilize before first check...")
    time.sleep(30)

    while True:
        targets = list(TARGET_KEYWORDS.keys())
        scanned, warmed = [], []
        for target in targets:
            try:
                age, stored = _stored_scan_age(target, 7)
                if age is not None and age < THREAT_CACHE_TTL:
                    # Still fresh: warm this worker's memory, no scan.
                    if stored and not cache_get(f'threat_{target}_7d'):
                        cache_set(f'threat_{target}_7d', stored)
                    warmed.append(target)
                    continue
                if not upstash_lock(f'refresh_lock:asia:threat:{target}', 15 * 60):
                    continue   # another worker is scanning this country right now
                print(f"[Background Refresh] Refreshing {target} (stored read "
                      f"{'missing' if age is None else f'{age/3600:.1f}h old'})...")
                from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
                # Dec 22 2026: waits its turn while the server warms up after a deploy
                with _boot_slot(f'Threat scan {target}'), ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(_run_threat_scan, target, 7)
                    try:
                        data = future.result(timeout=120)
                    except FuturesTimeout:
                        print(f"[Background Refresh] ✗ {target} timed out after 120s — skipping")
                        continue
                cache_set(f'threat_{target}_7d', data)
                save_threat_cache_redis(target, data, days=7)
                scanned.append(target)
                print(f"[Background Refresh] ✓ {target} cached (probability: {data.get('probability', '?')}%)")
            except Exception as e:
                print(f"[Background Refresh] ✗ {target} failed: {e}")
            time.sleep(2)

        # (Nov 1 2026) NOTAM and flight refresh live in their own modules.

        # (Dec 24 2026) Travel advisories refresh in travel_advisories.py.

        if scanned:
            print(f"[Background Refresh] Scanned {len(scanned)} due countries: {', '.join(scanned)}; "
                  f"{len(warmed)} still fresh.")
        time.sleep(REFRESH_CHECK_SECONDS)


def start_background_refresh():
    """Start the background refresh thread (daemon so it dies with the app)."""
    thread = threading.Thread(target=_refresh_all_caches, daemon=True)
    thread.start()
    print("[Background Refresh] Thread started — each country re-scanned when its stored read is 12h old")


# ========================================
# U.S. STATE DEPT TRAVEL ADVISORIES
# ========================================
# Dec 24 2026: read by travel_advisories.py -- one background read a day of
# State's whole list, saved in Redis. No page view ever calls State, and no
# level is typed in here. To add a country, add its key to this list.
TRAVEL_ADVISORY_TARGETS = [
    'afghanistan', 'china', 'india', 'japan', 'north_korea', 'pakistan', 'south_korea',
    'taiwan', 'vietnam', 'philippines', 'australia',
]

# ========================================
# SOURCE WEIGHTS — ASIA-PACIFIC EDITION
# ========================================
SOURCE_WEIGHTS = {
    'premium': {
        'sources': [
            'The New York Times', 'The Washington Post', 'Reuters',
            'Associated Press', 'AP News', 'BBC News', 'The Guardian',
            'Financial Times', 'Wall Street Journal', 'The Economist',
            'Nikkei Asia', 'South China Morning Post', 'The Hindu',
            'Yonhap News', 'Kyodo News',
        ],
        'weight': 1.0
    },
    'regional_asia': {
        # v1.1.0 (April 2026) — Source names must match EXACTLY what's passed
        # into fetch_direct_rss() calls below. Previously had "Dawn (Pakistan)"
        # here while RSS call passed "Dawn" — every Pakistan article fell
        # through to standard 0.5 weight. Fixed by aligning strings.
        'sources': [
            'NHK World', 'Japan Times', 'Mainichi', 'Asahi Shimbun',
            'Korea Herald', 'Korea Times', 'Chosun Ilbo',
            'KBS World',  # v1.1.0 — DPRK coverage
            # Pakistan regional — all aligned to RSS-call strings
            'Dawn', 'The News International', 'Geo News',
            'Express Tribune',  # v1.1.0
            'RFE/RL Gandhara (PK)', 'RFE/RL Gandhara', 'SATP Pakistan',
            'Al Jazeera PK',  # v1.1.0
            # India
            'Times of India', 'Hindustan Times', 'NDTV',
            # Taiwan
            'Taipei Times', 'Focus Taiwan', 'Liberty Times',
            # Vietnam / Southeast Asia
            'VnExpress', 'Tuoi Tre News', 'VietnamNet', 'Vietnam News',
            # Australia and the Pacific (Dec 24 2026)
            'ABC News (Australia)', 'RNZ Pacific', 'Sydney Morning Herald', 'The Sydney Morning Herald',
            # China state
            'Global Times', 'Xinhua', 'CGTN',
            # Broadcast + DPRK specialists
            'Radio Free Asia', 'NK News', 'Daily NK', '38 North',
            # Afghan outlets — aligned to RSS-call strings
            'Tolo News', 'TOLOnews', 'Ariana News',
            'Pajhwok Afghan News', 'Khaama Press',
            # International broadcasters
            'Voice of America', 'Radio Free Europe',
        ],
        'weight': 0.8
    },
    'standard': {
        'sources': ['*'],
        'weight': 0.5
    }
}

# ========================================
# TARGET BASELINES — ASIA-PACIFIC
# ========================================
TARGET_BASELINES = {
    # v1.1.0 (April 2026) — Baselines adjusted for nuclear-armed states
    # with active border conflicts. Previously DPRK at +20 and Pakistan
    # at +12 were too low; actual chronic elevated state warrants higher
    # floor given missile tests (DPRK) and Iran/Afghan border wars (Pak).
    'afghanistan': {'base_adjustment': +18, 'description': 'Active Taliban governance; ISIS-K; no US embassy'},
    'north_korea': {'base_adjustment': +25, 'description': 'Nuclear state; active provocations; no US embassy; chronic missile tests'},
    'pakistan':    {'base_adjustment': +18, 'description': 'Nuclear state; TTP insurgency; Iran border strikes; Afghan "open war"'},
    'taiwan':      {'base_adjustment': +10, 'description': 'Active PLA exercises; strait tensions'},
    'south_korea': {'base_adjustment': +8,  'description': 'In range of North Korean artillery and missiles; border the North now calls national; US troop presence tied to trade (Dec 2026)'},
    'china':       {'base_adjustment': +8,  'description': 'Regional power competition; SCS disputes'},
    'india':       {'base_adjustment': +6,  'description': 'Kashmir LoC; China LAC tensions'},
    'japan':       {'base_adjustment': +4,  'description': 'NK missile overflights; China ADIZ pressure; Level 1'},
    'vietnam':     {'base_adjustment': +5,  'description': 'SCS sovereignty disputes (Vanguard Bank/Paracels); China Coast Guard friction; stable one-party state'},
    'australia':   {'base_adjustment': +3,  'description': 'Stable US treaty ally; Chinese ships and close calls nearby; contest over the Pacific islands; terrorism threat "probable" (Dec 2026)'},
    'philippines': {'base_adjustment': +7,  'description': 'West Philippine Sea: China Coast Guard water cannon/ramming at Second Thomas and Scarborough; US treaty ally (MDT); Mindanao insurgency residue'},
}

# ========================================
# TARGET KEYWORDS — ASIA-PACIFIC
# ========================================
TARGET_KEYWORDS = {

    'afghanistan': {
        'keywords': [
            # Core country/actors
            'afghanistan', 'afghan', 'kabul', 'taliban', 'kandahar',
            'helmand', 'nangarhar', 'kunduz', 'herat', 'jalalabad',
            # Militant groups
            'isis-k', 'iskp', 'islamic state khorasan', 'is-khorasan',
            'al-qaeda afghanistan', 'haqqani network', 'sirajuddin haqqani',
            'tehrik-i-taliban', 'ttp', 'pakistani taliban',
            'national resistance front', 'nrf afghanistan', 'panjshir resistance',
            # Pakistan cross-border strikes
            'pakistan strikes afghanistan', 'pakistan bombs afghanistan',
            'pakistan airstrike afghanistan', 'pakistan shelling afghanistan',
            'pakistan afghanistan border attack', 'pakistan afghan border clash',
            'pakistan military operation afghanistan', 'durand line',
            'pakistan afghanistan tension', 'pak-afghan border',
            'torkham border', 'torkham crossing', 'torkham checkpoint',
            'khyber pass attack', 'khyber pass closure',
            # Taliban ops / instability
            'taliban crackdown', 'taliban execution', 'taliban attack',
            'taliban bomb', 'kabul blast', 'kabul explosion', 'kabul attack',
            'suicide bomb afghanistan', 'IED afghanistan',
            'afghanistan airstrike', 'afghanistan bomb blast',
            'afghanistan humanitarian crisis', 'afghanistan famine',
            # Iran border
            'afghanistan iran border', 'iran afghanistan clash',
        ],
        'reddit_keywords': [
            'afghanistan', 'taliban', 'isis-k', 'kabul',
            'pakistan afghanistan', 'afghan conflict',
            'resistance front', 'haqqani', 'iskp',
        ],
    },

    'china': {
        'keywords': [
            'china military', 'pla', 'chinese military', 'peoples liberation army',
            'south china sea', 'taiwan strait', 'china taiwan',
            'china navy', 'plan warship', 'chinese carrier', 'plan carrier',
            'plan exercises', 'pla navy', 'pla air force',
            'china nuclear', 'china missile', 'df-41', 'df-21', 'df-17',
            'china us military', 'china india border',
            'china air force', 'j-20', 'h-6 bomber',
            'xi jinping military', 'china war',
            'china adiz', 'china airspace violation',
            'pla exercise', 'pla drills', 'pla live fire',
            'china blockade taiwan', 'china taiwan contingency',
            'chinese warships', 'chinese destroyer', 'chinese frigate',
            # Iran oil angle — China keeps PLAN assets near Gulf for oil supply protection
            'china iran oil', 'china iran military', 'china iran naval',
            'china warships iran', 'china deploys warships', 'chinese warships iran',
            'warships near iran china', 'plan gulf', 'chinese warship gulf', 'china warship middle east',
            'china iran energy', 'china oil iran sanctions',
            'plan indian ocean', 'china djibouti base',
            'china pakistan gwadar', 'cpec military',
            # SCS / island disputes
            'spratly islands', 'paracel islands', 'scarborough shoal',
            'china philippines', 'china vietnam south sea',
            'china coast guard', 'china water cannon',
            # Japan / Senkaku angle
            'china japan senkaku', 'diaoyu islands',
            'china japan adiz', 'chinese warship japan',
            # Korean peninsula — China as NK backer
            'china north korea', 'china dprk support',
        ],
        'reddit_keywords': [
            'china military', 'pla', 'south china sea', 'taiwan strait',
            'sino', 'china taiwan', 'pla exercise', 'scs',
            'china iran', 'plan carrier', 'chinese warship',
        ],
    },

    'india': {
        'keywords': [
            'india military', 'indian army', 'indian air force', 'indian navy',
            'india pakistan', 'india china border', 'lac', 'line of actual control',
            'kashmir', 'line of control', 'india nuclear',
            'india missile', 'agni missile', 'brahmos',
            'india military exercise', 'quad india',
            'india china standoff', 'galwan valley',
            'india pakistan tension', 'india border skirmish',
            'loc incident', 'loc ceasefire violation', 'kashmir shelling',
            'kashmir gunfight', 'kashmir encounter', 'bsf pakistan',
        ],
        'reddit_keywords': [
            'india military', 'india pakistan', 'india china',
            'kashmir', 'indiandefense',
        ],
    },

    'japan': {
        'keywords': [
            'japan military', 'jsdf', 'japan self defense force',
            'japan taiwan', 'japan china', 'senkaku',
            'japan north korea missile', 'dprk missile japan',
            'japan rearmament', 'japan defense budget',
            'japan us military', 'us bases japan', 'okinawa base',
            'japan scramble jets', 'japan airspace violation',
            'japan coast guard', 'japan naval exercise',
            'japan missile defense', 'pac-3 japan',
        ],
        'reddit_keywords': [
            'japan military', 'jsdf', 'senkaku', 'japan defense',
            'japan', 'japannews',
        ],
    },

    'north_korea': {
        'keywords': [
            # Bare country terms — catch anything
            'north korea', 'dprk', 'pyongyang',
            # Kim Jong Un — every statement is a signal
            'kim jong un', 'kim jong-un', 'kim orders', 'kim inspects',
            'kim threatens', 'kim warns', 'kim vows', 'kim declares',
            'north korean leader',
            # Missile / launch events
            'north korea missile', 'dprk missile', 'north korea launches',
            'dprk launches', 'north korea fires', 'dprk fires',
            'north korea ballistic', 'dprk ballistic',
            'north korea icbm', 'dprk icbm', 'hwasong',
            'pyongyang fires', 'pyongyang launches',
            'north korea test', 'dprk test',
            # Nuclear
            'north korea nuclear', 'dprk nuclear',
            'north korea nuclear weapon', 'dprk nuclear warhead',
            'north korea nuclear test', 'punggye-ri', 'yongbyon',
            'north korea enrichment', 'north korea tactical nuclear',
            # State media / official pronouncements
            'kcna', 'dprk state media', 'korean central news agency',
            'pyongyang warns', 'pyongyang threatens',
            'north korea warns', 'north korea threatens', 'north korea vows',
            # Military activity
            'north korea artillery', 'north korea drone',
            'north korea submarine', 'dprk hypersonic',
            'north korea military exercise', 'north korea provocation',
            'dprk provocation', 'north korea balloon',
            'north korea trash balloon',
            # Troops in Russia — big 2025/2026 story
            'north korea troops russia', 'dprk soldiers ukraine',
            'north korea soldiers deployed', 'korean soldiers russia',
            'north korean troops ukraine',
            # Inter-Korean / DMZ
            'inter-korean', 'dmz', 'north korea south korea',
            'nll violation', 'korean demilitarized zone',
            'dmz incident',
            # Korean language signals
            '북한 미사일', '북한 핵', '김정은', '조선인민군',
            '북한 도발', '북한 발사', '탄도미사일',
        ],
        'reddit_keywords': [
            'north korea', 'dprk', 'kim jong un', 'pyongyang',
            'north korea missile', 'dprk launch', 'icbm launch',
            'north korea nuclear', 'north korea troops russia',
            'northkorea', 'korean peninsula',
        ],
    },

    'pakistan': {
        'keywords': [
            # Bare country terms
            'pakistan military', 'pakistan army', 'ispr',
            # Nuclear / missiles
            'pakistan nuclear', 'shaheen missile', 'nasr missile',
            'pakistan missile test', 'pakistan ballistic missile',
            # India-Pakistan / LoC
            'india pakistan', 'line of control', 'kashmir military',
            'kashmir insurgency', 'loc ceasefire', 'loc incident',
            'india pakistan skirmish', 'india pakistan standoff',
            'pulwama', 'balakot',
            # TTP — daily signal source
            'pakistan taliban', 'ttp attack', 'ttp militants',
            'ttp pakistan', 'tehrik-i-taliban', 'tehrik-e-taliban',
            'ttp kills', 'ttp ambush', 'ttp soldiers',
            # Balochistan insurgency
            'balochistan attack', 'baloch militant',
            'balochistan liberation army', 'bla attack',
            'blf attack', 'baloch insurgent',
            'quetta attack', 'gwadar attack', 'turbat attack',
            # Iran cross-border — major 2026 story
            'iran pakistan border', 'iran strikes pakistan',
            'iran bombs pakistan', 'iran attack pakistan',
            'iran balochistan', 'iran jaish al-adl',
            'jaish al-adl', 'jaish al adl',
            'irgc pakistan', 'iran retaliates pakistan',
            'pakistan retaliates iran', 'pakistan iran border',
            'pakistan iran tension', 'pakistan iran standoff',
            'pakistan closes iran border', 'pakistan iran escalation',
            'pakistan iran incident', 'pakistan iran drone',
            'iran fires missiles pakistan', 'iran fires pakistan',
            'iran fires missiles into', 'iran fires missiles into pakistan',
            'pakistan-iran border', 'pakistan retaliation iran',
            'pakistan retaliates', 'pakistan closes iran',
            'iranian missiles pakistan', 'iranian balochistan',
            # Pakistan military operations
            'pakistan army operation', 'pakistan airspace',
            'pakistan us military', 'pakistan china military',
            'cpec security', 'gwadar security',
            'pakistan coup', 'pakistan bomb blast',
            'pakistan suicide bomb',
            # Cross-border Afghanistan operations — key operational signal
            'pakistan strikes afghanistan', 'pakistan bombs afghanistan',
            'pakistan airstrike afghanistan', 'pakistan shelling afghanistan',
            'pakistan military operation afghanistan', 'pak-afghan border',
            'pakistan afghanistan border attack', 'durand line',
            'afghanistan retaliates pakistan', 'pak-afghan war',
            'pakistan jet afghanistan', 'pakistan bombs khost',
            'pakistan bombs paktika', 'pakistan bombs kunar',
            'pakistan bombs nangarhar', 'pakistan bombs bajaur',
        ],
        'reddit_keywords': [
            'pakistan military', 'pakistan army', 'india pakistan',
            'kashmir', 'pakistan afghanistan', 'ttp attack',
            'balochistan attack', 'iran pakistan border',
            'pakistan iran', 'jaish al-adl', 'pakistan news',
        ],
    },

    'australia': {
        'keywords': [
            # First 8 are the query the APIs see: one per pressure
            'australia china', 'aukus', 'australia defence force', 'australia pacific islands',
            'australia tariff', 'australia iron ore', 'australia nauru', 'australia terrorism',
            # Relevance net (never queried)
            'australian navy', 'australian warship', 'australian aircraft', 'australian defence',
            'hmas stirling', 'pine gap', 'marine rotational force', 'darwin port', 'port of darwin',
            'australia solomon islands', 'australia papua new guinea', 'australia vanuatu', 'australia fiji',
            'naoero', 'nzyq', 'australia asylum', 'australia lng', 'australia rare earths',
            'australia lithium', 'one nation', 'penny wong', 'richard marles', 'australian federal police',
        ],
        'reddit_keywords': [
            'australia china', 'australian navy', 'australia pacific islands', 'aukus',
            'CredibleDefense',
        ],
    },

    'south_korea': {
        'keywords': [
            # First 8 are the query the APIs see (Dec 24 2026: one per pressure,
            # not eight ways of saying "military").
            'south korea military', 'south korea north korea', 'us forces korea',
            'south korea tariff', 'south korea china', 'south korea stocks',
            'south korea missile', 'south korea japan',
            # Relevance net (never queried)
            'rok military', 'roka', 'inter-korean', 'usfk', 'camp humphreys',
            'opcon', 'south korea nuclear', 'dmz incident',
            'korean demilitarized zone', 'military demarcation line',
            'northern limit line', 'yellow sea structure', 'kadiz',
            'rok arms export', 'korea defense budget',
        ],
        'reddit_keywords': [
            'south korea military', 'korea', 'korean peninsula',
            'north korea', 'CredibleDefense',
        ],
    },

    'taiwan': {
        'keywords': [
            'taiwan strait', 'taiwan military', 'roc military',
            'pla taiwan', 'taiwan adiz', 'china taiwan',
            'taiwan invasion', 'taiwan blockade',
            'taiwan us arms', 'us taiwan defense',
            'taiwan strait incursion', 'median line violation',
            'joint sword', 'pla exercise taiwan',
            'taiwan independence', 'taiwan contingency',
            'seventh fleet taiwan', 'taiwan japan defense',
        ],
        'reddit_keywords': [
            'taiwan', 'taiwan strait', 'pla taiwan', 'china taiwan',
            'taiwan defense', 'CredibleDefense',
        ],
    },

    'vietnam': {
        'keywords': [
            # Top 8 form the NewsAPI/GDELT query (keywords[:8]) - keep them sharp
            'south china sea vietnam', 'vanguard bank',
            'vietnam china standoff', 'vietnam coast guard',
            'spratly islands', 'paracel islands',
            'vietnam maritime', 'us vietnam defense',
            # Maritime sovereignty / incidents
            'vietnam south china sea', 'china survey vessel vietnam',
            'china coast guard vietnam', 'vietnam oil rig standoff',
            'haiyang dizhi', 'vietnam fishing vessel china',
            'vietnam maritime militia', 'cam ranh bay',
            # External balancing / partnerships
            'vietnam comprehensive strategic partnership',
            'vietnam philippines coast guard', 'vietnam india defense',
            'vietnam russia arms', 'vietnam navy', 'vietnam naval exercise',
        ],
        'reddit_keywords': [
            'vietnam', 'south china sea', 'vanguard bank',
            'spratly', 'CredibleDefense',
        ],
    },

    'philippines': {
        'keywords': [
            # Top 8 form the NewsAPI/GDELT query (keywords[:8]) - keep them sharp
            'west philippine sea', 'second thomas shoal',
            'scarborough shoal', 'china coast guard philippines',
            'ayungin shoal', 'sabina shoal',
            'philippines mutual defense treaty', 'philippine coast guard',
            # Incidents
            'water cannon philippine', 'sierra madre resupply',
            'bajo de masinloc', 'pag-asa island', 'chinese maritime militia',
            # Alliance / partners
            'edca', 'balikatan', 'typhon philippines', 'nmesis',
            'japan philippines reciprocal access', 'brahmos philippines',
            # Domestic
            'sara duterte impeachment', 'mindanao', 'bangsamoro',
        ],
        'reddit_keywords': [
            'west philippine sea', 'scarborough', 'philippines china',
            'CredibleDefense',
        ],
    },
}


# ========================================
# NOTAM REGIONS — ASIA-PACIFIC ICAO CODES
# ========================================


# ========================================
# REDDIT CONFIGURATION — ASIA-PACIFIC
# ========================================
REDDIT_USER_AGENT = f"AsifahAnalytics-Asia/{ASIA_BACKEND_VERSION} (OSINT monitoring tool)"

# ── v1.4.0 (Nov 1 2026) public ?force gate ─────────────────────────────
# ?force=true on a public endpoint ran a live scan for anyone on the internet.
# Now: one forced rescan per endpoint path per 15 minutes (Upstash SET NX EX).
# Inside the window the request gets the cache. No Redis -> allowed (fail-open).
def _public_force_allowed(key):
    _url = os.environ.get('UPSTASH_REDIS_URL')
    _tok = os.environ.get('UPSTASH_REDIS_TOKEN')
    if not (_url and _tok):
        return True
    try:
        _r = requests.get(f"{_url}/set/force_gate:asia:{key.strip('/').replace('/', ':')}/1/NX/EX/900",
                          headers={'Authorization': f'Bearer {_tok}'}, timeout=4)
        return _r.json().get('result') == 'OK'
    except Exception:
        return True


# v1.3.1 (Oct 3 2026) -- the same treatment v1.2.0 gave the version strings,
# now for the User-Agent. Reddit was fixed in v1.2.0 and three call sites were
# missed: GDELT still announced version 1.1 (two releases stale, the exact
# drift v1.2.0 set out to end), and the two RSS fetchers sent a bare
# 'Mozilla/5.0' that identifies nothing at all.
#
# A bare 'Mozilla/5.0' is not a disguise -- it is too minimal to pass as a
# browser and too vague to be allow-listed. It gets the worst of both.
#
# WATCH AFTER DEPLOY: fetch_direct_rss() is the one to watch. It fetches
# arbitrary publisher feeds, so if any publisher refuses identified bots this
# is where it will show. feed_health will name the feed. The fix then is a
# documented exception at that feed, not a retreat to anonymity.
ASIA_USER_AGENT = (f"AsifahAnalytics-Asia/{ASIA_BACKEND_VERSION} "
                   f"(OSINT monitoring tool; +https://asifahanalytics.com)")
# Nov 1 2026: crawler form for direct RSS (was a bare 'Mozilla/5.0' at the call site)
ASIA_FEED_USER_AGENT = (f"Mozilla/5.0 (compatible; AsifahAnalytics-Asia/{ASIA_BACKEND_VERSION}; "
                        f"+https://asifahanalytics.com)")
REDDIT_SUBREDDITS = {
    # -------------------------------------------------------
    # AFGHANISTAN — Taliban ops, TTP, ISIS-K, Pak cross-border
    # -------------------------------------------------------
    'afghanistan': [
        # Core geopolitics / defense — always high signal
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        # The one you thought I'd laugh at — active Asia geopolitics community
        'anime_titties',
        # Country-specific
        'afghanistan', 'Pashtun', 'pakistan',
        # Regional
        'SouthAsia', 'CentralAsia',
        # Conflict tracking
        'CombatFootage', 'UkraineRussiaReport',
        # Iran angle (Iran-Pak border, IRGC Jaish al-Adl ops)
        'iran',
    ],

    # -------------------------------------------------------
    # CHINA — PLA, SCS, Taiwan Strait, Iran oil, PLAN deployments
    # -------------------------------------------------------
    'china': [
        # Core
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # China-specific
        'Sino', 'china',
        # Taiwan / SCS adversaries
        'taiwan', 'Taiwanese', 'Philippines', 'Vietnam',
        # Regional
        'EastAsia', 'AsiaPacific', 'southeast_asia',
        # Alliance watchers
        'Australia',
        # Naval / air
        'navy', 'AirForce',
        # Iran oil angle (China-Iran energy)
        'iran',
        # Conflict footage for SCS incidents
        'CombatFootage',
    ],

    # -------------------------------------------------------
    # INDIA — LAC, LoC, Pakistan, Quad, Indian Ocean
    # -------------------------------------------------------
    'india': [
        # Core
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # India-specific
        'india', 'IndiaSpeaks', 'IndiaDefence',
        # Adversary angle
        'pakistan', 'Sino',
        # Regional
        'SouthAsia',
        # Conflict footage
        'CombatFootage',
        # Alliance angle
        'Australia',
    ],

    # -------------------------------------------------------
    # JAPAN — JSDF, Senkaku, NK missile alerts, AUKUS
    # -------------------------------------------------------
    'japan': [
        # Core
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # Japan-specific
        'japan', 'japannews',
        # Regional / adversary angle
        'EastAsia', 'AsiaPacific', 'Sino',
        # North Korea missile alerts
        'northkorea', 'korea',
        # Naval / air (7th Fleet, JSDF)
        'navy', 'AirForce',
        # Alliance
        'Australia',
    ],

    # -------------------------------------------------------
    # NORTH KOREA — missile launches, nuclear, troops in Russia
    # -------------------------------------------------------
    'north_korea': [
        # Core
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # NK-specific
        'northkorea', 'korea',
        # Regional
        'EastAsia', 'AsiaPacific',
        # NK troops in Ukraine — cross-post source
        'ukraine', 'UkraineRussiaReport',
        # Conflict footage (missile launches, border incidents)
        'CombatFootage',
        # South Korea existential angle
        'southkorea',
    ],

    # -------------------------------------------------------
    # PAKISTAN — TTP, Balochistan, Iran border, India LoC, nuclear
    # -------------------------------------------------------
    'pakistan': [
        # Core
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # Pakistan-specific
        'pakistan', 'Pashtun',
        # India angle (LoC, Kashmir)
        'india', 'IndiaSpeaks',
        # Afghanistan angle (TTP, cross-border)
        'afghanistan',
        # Iran angle (Iran-Pak border strikes, Jaish al-Adl)
        'iran',
        # Regional
        'SouthAsia',
        # Conflict footage
        'CombatFootage',
    ],

    # -------------------------------------------------------
    # SOUTH KOREA — NK threat, USFK, inter-Korean, NK troops in Russia
    # -------------------------------------------------------
    'south_korea': [
        # Core
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # Korea-specific
        'korea', 'southkorea', 'northkorea',
        # Regional
        'EastAsia', 'AsiaPacific',
        # NK troops in Russia context
        'ukraine', 'UkraineRussiaReport',
        # Conflict footage (NK provocations, artillery)
        'CombatFootage',
    ],

    # -------------------------------------------------------
    # TAIWAN — PLA exercises, strait crossings, blockade scenarios
    # -------------------------------------------------------
    'taiwan': [
        # Core
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # Taiwan-specific
        'taiwan', 'Taiwanese',
        # China angle
        'Sino', 'china',
        # Regional — SCS neighbors watch Taiwan closely
        'EastAsia', 'AsiaPacific', 'Philippines', 'Vietnam',
        # Alliance watchers
        'Australia',
        # Naval (7th Fleet, PLAN)
        'navy', 'AirForce',
        # Conflict footage
        'CombatFootage',
    ],

    # -------------------------------------------------------
    # VIETNAM - South China Sea, Vanguard Bank, China CG friction
    # -------------------------------------------------------
    'vietnam': [
        # Core geopolitics / defense
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'WarCollege', 'NCD', 'GlobalPowers', 'OSINT',
        'anime_titties',
        # Vietnam-specific
        'Vietnam',
        # SCS neighbors / China angle
        'Philippines', 'Sino', 'china', 'taiwan',
        # Regional
        'southeast_asia', 'AsiaPacific', 'EastAsia',
        # Naval
        'navy', 'WarshipPorn',
        # Conflict footage
        'CombatFootage',
    ],

    # -------------------------------------------------------
    # PHILIPPINES - West Philippine Sea, MDT, Duterte rupture
    # -------------------------------------------------------
    'australia': [
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'OSINT',
        'australia', 'AustralianPolitics', 'Sino',
        'AsiaPacific', 'navy',
    ],
    'philippines': [
        'geopolitics', 'CredibleDefense', 'worldnews', 'LessCredibleDefence',
        'NCD', 'OSINT',
        'Philippines', 'phinvest', 'Sino',
        'southeast_asia', 'AsiaPacific',
        'navy', 'CombatFootage',
    ],
}


# ========================================
# ASIA-PACIFIC ESCALATION KEYWORDS
# ========================================
ESCALATION_KEYWORDS = [
    'strike', 'attack', 'bombing', 'airstrike', 'missile', 'rocket',
    'military operation', 'offensive', 'retaliate', 'retaliation',
    'response', 'counterattack', 'invasion', 'incursion',
    'shelling', 'artillery', 'drone strike', 'drone attack',
    'threatens', 'warned', 'vowed', 'promised to strike',
    'will respond', 'severe response', 'consequences',
    'mobilization', 'troops deployed', 'forces gathering',
    'military buildup', 'reserves called up',
    'killed', 'dead', 'casualties', 'wounded', 'injured',
    'death toll', 'fatalities',
    'nuclear threat', 'nuclear posture', 'tactical nuclear',
    'airspace violation', 'airspace closed', 'no-fly zone',
    'sovereignty violation', 'territorial integrity',
    'flight cancellations', 'cancelled flights', 'suspend flights',
    'suspended flights', 'airline suspends', 'halted flights',
    'grounded flights', 'travel advisory',
    'do not travel', 'avoid all travel', 'reconsider travel',
    # Asia-specific escalation
    'median line violation', 'adiz violation',
    'taiwan strait closure', 'blockade taiwan',
    'icbm launch', 'missile test north korea',
    'nuclear test dprk', 'kim jong un orders',
    'line of actual control', 'galwan', 'doklam',
    'pakistan india skirmish', 'kashmir shelling',
    'pla exercise live fire', 'joint sword',
    'carrier group deployment', 'seventh fleet',
    'scrambles jets', 'jets scrambled',
    'base attacked', 'base hit', 'base struck',
    'intercepts missile', 'shoots down missile',
    'air defense activated', 'pac-3 activated',
    'regime change', 'coup attempt',
    # Airlines
    'cathay pacific cancel', 'japan airlines cancel',
    'ana cancel flights', 'korean air cancel',
    'air india cancel', 'pia cancel flights',
    'china airlines cancel', 'eva air cancel',
]


# ========================================
# DATE PARSING HELPER
# ========================================

def parse_pub_date(pub_str):
    """
    Robustly parse a publication date string into a UTC-aware datetime.
    Handles ISO 8601, RFC 2822, and GDELT seendate formats.
    Always returns a timezone-aware datetime or None.
    """
    if not pub_str:
        return None

    def _make_aware(dt):
        """Ensure datetime is timezone-aware (UTC)."""
        if dt is not None and dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    try:
        # ISO 8601 / RFC 3339 (most common: NewsAPI, Reddit)
        dt = datetime.fromisoformat(pub_str.replace('Z', '+00:00'))
        return _make_aware(dt)
    except (ValueError, AttributeError):
        pass
    try:
        # RFC 2822 (RSS feeds): "Thu, 12 Mar 2026 12:28:03 GMT"
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(pub_str).astimezone(timezone.utc)
    except Exception:
        pass
    try:
        # GDELT seendate format: "20260312T122803Z" or "20260312122803"
        clean = pub_str.replace('T', '').replace('Z', '').replace('-', '').replace(':', '').replace(' ', '')
        if len(clean) >= 14:
            return datetime.strptime(clean[:14], '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
        elif len(clean) == 8:
            return datetime.strptime(clean[:8], '%Y%m%d').replace(tzinfo=timezone.utc)
    except Exception:
        pass
    return None


# ========================================
# ARTICLE FETCHING — NEWS API
# ========================================
# ── NewsAPI via the shared newsapi_gateway (Oct 18 2026) ──────────────
# A FALLBACK, not a feed: real requests only when GDELT is blind (or have=
# says this scan is thin); 24h cache; one 100/day key budgeted across all
# five backends. [] is never "no news" -- the reason is in the log and at
# GET /api/newsapi/health. Key: NEWSAPI_GATEWAY_KEY (NEWSAPI_KEY retired).
try:
    from newsapi_gateway import newsapi_fetch as _napi_fetch, register_newsapi_routes
    register_newsapi_routes(app)
except ImportError:
    _napi_fetch = None
    print("[Asia v1.0] newsapi_gateway missing -- NewsAPI off (no direct fallback, by design)")

# Article Reader (Dec 19 2026, trafilatura). Registers /api/feeds/replacements
# (feed addresses that dead/failing outlets publish today -- suggestions only)
# and /api/feeds/article-reader (status).
try:
    from article_reader import register_feed_finder_routes
    register_feed_finder_routes(app, 'asia')
except Exception as e:
    print(f"[App] Article Reader routes failed to register: {e}")

def fetch_newsapi_articles(query, days=7, label=None, have=None):
    """NewsAPI through the gateway. NewsAPI-native dicts, language='en'."""
    if _napi_fetch is None:
        return []
    return _napi_fetch(query, days=days, page_size=30, label=label, have=have, prefix='asia')


def fetch_brave_articles(query, days=7, count=20):
    """Fetch news from Brave Search API. Tertiary fallback when GDELT + NewsAPI
    come back thin (GDELT soft-block / NewsAPI quota). Key in BRAVE_API_KEY env var."""
    if not BRAVE_API_KEY:
        return []
    # v1.3.0 -- through the shared gateway when present: one daily budget
    # across every repo, spend attributed to 'asia/brave', and a 402 stands
    # the whole platform down instead of each module rediscovering it.
    if _BRAVE_GATEWAY and _gw_brave:
        raw = _gw_brave(query[:380], count=min(count, 50),
                        freshness=('pw' if days <= 7 else 'pm'),
                        label='asia/brave') or []
        out = []
        for r in raw:
            # The gateway already returns source as {'name': host}, which is
            # this file's own shape -- pass it through, do not re-wrap.
            src = r.get('source')
            if not isinstance(src, dict):
                src = {'name': src or 'Brave News'}
            out.append({
                'title':       (r.get('title') or '')[:200],
                'description': (r.get('description') or '')[:500],
                'url':         r.get('url') or '',
                'publishedAt': r.get('publishedAt') or r.get('published') or '',
                'source':      src,
                'content':     (r.get('description') or '')[:500],
                'language':    'en',
            })
        if out:
            print(f"[Asia Brave] {len(out)} articles (via gateway)")
        return out
    try:
        headers = {
            'Accept': 'application/json',
            'Accept-Encoding': 'gzip',
            'X-Subscription-Token': BRAVE_API_KEY,
        }
        freshness = 'pw' if days <= 7 else 'pm'  # past-week vs past-month
        params = {
            'q': query[:380],
            'count': min(count, 50),
            'freshness': freshness,
            'spellcheck': 0,
        }
        resp = requests.get(BRAVE_NEWS_URL, headers=headers, params=params, timeout=(5, 12))
        if resp.status_code == 429:
            print("[Asia Brave] rate-limited (429)")
            return []
        if resp.status_code != 200:
            print(f"[Asia Brave] HTTP {resp.status_code}")
            return []
        results = (resp.json().get('results', []) or [])
        articles = []
        for r in results:
            title = (r.get('title', '') or '').strip()
            if not title:
                continue
            desc = (r.get('description', '') or '')
            host = (r.get('meta_url', {}) or {}).get('hostname', '') or 'Brave News'
            articles.append({
                'title':       title[:200],
                'description': desc[:500],
                'url':         r.get('url', ''),
                'publishedAt': r.get('page_age', '') or r.get('age', '') or '',
                'source':      {'name': host},
                'content':     desc[:500],
                'language':    'en',
            })
        if articles:
            print(f"[Asia Brave] {len(articles)} articles (fallback)")
        return articles
    except Exception as e:
        print(f"[Asia Brave] error: {str(e)[:100]}")
        return []


# ========================================
# ARTICLE FETCHING — GDELT
# ========================================

# v1.1.0 — GDELT rate-limit cooldown cache
# When GDELT soft-blocks a language (429 or non-JSON HTML), we remember
# the timestamp and skip that language for 15 minutes to avoid making
# the whole Asia scan exceed the 25s endpoint timeout.
_GDELT_COOLDOWN = {}  # language -> unix_timestamp_when_ok_to_retry
_GDELT_COOLDOWN_SECONDS = 15 * 60  # 15 minutes

# ── Shared GDELT gateway (Jul 23 2026) ────────────────────────────────
# All Asia trackers previously called GDELT directly from concurrent threads
# on one IP, tripping GDELT's soft-block and reading it as an outage. The
# gateway serialises and paces every GDELT call on this backend behind one
# semaphore, with its own circuit breaker and 15-min response cache. If the
# gateway file is absent, the original direct-call path below still works.
try:
    from gdelt_gateway import gdelt_fetch as _gw_fetch
    _GDELT_GATEWAY = True
except ImportError:
    print("[Asia GDELT] gdelt_gateway not available -- using direct GDELT calls")
    _GDELT_GATEWAY = False


def fetch_gdelt_articles(query, days=7, language='eng'):
    """Fetch articles from GDELT API. Hardened against soft-blocks and non-JSON."""
    if _GDELT_GATEWAY:
        # Route through the shared gateway; adapt its canonical article shape
        # back into this file's own NewsAPI-style dialect (source is a DICT,
        # publishedAt, content, short language codes). Shape preserved exactly.
        _lang_map_gw = {
            'eng': 'en', 'zho': 'zh', 'kor': 'ko',
            'urd': 'ur', 'prs': 'fa', 'jpn': 'ja',
        }
        raw = _gw_fetch(query, language=language, timespan=f'{days}d',
                        maxrecords=30, label=f'asia/{language}')
        return [{
            'title':       a.get('title', ''),
            'description': a.get('title', ''),
            'url':         a.get('url', ''),
            'publishedAt': a.get('published', ''),
            'source':      {'name': f"GDELT ({language})"},
            'content':     a.get('title', ''),
            'language':    _lang_map_gw.get(language, language),
        } for a in raw]

    # ── v1.1.0 — Respect per-language cooldown ──
    now = time.time()
    cooldown_until = _GDELT_COOLDOWN.get(language, 0)
    if cooldown_until > now:
        remaining = int(cooldown_until - now)
        print(f"[Asia GDELT] {language}: In cooldown ({remaining}s remaining) — skipping")
        return []

    try:
        params = {
            'query': query,
            'mode': 'artlist',
            'maxrecords': 30,
            'timespan': f'{days}d',
            'format': 'json',
            'sourcelang': language,
        }
        resp = None
        headers = {
            # v1.1.1 — Add explicit UA. Render's default urllib3 UA may trigger
            # GDELT's soft-block heuristics. A real-looking UA reduces false 429s.
            'User-Agent': ASIA_USER_AGENT,
            'Accept': 'application/json,text/plain',
        }
        for attempt in range(2):
            try:
                resp = requests.get(GDELT_BASE_URL, params=params, headers=headers, timeout=(5, 15))
                if resp.status_code == 429:
                    print(f"[Asia GDELT] {language}: Rate limited (429) — cooling down {_GDELT_COOLDOWN_SECONDS // 60}min")
                    _GDELT_COOLDOWN[language] = now + _GDELT_COOLDOWN_SECONDS
                    return []
                if resp.status_code == 200:
                    break
            except requests.Timeout:
                if attempt == 0:
                    print(f"[Asia GDELT] {language}: Retry after timeout...")
                    time.sleep(2)
                    continue
                raise

        if resp and resp.status_code == 200:
            # ── v1.1.0 — Detect HTML error pages (GDELT soft-block signature) ──
            body = resp.text.lstrip()
            if body.startswith('<') or 'html' in resp.headers.get('content-type', '').lower():
                print(f"[Asia GDELT] {language}: HTML response (likely soft-block) — cooling down {_GDELT_COOLDOWN_SECONDS // 60}min")
                _GDELT_COOLDOWN[language] = now + _GDELT_COOLDOWN_SECONDS
                return []

            try:
                data = resp.json()
            except (json.JSONDecodeError, ValueError):
                print(f"[Asia GDELT] {language}: Non-JSON response — cooling down {_GDELT_COOLDOWN_SECONDS // 60}min")
                _GDELT_COOLDOWN[language] = now + _GDELT_COOLDOWN_SECONDS
                return []

            lang_map = {
                'eng': 'en', 'zho': 'zh', 'kor': 'ko',
                'urd': 'ur', 'prs': 'fa', 'jpn': 'ja',
            }
            articles = []
            for art in data.get('articles', []):
                articles.append({
                    'title': art.get('title', ''),
                    'description': art.get('title', ''),
                    'url': art.get('url', ''),
                    'publishedAt': art.get('seendate', ''),
                    'source': {'name': f"GDELT ({language})"},
                    'content': art.get('title', ''),
                    'language': lang_map.get(language, language),
                })
            if articles:
                print(f"[Asia GDELT] {language}: ✓ {len(articles)} articles")
            return articles
    except Exception as e:
        print(f"[Asia GDELT] {language} error: {str(e)[:80]}")
    return []


# ========================================
# ARTICLE FETCHING — GOOGLE NEWS RSS
# ========================================

def fetch_google_news_rss(query, source_name, lang='en', gl='US'):
    """Fetch articles from Google News RSS."""
    articles = []
    try:
        encoded_query = requests.utils.quote(query)
        ceid = f"{lang.upper()}-{gl}"
        url = f"https://news.google.com/rss/search?q={encoded_query}&hl={lang}&gl={gl}&ceid={ceid}"
        _t0 = time.time()
        response = requests.get(url, timeout=(5, 15), headers={'User-Agent': ASIA_USER_AGENT})
        if response.status_code != 200:
            # v1.3.0 -- this branch did not exist: every 403/429/503 fell
            # through in silence and the caller saw an empty list.
            print(f"[Asia RSS] {source_name}: HTTP {response.status_code}")
            if _feed_record:
                _feed_record('asia', url, items=0, label=f'gnews:{source_name}',
                             http_status=response.status_code,
                             duration_ms=(time.time() - _t0) * 1000)
        if response.status_code == 200:
            root = _lenient_root(response.content)
            items = root.findall('.//item')
            for item in items[:15]:
                title_elem = item.find('title')
                link_elem = item.find('link')
                pub_elem = item.find('pubDate')
                if title_elem is not None:
                    articles.append({
                        'title': title_elem.text or '',
                        'description': title_elem.text or '',
                        'url': link_elem.text if link_elem is not None else '',
                        'publishedAt': pub_elem.text if pub_elem is not None else '',
                        'source': {'name': source_name},
                        'content': title_elem.text or '',
                        'language': lang,
                    })
            if _feed_record:
                _feed_record('asia', url, items=len(articles),
                             label=f'gnews:{source_name}', http_status=200,
                             duration_ms=(time.time() - _t0) * 1000)
    except Exception as e:
        print(f"[Asia RSS] {source_name} error: {str(e)[:100]}")
        if _feed_record:
            _feed_record('asia', f'gnews:{source_name}', items=0,
                         label=f'gnews:{source_name}', error=e)
    return articles


def fetch_direct_rss(url, source_name, weight=0.85, max_items=15, page_language=None):
    """Fetch articles directly from an RSS feed URL (not Google News).
    page_language lets the items onto a country page's headline list (see
    _articles_for_page). The score does not read it."""
    articles = []
    try:
        _t0 = time.time()
        response = requests.get(url, timeout=(5, 15), headers={'User-Agent': ASIA_FEED_USER_AGENT})
        if response.status_code != 200:
            print(f"[Direct RSS] {source_name}: HTTP {response.status_code}")
            if _feed_record:
                _feed_record('asia', url, items=0, label=source_name,
                             http_status=response.status_code,
                             duration_ms=(time.time() - _t0) * 1000)
        if response.status_code == 200:
            root = _lenient_root(response.content)
            items = root.findall('.//item')
            for item in items[:max_items]:
                title_elem = item.find('title')
                link_elem = item.find('link')
                pub_elem = item.find('pubDate')
                desc_elem = item.find('description')
                if title_elem is not None and title_elem.text:
                    articles.append({
                        'title': title_elem.text.strip(),
                        'description': (desc_elem.text or title_elem.text or '').strip(),
                        'url': link_elem.text.strip() if link_elem is not None and link_elem.text else '',
                        'publishedAt': pub_elem.text if pub_elem is not None else '',
                        'source': {'name': source_name},
                        'content': title_elem.text.strip(),
                        'source_weight_override': weight,
                        'page_language': page_language,
                    })
            if _feed_record:
                _feed_record('asia', url, items=len(articles), label=source_name,
                             http_status=200,
                             duration_ms=(time.time() - _t0) * 1000)
    except Exception as e:
        print(f"[Direct RSS] {source_name} error: {str(e)[:100]}")
        if _feed_record:
            _feed_record('asia', url, items=0, label=source_name, error=e)
    return articles


# ========================================
# ARTICLE FETCHING — REDDIT
# ========================================

# v1.1.0 — Reddit cooldown (platform-wide, not per-subreddit)
# Reddit aggressively rate-limits unauthenticated requests, often returning
# 429 (Too Many Requests) or 403 (Forbidden) without explicit retry-after.
# When we hit one, cool down ALL Reddit calls for 30 minutes to avoid
# burning through our request budget on a single scan.
_REDDIT_COOLDOWN_UNTIL = 0  # unix timestamp
_REDDIT_COOLDOWN_SECONDS = 30 * 60

# v1.2.0 (Sep 21 2026) — per-target Reddit outcome, surfaced on /health.
REDDIT_HEALTH = {'mechanism': 'search.rss', 'targets': {}, 'last_run': None,
                 'cooldown_until': None}
# Dec 19, 2026 -- Reddit closed its public feeds; /health says so (reddit_status.py).
from reddit_status import health_block as _reddit_health_block
REDDIT_HEALTH.update(_reddit_health_block())
try:
    import social_search   # Dec 22, 2026: Bluesky keyword search + Lemmy
    SOCIAL_SEARCH_AVAILABLE = True
except Exception as _e:   # never let a new source stop the backend booting
    social_search = None
    SOCIAL_SEARCH_AVAILABLE = False
    print(f"[Social Search] module unavailable: {_e}")


def fetch_reddit_posts(target, keywords, days=7):
    """Fetch Reddit posts via search.rss (Atom). v1.2.0 — Sep 21, 2026.

    Two changes from v1.1.0:
      1. search.json -> search.rss. No OAuth, no UA games; verified live
         Sep 20 while the JSON path was failing platform-wide.
      2. ONE request per subreddit instead of THREE. v1.1.0 searched each
         of the first 3 keywords separately: 168 subreddits x 3 = ~504
         requests per sweep, which is a 429 waiting to happen. The same 3
         keywords now go in one query as (a) OR (b) OR (c) -- parentheses
         keep a multi-word keyword like 'china military' meaning what it
         meant before (both words), not 'china' OR 'military'.
    Kept from v1.1.0: the 30-minute platform-wide cooldown on 429.
    Added: every outcome is counted in REDDIT_HEALTH, never silent.
    """
    # v-Dec19-2026: Reddit closed its public feeds (see reddit_status.py).
    from reddit_status import reddit_off
    if reddit_off('Asia threat scan'):
        return []
    global _REDDIT_COOLDOWN_UNTIL
    from html import unescape as _unescape

    articles = []
    subreddits = REDDIT_SUBREDDITS.get(target, [])
    if not subreddits:
        REDDIT_HEALTH['targets'][target] = {
            'status': 'no_subreddits_configured',
            'at': datetime.now(timezone.utc).isoformat()}
        return []

    # ── Respect cooldown ──
    now_ts = time.time()
    if _REDDIT_COOLDOWN_UNTIL > now_ts:
        remaining = int(_REDDIT_COOLDOWN_UNTIL - now_ts)
        print(f"[Asia Reddit] In cooldown ({remaining}s remaining) — skipping all subs")
        REDDIT_HEALTH['targets'][target] = {
            'status': 'skipped_cooldown', 'cooldown_remaining_sec': remaining,
            'at': datetime.now(timezone.utc).isoformat()}
        return []

    since = datetime.now(timezone.utc) - timedelta(days=days)
    if days <= 1:
        time_filter = 'day'
    elif days <= 7:
        time_filter = 'week'
    elif days <= 30:
        time_filter = 'month'
    else:
        time_filter = 'year'

    query = ' OR '.join(f'({k})' for k in keywords[:3])
    atom = '{http://www.w3.org/2005/Atom}'
    counts = {'ok': 0, 'empty': 0, 'forbidden': 0, 'http_error': 0,
              'rate_limited': 0, 'timeout': 0, 'parse_error': 0,
              'exception': 0, 'skipped_after_429': 0}

    for i, subreddit in enumerate(subreddits):
        try:
            response = requests.get(
                f"https://www.reddit.com/r/{subreddit}/search.rss",
                params={'q': query, 'sort': 'new', 'limit': 25,
                        't': time_filter, 'restrict_sr': 'on'},
                timeout=10,
                headers={"User-Agent": REDDIT_USER_AGENT}
            )

            if response.status_code == 429:
                counts['rate_limited'] += 1
                counts['skipped_after_429'] = len(subreddits) - i - 1
                _REDDIT_COOLDOWN_UNTIL = time.time() + _REDDIT_COOLDOWN_SECONDS
                REDDIT_HEALTH['cooldown_until'] = datetime.fromtimestamp(
                    _REDDIT_COOLDOWN_UNTIL, tz=timezone.utc).isoformat()
                print(f"[Asia Reddit] 429 rate-limited on r/{subreddit} — "
                      f"cooling down {_REDDIT_COOLDOWN_SECONDS // 60}min")
                break
            if response.status_code == 403:
                counts['forbidden'] += 1
                print(f"[Asia Reddit] 403 forbidden (r/{subreddit}) — skipping")
                continue
            if response.status_code != 200:
                counts['http_error'] += 1
                print(f"[Asia Reddit] r/{subreddit} HTTP {response.status_code} — skipping")
                continue

            try:
                root = _lenient_root(response.content)
            except ET.ParseError:
                counts['parse_error'] += 1
                print(f"[Asia Reddit] r/{subreddit} unparseable feed "
                      f"({len(response.content)} bytes)")
                continue

            sub_count = 0
            for entry in root.findall(f'{atom}entry'):
                published = (entry.findtext(f'{atom}published')
                             or entry.findtext(f'{atom}updated') or '')
                try:
                    post_time = datetime.fromisoformat(published.replace('Z', '+00:00'))
                    if post_time.tzinfo is None:
                        post_time = post_time.replace(tzinfo=timezone.utc)
                except ValueError:
                    post_time = None
                if post_time is not None and post_time < since:
                    continue

                link_el = entry.find(f'{atom}link')
                link = link_el.get('href', '') if link_el is not None else ''
                text = _unescape(re.sub(r'<[^>]+>', ' ', entry.findtext(f'{atom}content') or ''))
                text = re.sub(r'\s+', ' ', text).strip()
                text = re.sub(r'submitted by\s+/u/\S+.*$', '', text).strip()

                articles.append({
                    'title': (entry.findtext(f'{atom}title') or '').strip(),
                    'description': text[:500],
                    'url': link,
                    'publishedAt': post_time.isoformat() if post_time else published,
                    'source': {'name': f"r/{subreddit}"},
                    'content': text[:500],
                    'language': 'en',
                })
                sub_count += 1

            if sub_count:
                counts['ok'] += 1
            else:
                counts['empty'] += 1
        except requests.Timeout:
            counts['timeout'] += 1
            print(f"[Asia Reddit] r/{subreddit} timeout — skipping")
        except Exception as e:
            counts['exception'] += 1
            print(f"[Asia Reddit] r/{subreddit} error: {str(e)[:80]}")
        finally:
            time.sleep(1.0)

    REDDIT_HEALTH['targets'][target] = dict(
        counts, posts=len(articles), subreddits=len(subreddits),
        at=datetime.now(timezone.utc).isoformat())
    REDDIT_HEALTH['last_run'] = datetime.now(timezone.utc).isoformat()
    print(f"[Asia Reddit] {target}: {len(articles)} posts from "
          f"{counts['ok']}/{len(subreddits)} subs | {counts}")
    return articles


def fetch_social_lane(target, keywords, days=7):
    """The social-commentary lane for a threat scan. v1.0 -- Dec 22, 2026.

    Reddit (empty while REDDIT_ENABLED is off) plus the open replacement:
    Bluesky keyword search and Lemmy, searched with the target's existing
    reddit_keywords. Same as the Middle East backend. Never raises.
    """
    posts = fetch_reddit_posts(target, keywords, days)
    if SOCIAL_SEARCH_AVAILABLE:
        try:
            posts = posts + social_search.search_commentary(target, keywords, days)
        except Exception as e:
            print(f"[Social Search] {target} error: {str(e)[:120]}")
    return posts


# ========================================
# THREAT SCORING
# ========================================

def get_source_weight(source_name):
    """Return source credibility weight."""
    for tier, tier_data in SOURCE_WEIGHTS.items():
        if tier == 'standard':
            continue
        if source_name in tier_data.get('sources', []):
            return tier_data['weight']
    return SOURCE_WEIGHTS['standard']['weight']


SOCIAL_SOURCE_HINTS = (
    'r/', 'reddit', 'bluesky', 'bsky', 'telegram', 'nitter',
    'social', 'mirror', 'lemmy')

EXPANDED_PRESSURE_SIGNALS = {
    'kinetic': {
        'weight': 2.0,
        'phrases': [
            'missile launch', 'missile test', 'ballistic missile',
            'drone strike', 'airspace violation', 'naval blockade',
            'live-fire drill', 'border clash', 'cross-border fire',
            'artillery fire', 'incursion', 'intercepted',
            'å¯¼å¼¹', 'å¯¦å¼¹', 'ç©ºåŸŸ', 'æµ·å³½', 'è¶Šç•Œ',
            'ë¯¸ì‚¬ì¼', 'í¬ê²©', 'ë¬´ì¸ê¸°', 'êµ­ê²½',
            'Ù…ÛŒØ²Ø§Ø¦Ù„', 'Ú¯ÙˆÙ„ÛŒ Ø¨Ø§Ø±ÛŒ', 'Ù¾ÛØ§Ú‘ÛŒ',
        ],
    },
    'mobilization': {
        'weight': 1.3,
        'phrases': [
            'troop movement', 'mobilization', 'reserve call-up',
            'combat readiness', 'evacuation order', 'embassy drawdown',
            'carrier group', 'amphibious exercise', 'air defense alert',
            'åŠ¨å‘˜', 'å†›æ¼”', 'æˆ˜å¤‡', 'ç–æ•£',
            'ë™ì›', 'êµ°ì‚¬ í›ˆë ¨', 'ëŒ€í”¼',
            'Ø§Ù†Ø®Ù„Ø§Ø¡', 'Ø¬Ù†Ú¯ÛŒ ØªÛŒØ§Ø±ÛŒ',
        ],
    },
    'structural': {
        'weight': 0.8,
        'phrases': [
            'capital controls', 'currency crisis', 'fuel shortage',
            'food shortage', 'power outage', 'blackout', 'export ban',
            'port closure', 'refugee surge', 'internet shutdown',
            'é™ç”µ', 'æ–­ç”µ', 'é£Ÿç‰©çŸ­ç¼º', 'èµ„æœ¬ç®¡åˆ¶',
            'ì •ì „', 'ì‹ëŸ‰ ë¶€ì¡±', 'ì¸í„°ë„· ì°¨ë‹¨',
            'Ø¨Ø¬Ù„ÛŒ Ø¨Ù†Ø¯', 'Ø®ÙˆØ±Ø§Ú© Ø¨Ø­Ø±Ø§Ù†',
        ],
    },
}


def _is_social_source(source_name):
    source_lower = (source_name or '').lower()
    return any(hint in source_lower for hint in SOCIAL_SOURCE_HINTS)


def _calibrated_source_weight(source_name, source_weight):
    if not _is_social_source(source_name):
        return source_weight
    if 'telegram' in source_name.lower():
        return min(source_weight, 0.55)
    return min(source_weight, 0.42)


def detect_expanded_pressure_signals(text):
    """Return additive pressure bonus and labels from multilingual pressure phrases."""
    text_lower = (text or '').lower()
    labels = []
    bonus = 0.0
    for label, config in EXPANDED_PRESSURE_SIGNALS.items():
        if any(phrase.lower() in text_lower for phrase in config['phrases']):
            labels.append(label)
            bonus += config['weight']
    return min(bonus, 3.5), labels


import pressure_index  # Dec 23 2026: shared Pressure Index rules
from headline_sources import news_items, news_only  # Dec 24 2026: headline lists show news outlets only

# The headline lists of a threat read. articles_bluesky / articles_telegram are
# left alone: they hold only the accounts we chose, and pages label them.
HEADLINE_LISTS = ('top_scoring_articles', 'articles_en', 'articles_zh', 'articles_ko',
                  'articles_ur', 'articles_fa', 'articles_ja')


def _page_reply(read, limit=10):
    """A read for a page: headline lists without social posts. When most of the
    scored items were posts, the landing card's list would be empty, so it is
    filled from the country's own news list. The score is not touched."""
    out = news_only(read, HEADLINE_LISTS)
    top = list(out.get('top_scoring_articles') or [])
    seen = {a.get('url') for a in top if isinstance(a, dict)}
    for a in out.get('articles_en') or []:
        if len(top) >= limit:
            break
        if not isinstance(a, dict) or a.get('url') in seen:
            continue
        seen.add(a.get('url'))
        source = a.get('source')
        top.append({'title': a.get('title') or 'No title',
                    'source': (source.get('name') if isinstance(source, dict) else source) or 'Unknown',
                    'url': a.get('url', ''), 'publishedAt': a.get('publishedAt', ''),
                    'contribution': 0, 'severity': 0, 'source_weight': 0, 'time_decay': 0,
                    'deescalation': False})
    if top:
        out['top_scoring_articles'] = top
    return out

PI_BASE = 25.0
_pi_rx_cache = {}


def _pi_target_rx(target):
    """Words that mark an English article as about this target (accent-blind)."""
    if target not in _pi_rx_cache:
        cfg = TARGET_KEYWORDS.get(target, {}) or {}
        terms = list(cfg.get('keywords', []) or []) if isinstance(cfg, dict) else list(cfg or [])
        terms.append(str(target or '').replace('_', ' '))
        _pi_rx_cache[target] = pressure_index.terms_regex(terms)
    return _pi_rx_cache[target]


# Dec 24 2026: the page's article list. articles_en used to be the first 20
# English items of the whole unfiltered pile, so Afghanistan's list carried
# cricket and software pages while Tolo News and Khaama Press never fit in.
# Display only: the Pressure Index does not read this list.
_PLACE_NAMES = {
    'afghanistan': ('afghan', 'afghans', 'afghanistan'),
    'china': ('china', 'chinese', 'beijing', 'xi jinping', 'hong kong'),
    'india': ('india', 'indian', 'new delhi', 'modi'),
    'japan': ('japan', 'japanese', 'tokyo'),
    'north_korea': ('north korea', 'north korean', 'pyongyang', 'dprk', 'kim jong un'),
    'pakistan': ('pakistan', 'pakistani', 'islamabad', 'karachi', 'balochistan'),
    'south_korea': ('south korea', 'south korean', 'korea', 'korean', 'seoul'),
    'taiwan': ('taiwan', 'taiwanese', 'taipei'),
    'vietnam': ('vietnam', 'vietnamese', 'hanoi', 'ho chi minh city', 'hcmc'),
    'philippines': ('philippines', 'philippine', 'filipino', 'manila'),
    'australia': ('australia', 'australian', 'australians', 'canberra', 'aukus'),
}
_HOME_PRESS = {
    'afghanistan': ('Tolo News', 'Khaama Press', 'Pajhwok Afghan News', 'Ariana News',
                    'ReliefWeb Afghanistan', 'Afghanistan Analysts Network'),
    'pakistan': ('Dawn', 'Geo News', 'The News International', 'Express Tribune', 'SATP Pakistan'),
    'australia': ('RNZ Pacific',),
}


def _article_when(article):
    """The article's date as an aware datetime, or None if it has none we can read."""
    raw = str(article.get('publishedAt') or article.get('published') or '').strip()
    if not raw:
        return None
    try:
        when = datetime.fromisoformat(raw.replace('Z', '+00:00'))
    except ValueError:
        try:
            from email.utils import parsedate_to_datetime
            when = parsedate_to_datetime(raw)
        except Exception:
            return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def _articles_for_page(articles, target, days=7, lang='en', limit=20):
    """The on-topic articles in one language, newest first, for the country page."""
    names = _PLACE_NAMES.get(target, ()) + (str(target or '').replace('_', ' '),)
    rx = pressure_index.terms_regex(names + tuple(TARGET_KEYWORDS.get(target, {}).get('keywords', [])))
    press = _HOME_PRESS.get(target, ())
    # Dec 26 2026: items from fetch_direct_rss carry no 'language', so VnExpress was
    # counted in Vietnam's score but never listed. page_language fixes that.
    pool = [a for a in news_items(list(articles or []))
            if isinstance(a, dict) and (a.get('language') or a.get('page_language')) == lang]
    kept, _, _ = pressure_index.relevant_articles(
        pool, rx, keep=lambda a: isinstance(a.get('source'), dict) and a['source'].get('name') in press)
    floor = datetime.now(timezone.utc) - timedelta(days=max(int(days or 7), 1) + 1)
    oldest = datetime.min.replace(tzinfo=timezone.utc)
    dated = [(_article_when(a), a) for a in kept]
    dated = [(w, a) for w, a in dated if w is None or w >= floor]
    dated.sort(key=lambda pair: pair[0] or oldest, reverse=True)
    return [a for _, a in dated][:limit]


def calculate_threat_probability(articles, days=7, target=None):
    """
    Score articles against escalation keywords with time decay and source weighting.
    Returns probability (0-100), momentum, and breakdown.

    Dec 23 2026: counting and scale come from the shared pressure_index.py
    (only articles about the country, each once; base 25 + weighted*0.8, the
    same scale as the Middle East and Europe; points bend toward 95). The
    caller adds the country baseline and the boosts inside the same curve.
    """
    articles_offered = len(articles or [])
    off_topic_dropped = repeats_dropped = 0
    if target:
        articles, off_topic_dropped, repeats_dropped = pressure_index.relevant_articles(
            articles, _pi_target_rx(target))
        if articles_offered:
            print(f"[{target}] Pressure Index: {len(articles)} of {articles_offered} articles counted "
                  f"({off_topic_dropped} off-topic, {repeats_dropped} repeats)")
    if not articles:
        return {'probability': pressure_index.finalize(PI_BASE), 'momentum': 'stable',
                'breakdown': {'raw_points': PI_BASE, 'weighted_score': 0,
                              'articles_offered': articles_offered,
                              'off_topic_dropped': off_topic_dropped,
                              'repeats_dropped': repeats_dropped},
                'top_contributors': []}

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)

    # Deduplicate articles by URL before scoring to prevent same article
    # matching multiple keywords and inflating weighted_score
    seen_urls_score = set()
    deduped_articles = []
    for a in articles:
        url = (a.get('url', '') or a.get('link', '') or '').split('?')[0].rstrip('/')
        if url and url in seen_urls_score:
            continue
        if url:
            seen_urls_score.add(url)
        deduped_articles.append(a)
    articles = deduped_articles

    scored_articles = []
    deescalation_keywords = [
        'ceasefire', 'peace talks', 'negotiations', 'diplomacy', 'de-escalation',
        'withdraw', 'pullback', 'summit', 'agreement', 'deal', 'truce',
        'diplomatic solution', 'talks resume', 'dialogue',
    ]

    for article in articles:
        title = (article.get('title', '') or '').lower()
        description = (article.get('description', '') or '').lower()
        content = (article.get('content', '') or '').lower()
        text = f"{title} {description} {content}"

        # Time decay
        pub_str = article.get('publishedAt', '')
        try:
            if pub_str:
                pub_date = parse_pub_date(pub_str)
                if pub_date is None:
                    raise ValueError("unparseable date")
                if pub_date.tzinfo is None:
                    pub_date = pub_date.replace(tzinfo=timezone.utc)
                age_hours = (now - pub_date).total_seconds() / 3600
                if age_hours <= 24:
                    time_decay = 1.0
                elif age_hours <= 48:
                    time_decay = 0.8
                elif age_hours <= 72:
                    time_decay = 0.6
                else:
                    time_decay = max(0.2, 1.0 - (age_hours / (days * 24)) * 0.8)
            else:
                time_decay = 0.5
        except Exception:
            time_decay = 0.5

        # Escalation scoring
        matched_keywords = [kw for kw in ESCALATION_KEYWORDS if kw in text]
        severity = len(matched_keywords)
        pressure_bonus, pressure_labels = detect_expanded_pressure_signals(text)
        severity = min(severity + pressure_bonus, 10.0)

        # De-escalation penalty
        deesc_matches = [kw for kw in deescalation_keywords if kw in text]
        if deesc_matches:
            severity = max(0, severity - len(deesc_matches) * 2)

        if severity == 0:
            continue

        source_name = article.get('source', {}).get('name', 'Unknown') if isinstance(
            article.get('source'), dict) else str(article.get('source', 'Unknown'))
        # v1.1.0 — Honor per-article weight override from fetch_direct_rss.
        # Previously ignored, meaning Dawn (weight=0.95) was scored at 0.5 anyway.
        override = article.get('source_weight_override')
        if isinstance(override, (int, float)) and 0 < override <= 1.0:
            source_weight = float(override)
        else:
            source_weight = get_source_weight(source_name)
        source_weight = _calibrated_source_weight(source_name, source_weight)

        contribution = severity * source_weight * time_decay
        scored_articles.append({
            'article': article,
            'severity': severity,
            'source_weight': source_weight,
            'time_decay': time_decay,
            'contribution': contribution,
            'source': source_name,
            'pressure_signals': pressure_labels,
            'is_social_source': _is_social_source(source_name),
            'deescalation': len(deesc_matches) > 0,
        })

    if not scored_articles:
        return {'probability': pressure_index.finalize(PI_BASE), 'momentum': 'stable', 'breakdown': {
            'weighted_score': 0, 'recent_articles_48h': 0, 'older_articles': 0,
            'deescalation_count': 0, 'raw_points': PI_BASE,
            'articles_offered': articles_offered, 'off_topic_dropped': off_topic_dropped,
            'repeats_dropped': repeats_dropped,
        }, 'top_contributors': []}

    weighted_score = sum(s['contribution'] for s in scored_articles)
    def _article_age_hours(s):
        pd = parse_pub_date(s['article'].get('publishedAt', '') or '')
        if pd is None:
            return 999
        if pd.tzinfo is None:
            pd = pd.replace(tzinfo=timezone.utc)
        return (now - pd).total_seconds() / 3600

    recent_count = sum(1 for s in scored_articles if _article_age_hours(s) <= 48)

    deesc_count = sum(1 for s in scored_articles if s['deescalation'])
    older_count = len(scored_articles) - recent_count
    unique_sources = len(set(s['source'] for s in scored_articles))
    social_signal_count = sum(1 for s in scored_articles if s.get('is_social_source'))
    non_social_signal_count = len(scored_articles) - social_signal_count
    pressure_signal_count = sum(1 for s in scored_articles if s.get('pressure_signals'))
    source_diversity_bonus = min(5.0, max(0, unique_sources - 3) * 0.4)
    social_corroboration_bonus = 0.0
    if social_signal_count and non_social_signal_count >= 2:
        social_corroboration_bonus = min(4.0, social_signal_count * 0.35)
    weighted_score += source_diversity_bonus + social_corroboration_bonus

    # Dec 23 2026 (shared Pressure Index): base 25 + weighted*0.8, bent toward 95.
    raw_points = PI_BASE + weighted_score * 0.8
    probability = pressure_index.finalize(raw_points)

    # Momentum
    if recent_count > older_count * 1.5:
        momentum = 'increasing'
    elif older_count > recent_count * 1.5:
        momentum = 'decreasing'
    else:
        momentum = 'stable'

    top_contributors = sorted(scored_articles, key=lambda x: x['contribution'], reverse=True)[:10]

    return {
        'probability': probability,
        'momentum': momentum,
        'breakdown': {
            'raw_points': round(raw_points, 1),
            'articles_offered': articles_offered,
            'off_topic_dropped': off_topic_dropped,
            'repeats_dropped': repeats_dropped,
            'weighted_score': round(weighted_score, 2),
            'source_diversity_bonus': round(source_diversity_bonus, 2),
            'social_corroboration_bonus': round(social_corroboration_bonus, 2),
            'unique_sources': unique_sources,
            'social_signal_count': social_signal_count,
            'non_social_signal_count': non_social_signal_count,
            'pressure_signal_count': pressure_signal_count,
            'recent_articles_48h': recent_count,
            'older_articles': older_count,
            'deescalation_count': deesc_count,
        },
        'top_contributors': [
            {
                'source': c['source'],
                'article': c['article'],
                'contribution': round(c['contribution'], 2),
                'severity': c['severity'],
                'pressure_signals': c.get('pressure_signals', []),
                'is_social_source': c.get('is_social_source', False),
                'source_weight': c['source_weight'],
                'time_decay': round(c['time_decay'], 2),
                'deescalation': c['deescalation'],
            } for c in top_contributors
        ]
    }


# ========================================
# FLIGHT DISRUPTION SCANNER
# ========================================

def scan_asian_flight_disruptions(articles):
    """Scan articles for Asia-Pacific flight disruption signals."""
    disruptions = []
    flight_keywords = [
        'flight cancelled', 'flights cancelled', 'flights suspended',
        'airspace closed', 'airport closed', 'no fly zone',
        'airline suspend', 'flights grounded', 'aviation warning',
        'taiwan strait closed', 'korean airspace', 'japan airspace',
    ]
    seen = set()
    for article in articles:
        title = (article.get('title', '') or '').lower()
        desc = (article.get('description', '') or '').lower()
        text = f"{title} {desc}"
        if any(kw in text for kw in flight_keywords):
            url = article.get('url', '')
            if url not in seen:
                seen.add(url)
                disruptions.append({
                    'title': article.get('title', ''),
                    'source': article.get('source', {}).get('name', 'Unknown') if isinstance(
                        article.get('source'), dict) else str(article.get('source', '')),
                    'url': url,
                    'publishedAt': article.get('publishedAt', ''),
                })
    return disruptions[:20]


# ========================================
# NOTAM SCANNING — FAA API
# ========================================



# ========================================
# MAIN THREAT SCAN
# ========================================

def _run_threat_scan(target, days=7):
    """
    Run a full threat scan for a target. Returns the complete response dict.
    Used by both the API endpoint and the background refresh thread.
    """
    query = ' OR '.join(TARGET_KEYWORDS[target]['keywords'][:8])

    # English
    articles_en = fetch_newsapi_articles(query, days)
    articles_gdelt_en = fetch_gdelt_articles(query, days, 'eng')

    # Language-specific GDELT
    articles_gdelt_zh = []
    articles_gdelt_ko = []
    articles_gdelt_ur = []
    articles_gdelt_fa = []
    articles_gdelt_ja = []
    articles_gdelt_vi = []

    if target in ('china', 'taiwan'):
        time.sleep(0.5)
        articles_gdelt_zh = fetch_gdelt_articles(query, days, 'zho')
    if target in ('south_korea', 'north_korea'):
        time.sleep(0.5)
        articles_gdelt_ko = fetch_gdelt_articles(query, days, 'kor')
    if target in ('pakistan', 'afghanistan'):
        time.sleep(0.5)
        articles_gdelt_ur = fetch_gdelt_articles(query, days, 'urd')
        time.sleep(0.5)
        articles_gdelt_fa = fetch_gdelt_articles(query, days, 'prs')
    if target == 'japan':
        time.sleep(0.5)
        articles_gdelt_ja = fetch_gdelt_articles(query, days, 'jpn')
    if target == 'vietnam':
        time.sleep(0.5)
        articles_gdelt_vi = fetch_gdelt_articles(query, days, 'vie')

    # -- Brave Search fallback: fires only when GDELT + NewsAPI came back thin --
    # (GDELT soft-blocked/rate-limited or NewsAPI quota exhausted). Backend-wide:
    # benefits every target, not just Vietnam. Key lives in BRAVE_API_KEY env var.
    articles_brave = []
    _primary_count = len(articles_en) + len(articles_gdelt_en)
    if _primary_count < 10:
        print(f"[Asia Brave] Primary thin ({_primary_count} articles) - firing Brave fallback")
        try:
            articles_brave = fetch_brave_articles(query, days)
        except Exception as e:
            print(f"[Asia Brave] fallback error: {str(e)[:100]}")
            articles_brave = []

    # Reddit
    articles_reddit = fetch_social_lane(
        target,
        TARGET_KEYWORDS[target]['reddit_keywords'],
        days
    )

    # Target-specific RSS
    rss_articles = []

    if target == 'taiwan':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Taiwan strait OR PLA OR China military taiwan OR blockade',
                'Taiwan News'))
        except Exception as e:
            print(f"Taiwan RSS error: {e}")
        try:
            rss_articles.extend(fetch_google_news_rss(
                '台灣海峽 OR 解放軍 OR 台海', 'Taiwan News (ZH)', lang='zh', gl='TW'))
        except Exception as e:
            print(f"Taiwan ZH RSS error: {e}")

    if target == 'vietnam':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Vietnam South China Sea OR Vanguard Bank OR Vietnam coast guard OR Spratly when:7d',
                'Vietnam News'))
        except Exception as e:
            print(f"Vietnam RSS error: {e}")
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Biển Đông OR Trường Sa OR Hoàng Sa when:7d',
                'Vietnam News (VI)', lang='vi', gl='VN'))
        except Exception as e:
            print(f"Vietnam VI RSS error: {e}")
        # VnExpress International - Vietnam's largest online paper (EN edition)
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://e.vnexpress.net/rss/news.rss',
                'VnExpress', weight=0.85, page_language='en'))
        except Exception as e:
            print(f"VnExpress RSS error: {e}")
        # Tuoi Tre News - major daily (EN edition)
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:tuoitrenews.vn+when:7d&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed 404
                'Tuoi Tre News', weight=0.8, page_language='en'))
        except Exception as e:
            print(f"Tuoi Tre RSS error: {e}")

    if target == 'philippines':
        try:
            rss_articles.extend(fetch_google_news_rss(
                '"West Philippine Sea" OR Ayungin OR Scarborough OR "China Coast Guard" Philippines',
                'Philippines News', lang='en', gl='PH'))
        except Exception as e:
            print(f"Philippines RSS error: {e}")
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://globalnation.inquirer.net/feed',
                'Inquirer Global Nation', weight=0.85))
        except Exception as e:
            print(f"Inquirer RSS error: {e}")

    if target == 'north_korea':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'North Korea missile OR DPRK launch OR Kim Jong Un military',
                'North Korea News'))
        except Exception as e:
            print(f"North Korea RSS error: {e}")
        try:
            rss_articles.extend(fetch_google_news_rss(
                '북한 미사일 OR 김정은', 'North Korea News (KO)', lang='ko', gl='KR'))
        except Exception as e:
            print(f"North Korea KO RSS error: {e}")
        # v1.1.0 — DPRK premium sources
        # NK News — DPRK specialist (semi-paywalled but RSS headlines free)
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://www.nknews.org/feed/',
                'NK News', weight=0.95))
        except Exception as e:
            print(f"NK News RSS error: {e}")
        # Daily NK — ground-level DPRK reporting from defector networks
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://www.dailynk.com/english/feed/',
                'Daily NK', weight=0.9))
        except Exception as e:
            print(f"Daily NK RSS error: {e}")
        # 38 North — Stimson Center DPRK analysis
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://www.38north.org/feed/',
                '38 North', weight=0.95))
        except Exception as e:
            print(f"38 North RSS error: {e}")
        # Yonhap News (English) — South Korea wire service with DPRK desk
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:en.yna.co.kr+north+korea&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed 404
                'Yonhap News', weight=1.0))
        except Exception as e:
            print(f"Yonhap RSS error: {e}")
        # KBS World English — South Korean public broadcaster NK desk
        try:
            rss_articles.extend(fetch_direct_rss(
                'http://world.kbs.co.kr/rss/rss_news.htm?lang=e&id=Po',
                'KBS World', weight=0.85))
        except Exception as e:
            print(f"KBS World RSS error: {e}")

    if target == 'china':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'China military OR PLA OR south china sea OR taiwan strait',
                'China News'))
        except Exception as e:
            print(f"China RSS error: {e}")

    if target == 'pakistan':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Pakistan military OR Pakistan strikes Afghanistan OR Pakistan army operation OR TTP attack',
                'Pakistan News'))
        except Exception as e:
            print(f"Pakistan RSS error: {e}")
        # Dawn — Pakistan's leading English newspaper
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:dawn.com&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed 403
                'Dawn', weight=0.95))
        except Exception as e:
            print(f"Dawn RSS error: {e}")
        # Geo News — major Pakistani broadcaster
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:geo.tv&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed malformed XML
                'Geo News', weight=0.85))
        except Exception as e:
            print(f"Geo News RSS error: {e}")
        # The News International — solid on military/security
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:thenews.com.pk&hl=en&gl=US&ceid=US:en',  # Dec 21 2026: feed frozen + 403
                'The News International', weight=0.85))
        except Exception as e:
            print(f"The News RSS error: {e}")
        # RFE/RL Gandhara — Pakistan/Afghan borderlands specialist
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:gandhara.rferl.org&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed returned an empty body
                'RFE/RL Gandhara (PK)', weight=0.95))
        except Exception as e:
            print(f"Gandhara PK RSS error: {e}")
        # SATP — South Asia Terrorism Portal incident reports
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:satp.org&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed 403
                'SATP Pakistan', weight=0.9))
        except Exception as e:
            print(f"SATP RSS error: {e}")
        # v1.1.0 — Additional Pakistan premium sources
        # Express Tribune — English daily, strong on Afghan/TTP desk
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://tribune.com.pk/feed/home',
                'Express Tribune', weight=0.85))
        except Exception as e:
            print(f"Express Tribune RSS error: {e}")
        # Al Jazeera Pakistan/Afghanistan coverage
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Pakistan Afghanistan TTP site:aljazeera.com',
                'Al Jazeera PK'))
        except Exception as e:
            print(f"Al Jazeera PK RSS error: {e}")

    if target == 'afghanistan':
        # Google News — English operational reporting
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Afghanistan Taliban attack OR Pakistan strikes Afghanistan OR ISIS-K Kabul OR Afghan border',
                'Afghanistan News'))
        except Exception as e:
            print(f"Afghanistan RSS error: {e}")
        # Tolo News — Afghan broadcaster
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:tolonews.com&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed 403
                'Tolo News', weight=0.9))
        except Exception as e:
            print(f"Tolo News RSS error: {e}")
        # Khaama Press — Afghan news agency
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:khaama.com&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed bot challenge (202)
                'Khaama Press', weight=0.9))
        except Exception as e:
            print(f"Khaama Press RSS error: {e}")
        # Pajhwok Afghan News — gold standard ground-level Afghan reporting
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:pajhwok.com&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed 410 Gone
                'Pajhwok Afghan News', weight=0.9))
        except Exception as e:
            print(f"Pajhwok RSS error: {e}")
        # Ariana News — Afghan broadcaster
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:ariananews.af&hl=en&gl=US&ceid=US:en',
                'Ariana News', weight=0.85))
        except Exception as e:
            print(f"Ariana News RSS error: {e}")
        # RFE/RL Gandhara — Afghan/Pak borderlands specialist
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:gandhara.rferl.org&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed returned an empty body
                'RFE/RL Gandhara', weight=0.95))
        except Exception as e:
            print(f"Gandhara RSS error: {e}")
        # ReliefWeb — UN/NGO humanitarian + security incidents
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:reliefweb.int+afghanistan&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed bot challenge (202); ReliefWeb API planned under O8
                'ReliefWeb Afghanistan', weight=0.85))
        except Exception as e:
            print(f"ReliefWeb RSS error: {e}")
        # Afghanistan Analysts Network — deep analytical reporting
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://news.google.com/rss/search?q=site:afghanistan-analysts.org&hl=en&gl=US&ceid=US:en',   # census Nov 5: own feed bot challenge (202)
                'Afghanistan Analysts Network', weight=0.95))
        except Exception as e:
            print(f"AAN RSS error: {e}")
        # Dawn — targeted Google News query for Pak-Afghan border stories only
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Pakistan Afghanistan border OR Durand line OR Pakistan airstrike Afghanistan OR TTP Afghanistan',
                'Dawn (AF)'))
        except Exception as e:
            print(f"Dawn AF RSS error: {e}")

    if target == 'india':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'India military OR India China border OR India Pakistan OR Kashmir',
                'India News'))
        except Exception as e:
            print(f"India RSS error: {e}")

    if target == 'japan':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'Japan JSDF OR Japan military OR Japan North Korea OR Senkaku',
                'Japan News'))
        except Exception as e:
            print(f"Japan RSS error: {e}")
        try:
            rss_articles.extend(fetch_google_news_rss(
                '自衛隊 OR 北朝鮮 ミサイル OR 尖閣', 'Japan News (JA)', lang='ja', gl='JP'))
        except Exception as e:
            print(f"Japan JA RSS error: {e}")

    if target == 'south_korea':
        try:
            rss_articles.extend(fetch_google_news_rss(
                'South Korea military OR Korea DPRK OR inter-Korean',
                'South Korea News'))
            # Dec 24 2026: markets and trade, the page's main thread
            rss_articles.extend(fetch_google_news_rss(
                'KOSPI OR "South Korea" tariff OR "SK hynix" when:7d',
                'South Korea Markets'))
        except Exception as e:
            print(f"South Korea RSS error: {e}")

    # Dec 24 2026: one query per pressure (China and defence; islands and migration; trade and mines)
    if target == 'australia':
        for _q, _label in (
                ('Australia China navy OR AUKUS OR "Pine Gap" OR defence', 'Australia News'),
                ('Australia "Solomon Islands" OR Nauru OR Naoero OR Pacific OR "asylum seekers"', 'Australia Pacific News'),
                ('Australia tariff OR "iron ore" OR LNG OR "rare earths"', 'Australia Trade News')):
            try:
                rss_articles.extend(fetch_google_news_rss(_q + ' when:7d', _label, lang='en', gl='AU'))
            except Exception as e:
                print(f"Australia RSS error: {e}")
        try:
            rss_articles.extend(fetch_direct_rss(
                'https://www.rnz.co.nz/rss/pacific.xml', 'RNZ Pacific', weight=0.85))
        except Exception as e:
            print(f"RNZ Pacific RSS error: {e}")

    # Telegram — uses shared in-memory cache to avoid fetching 8x per refresh cycle
    telegram_articles = []
    if TELEGRAM_AVAILABLE:
        try:
            now = datetime.now(timezone.utc)
            # v1.1.1 — Force fetch on first-ever call (fetched_at is None).
            # Previously the 9999 sentinel was less than the 4h TTL, so we
            # stayed on an empty cache forever until a later restart.
            first_time_fetch = _telegram_cache['fetched_at'] is None
            cache_age_secs = (
                (now - _telegram_cache['fetched_at']).total_seconds()
                if _telegram_cache['fetched_at'] else 9999
            )
            # v1.1.0 — CRITICAL FIX: Do NOT force re-fetch when messages list is empty.
            # Previously `if ... or not _telegram_cache['messages']` meant every scan
            # after a flood-waited fetch would hammer Telegram again, creating a
            # doom loop of 13/18 channels getting rate-limited on every request.
            # Now we respect the TTL regardless of result size — empty is a valid
            # cache state that means "we tried recently and got nothing useful."
            if first_time_fetch or cache_age_secs > _telegram_cache['ttl_seconds']:
                print(f"[Telegram Cache] Fetching fresh (last fetch: {int(cache_age_secs)}s ago)")
                try:
                    from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        future = executor.submit(fetch_asia_telegram_signals,
                            max(days * 24, 168), True)
                        _telegram_cache['messages'] = future.result(timeout=60)
                except Exception:
                    print("[Telegram Cache] Fetch timed out or failed — using empty cache")
                    _telegram_cache['messages'] = []
                _telegram_cache['fetched_at'] = now
            else:
                print(f"[Telegram Cache] Using cached messages ({int(cache_age_secs)}s old, {len(_telegram_cache['messages'])} msgs)")

            telegram_msgs = _telegram_cache['messages']
            if telegram_msgs:
                target_kws = [kw.lower() for kw in TARGET_KEYWORDS.get(target, {}).get('keywords', [])]
                target_name = target.replace('_', ' ').lower()
                for msg in telegram_msgs:
                    msg_text = (msg.get('title', '') or '').lower()
                    if target_name in msg_text or any(kw in msg_text for kw in target_kws[:15]):
                        telegram_articles.append({
                            'title': msg.get('title', '')[:200],
                            'description': msg.get('title', '')[:500],
                            'url': msg.get('url', ''),
                            'publishedAt': msg.get('published', ''),
                            'source': {'name': msg.get('source', 'Telegram')},
                            'content': msg.get('title', '')[:500],
                            'language': 'multi',
                        })
        except Exception as e:
            print(f"[Asia Scan] Telegram error: {str(e)[:100]}")

    # v1.1.0 (April 2026) — Bluesky signals (replaces gap from flood-waited Telegram)
    # v1.1.1 — NO nested ThreadPoolExecutor here. When the endpoint's 25s timeout
    # detaches this scan into background, nested executors fail with
    # "cannot schedule new futures after interpreter shutdown". Bluesky already
    # has per-request timeouts (8s each × ~5 handles = ~40s max), and the scan
    # thread can tolerate that without nested async wrapping.
    bluesky_articles = []
    if BLUESKY_AVAILABLE:
        try:
            raw_bsky = fetch_bluesky_for_target(target, days, max_posts_per_account=20)
            # Relevance gate: global ['*'] accounts (WarTranslated, State Dept, Trump)
            # post across ALL theatres. Keep only posts that actually mention THIS
            # target, so a Crimea explosion never scores as a Vietnam signal. Mirrors
            # the Telegram keyword filter, which already does this.
            _bsky_kws = [k.lower() for k in TARGET_KEYWORDS.get(target, {}).get('keywords', [])][:15]
            _bsky_name = target.replace('_', ' ').lower()
            bluesky_articles = []
            for a in raw_bsky:
                _txt = (a.get('title', '') + ' ' + a.get('description', '')).lower()
                if _bsky_name in _txt or any(k in _txt for k in _bsky_kws):
                    bluesky_articles.append(a)
            print(f"[{target}] Bluesky: {len(bluesky_articles)}/{len(raw_bsky)} posts on-target")
        except Exception as e:
            print(f"[{target}] Bluesky error: {str(e)[:100]}")
            bluesky_articles = []

    all_articles = (
        articles_en + articles_gdelt_en +
        articles_gdelt_zh + articles_gdelt_ko +
        articles_gdelt_ur + articles_gdelt_fa + articles_gdelt_ja +
        articles_gdelt_vi + articles_brave +
        articles_reddit + rss_articles + telegram_articles +
        bluesky_articles
    )

    # Deduplicate by URL — prevents same article scoring multiple times
    seen_urls = set()
    deduped = []
    for a in all_articles:
        url = a.get('url', '') or a.get('link', '')
        # Normalize Google News redirect URLs by their core content
        if 'news.google.com/rss/articles/' in url:
            url = url.split('?')[0]  # strip query params
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(a)
        elif not url:
            deduped.append(a)  # keep articles with no URL rather than drop
    all_articles = deduped

    # Filter soft/cultural noise from community subreddits
    # These subreddits carry country-name articles with zero security signal
    NOISE_SUBREDDITS = {
        'r/afghanistan', 'r/india', 'r/pakistan', 'r/china',
        'r/japan', 'r/korea', 'r/taiwan',
    }
    SECURITY_KEYWORDS_QUICK = {
        'attack', 'strike', 'bomb', 'blast', 'kill', 'dead', 'casualt',
        'military', 'troops', 'missile', 'drone', 'armed', 'conflict',
        'terror', 'militant', 'insurgent', 'war', 'clash', 'skirmish',
        'border', 'arrest', 'detain', 'sanction', 'nuclear', 'weapon',
        'explosion', 'shoot', 'fire', 'troops', 'soldier', 'forces',
    }
    filtered = []
    noise_count = 0
    for a in all_articles:
        src = a.get('source', {})
        src_name = (src.get('name', '') if isinstance(src, dict) else str(src)).lower()
        if src_name in NOISE_SUBREDDITS:
            # Only keep if title/description contains a security keyword
            text = (
                (a.get('title', '') or '') + ' ' +
                (a.get('description', '') or '')
            ).lower()
            if any(kw in text for kw in SECURITY_KEYWORDS_QUICK):
                filtered.append(a)
            else:
                noise_count += 1
        else:
            filtered.append(a)
    if noise_count > 0:
        print(f"[Asia Scan] Filtered {noise_count} soft/cultural noise articles for {target}")
    all_articles = filtered

    # Score
    scoring_result = calculate_threat_probability(all_articles, days, target)
    baseline_adjustment = TARGET_BASELINES.get(target, {}).get('base_adjustment', 0)
    momentum = scoring_result['momentum']
    breakdown = scoring_result['breakdown']

    # ── Rhetoric boost ──
    rhetoric_level = _get_rhetoric_level(target)
    rhetoric_boost = RHETORIC_BOOST_TABLE.get(rhetoric_level, 0)
    if rhetoric_boost > 0:
        print(f"[{target}] Rhetoric boost: +{rhetoric_boost} (L{rhetoric_level})")

    # ── Military posture boost ──
    mil_posture, military_boost = _get_military_level(target)
    if military_boost > 0:
        print(f"[{target}] Military boost: +{military_boost} ({mil_posture})")

    # Dec 23 2026 (shared Pressure Index): baseline and boosts join the raw
    # points before the one bend toward 95 (they used to stack on top, to 99).
    raw_points = float(breakdown.get('raw_points', PI_BASE)) + baseline_adjustment
    probability = pressure_index.finalize(
        raw_points, {'rhetoric': rhetoric_boost, 'military': military_boost})
    breakdown['raw_points'] = round(raw_points + rhetoric_boost + military_boost, 1)

    # Timeline
    if probability < 30:
        timeline = "180+ Days (Low priority)"
    elif probability < 50:
        timeline = "91-180 Days"
    elif probability < 70:
        timeline = "31-90 Days"
    else:
        timeline = "0-30 Days (Elevated threat)"

    if momentum == 'increasing' and probability > 50:
        timeline = "0-30 Days (Elevated threat)"

    # Confidence
    unique_sources = len(set(
        a.get('source', {}).get('name', 'Unknown') if isinstance(a.get('source'), dict)
        else str(a.get('source', 'Unknown'))
        for a in all_articles
    ))
    if len(all_articles) >= 20 and unique_sources >= 8:
        confidence = "High"
    elif len(all_articles) >= 10 and unique_sources >= 5:
        confidence = "Medium"
    else:
        confidence = "Low"

    # Top articles
    news = news_items(all_articles)
    top_articles = []
    for contributor in scoring_result.get('top_contributors', []):
        # Dec 24 2026: the story that was scored. This used to look the story up by
        # its source and take the first match, so ten stories from one feed all
        # became the same headline and a card could show only two.
        article = contributor['article']
        top_articles.append({
            'title': article.get('title', 'No title'),
            'source': contributor['source'],
            'url': article.get('url', ''),
            'publishedAt': article.get('publishedAt', ''),
            'contribution': contributor['contribution'],
            'severity': contributor['severity'],
            'source_weight': contributor['source_weight'],
            'time_decay': contributor['time_decay'],
            'deescalation': contributor['deescalation'],
        })

    # Flight disruptions
    flight_disruptions = []
    try:
        flight_disruptions = scan_asian_flight_disruptions(all_articles)
    except Exception as e:
        print(f"Flight disruption scan error: {e}")

    result = {
        'success': True,
        'target': target,
        'region': 'asia',
        'probability': probability,
        'timeline': timeline,
        'confidence': confidence,
        'momentum': momentum,
        'total_articles': len(all_articles),
        'recent_articles_48h': breakdown.get('recent_articles_48h', 0),
        'older_articles': breakdown.get('older_articles', 0),
        'deescalation_count': breakdown.get('deescalation_count', 0),
        'scoring_breakdown': breakdown,
        'top_scoring_articles': top_articles,
        'escalation_keywords': ESCALATION_KEYWORDS,
        'target_keywords': TARGET_KEYWORDS[target]['keywords'],
        'flight_disruptions': flight_disruptions,
        'articles_en': _articles_for_page(all_articles, target, days),   # Dec 24 2026: on-topic, newest first
        'articles_zh': [a for a in news if a.get('language') == 'zh'][:20],
        'articles_ko': [a for a in news if a.get('language') == 'ko'][:20],
        'articles_ur': [a for a in news if a.get('language') == 'ur'][:20],
        'articles_fa': [a for a in news if a.get('language') == 'fa'][:20],
        'articles_ja': [a for a in news if a.get('language') == 'ja'][:20],
        'articles_reddit': [a for a in all_articles
                            if isinstance(a.get('source'), dict) and
                            a.get('source', {}).get('name', '').startswith('r/')][:20],
        'articles_bluesky': [a for a in all_articles
                             if isinstance(a.get('source'), dict) and
                             a.get('source', {}).get('name', '').startswith('Bluesky @')][:20],
        'articles_telegram': [a for a in all_articles
                              if isinstance(a.get('source'), dict) and
                              a.get('source', {}).get('name', '').startswith('Telegram @')][:20],
        'days_analyzed': days,
        'cached_at': datetime.now(timezone.utc).isoformat(),
        'version': f'{ASIA_BACKEND_VERSION}-asia',
    }

    # ============================================
    # v1.1.0 (April 2026) — CRITICAL: Self-caching inside the scan function.
    # Previously, the endpoint's 25s timeout would detach the scan via
    # executor.shutdown(wait=False) — which meant background scans NEVER wrote
    # their results to Redis. Countries like DPRK and Pakistan (multi-language
    # GDELT makes them slow) got stuck in "warming" forever because every scan
    # exceeded 25s and its result was thrown away. Now the scan writes to cache
    # as its FINAL step, regardless of whether the endpoint is still waiting.
    # Endpoint cache-write becomes defensive/idempotent — double-write is safe.
    # ============================================
    try:
        cache_set(f'threat_{target}_{days}d', result)
        save_threat_cache_redis(target, result, days)
        print(f"[{target}] ✓ Scan result self-cached (probability: {probability}%, {len(all_articles)} articles)")
    except Exception as cache_err:
        print(f"[{target}] ⚠️  Self-cache failed: {str(cache_err)[:100]}")

    return result






# ========================================
# API ENDPOINTS
# ========================================

@app.route('/', defaults={'path': ''}, methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def handle_options(path):
    """Respond to CORS preflight requests."""
    from flask import make_response
    r = make_response('', 204)
    r.headers['Access-Control-Allow-Origin'] = '*'
    r.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    r.headers['Access-Control-Allow-Methods'] = 'GET,OPTIONS'
    r.headers['Access-Control-Max-Age'] = '86400'
    return r

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,OPTIONS'
    return response

@app.errorhandler(500)
def internal_error(e):
    import traceback
    tb = traceback.format_exc()
    print(f"[500 ERROR] {tb}")
    response = jsonify({'error': 'Internal server error', 'detail': str(e)})
    response.status_code = 500
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,OPTIONS'
    return response

@app.errorhandler(Exception)
def unhandled_exception(e):
    import traceback
    tb = traceback.format_exc()
    print(f"[UNHANDLED EXCEPTION] {tb}")
    response = jsonify({'error': 'Unhandled exception', 'detail': str(e)})
    response.status_code = 500
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,OPTIONS'
    return response


@app.route('/api/asia/threat/<target>', methods=['GET'])
def api_asia_threat(target):
    """
    Main threat assessment endpoint for Asia-Pacific targets.
    Returns the stored read by default. Pass ?force=true to trigger a fresh OSINT scan.

    v1.8.0 (Dec 23 2026):
      - Page loads (no force) NEVER start a scan. With nothing stored, the
        reply is a pending_scan placeholder (probability null) -- the
        background refresh fills it, or the Scan OSINT button does.
      - The force gate is per country AND per window (7d / 24h / 48h / 30d).
        When a force is refused, the reply is the stored read for that
        window with force_refused: true, so the page can say so.
      - Every reply carries 'days'.
    """
    try:
        days = int(request.args.get('days', 7))

        if target not in TARGET_KEYWORDS:
            return jsonify({
                'success': False,
                'days': days,
                'probability': None,
                'error': f"Invalid target. Must be one of: {', '.join(TARGET_KEYWORDS.keys())}"
            }), 400

        force_requested = request.args.get('force', 'false').lower() == 'true'
        force = force_requested and _public_force_allowed(f"{request.path}/{days}d")
        force_refused = force_requested and not force

        cache_key = f'threat_{target}_{days}d'

        if not force:
            cached = cache_get(cache_key)
            if cached:
                cached = dict(cached)
                cached['cached'] = True
                cached['cache_source'] = 'memory'
                age = cache_age(cache_key)
                cached['cache_age_seconds'] = int(age) if age else 0
                cached['cache_age_human'] = f"{int(age / 60)}m ago" if age else 'unknown'
                cached['days'] = days
                cached['force_refused'] = force_refused
                return jsonify(_page_reply(cached))

            stored = load_threat_cache_redis(target, days)
            if isinstance(stored, dict) and stored:
                # Serve the stored read even when it is past 12h -- the card
                # shows its date. Warm memory only when it is fresh.
                age = _age_seconds(stored.get('cached_at'))
                is_fresh = age is not None and age < THREAT_CACHE_TTL
                if is_fresh:
                    cache_set(cache_key, dict(stored))
                stored['cached'] = True
                stored['cache_source'] = 'redis'
                stored['cache_age_seconds'] = int(age) if age is not None else None
                stored['cache_age_human'] = 'from redis'
                stored['stale'] = not is_fresh
                stored['days'] = days
                stored['force_refused'] = force_refused
                return jsonify(_page_reply(stored))

            # Nothing stored anywhere. A page load must not start a scan.
            return jsonify({
                'success': True,
                'target': target,
                'days': days,
                'force_refused': force_refused,
                'probability': None,
                'momentum': 'unknown',
                'timeline': 'Awaiting first scan',
                'confidence': 'No data',
                'total_articles': 0,
                'cached': False,
                'pending_scan': True,
                'cached_at': None,
                'cache_age_seconds': None,
                'cache_age_human': 'no cache yet',
                'message': ('A fresh scan for this window ran in the last 15 minutes; nothing is stored yet.'
                            if force_refused else
                            'No stored read yet. Click Scan OSINT, or wait for the background refresh.'),
            }), 200

        if not check_rate_limit():
            return jsonify({
                'success': False,
                'target': target,
                'days': days,
                'error': 'Daily limit reached. Try again later.',
                'message': 'Daily scan limit reached. Try again later.',
                'probability': None,
                'timeline': 'Rate limited',
                'confidence': 'Low',
                'rate_limited': True
            }), 200

        # Run scan with hard 25s timeout — safely under Render's 30s request limit.
        # If scan takes longer, kick it off in background and return cached/placeholder.
        from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(_run_threat_scan, target, days)
        try:
            response_data = future.result(timeout=25)
            response_data['cached'] = False
            response_data['cache_age_seconds'] = 0
            response_data['cache_age_human'] = 'fresh scan'
            response_data['days'] = days
            cache_set(cache_key, response_data)
            save_threat_cache_redis(target, response_data, days)
            executor.shutdown(wait=False)
            return jsonify(_page_reply(response_data))
        except FuturesTimeout:
            print(f"[{target}] Scan >25s — returning cached, scan continues in background")
            executor.shutdown(wait=False)
            cached = cache_get(cache_key) or load_threat_cache_redis(target, days)
            if isinstance(cached, dict) and cached:
                cached = dict(cached)
                cached['from_cache'] = True
                cached['scan_in_progress'] = True
                cached['days'] = days
                cached['message'] = 'Fresh scan in progress — refresh in 60s for updated data'
                return jsonify(_page_reply(cached))
            return jsonify({
                'success': True,
                'target': target,
                'days': days,
                'probability': None,
                'timeline': 'Scan in progress',
                'confidence': 'Low',
                'scan_in_progress': True,
                'pending_scan': True,
                'warming': True,
                'message': 'Scan in progress — refresh in 60 seconds',
            }), 202

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'target': target,
            'days': request.args.get('days', 7),
            'error': str(e),
            'probability': None,
            'timeline': 'Unknown',
            'confidence': 'Low'
        }), 500


@app.route('/api/asia/dashboard', methods=['GET'])
def api_asia_dashboard():
    """
    Single batch endpoint — returns all country scores in one response.
    ALWAYS returns immediately from cache. Never runs live scans on this endpoint.
    Cache is populated by the background refresh thread (each country twice a day).
    Pass ?force=true ONLY via the individual /api/asia/threat/<target> endpoints.
    """
    try:
        days = int(request.args.get('days', 7))
        targets = list(TARGET_KEYWORDS.keys())

        dashboard = {
            'success': True,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'version': f'{ASIA_BACKEND_VERSION}-asia',
            'countries': {},
            'cache_cold': False
        }

        cold_count = 0

        for target in targets:
            cache_key = f'threat_{target}_{days}d'
            cached = cache_get(cache_key)

            if cached:
                dashboard['countries'][target] = {
                    'probability': cached.get('probability', 0),
                    'momentum': cached.get('momentum', 'stable'),
                    'timeline': cached.get('timeline', 'Unknown'),
                    'confidence': cached.get('confidence', 'Low'),
                    'total_articles': cached.get('total_articles', 0),
                    'flight_disruptions': len(cached.get('flight_disruptions', [])),
                    'cached': True,
                    'cached_at': cached.get('cached_at', None),
                    'cache_age_seconds': int(cache_age(cache_key) or 0)
                }
            else:
                # Try Redis fallback before giving up
                # v1.8.0: show the stored read even past 12h (with its date)
                # so a card never goes blank between refreshes.
                is_fresh, redis_cached = is_threat_cache_fresh_redis(target, days)
                if not redis_cached:
                    redis_cached = load_threat_cache_redis(target, days)
                if isinstance(redis_cached, dict) and redis_cached:
                    if is_fresh:
                        cache_set(cache_key, redis_cached)  # Warm in-memory from Redis
                    dashboard['countries'][target] = {
                        'probability': redis_cached.get('probability', 0),
                        'momentum': redis_cached.get('momentum', 'stable'),
                        'timeline': redis_cached.get('timeline', 'Unknown'),
                        'confidence': redis_cached.get('confidence', 'Low'),
                        'total_articles': redis_cached.get('total_articles', 0),
                        'flight_disruptions': len(redis_cached.get('flight_disruptions', [])),
                        'cached': True,
                        'cache_source': 'redis',
                        'cached_at': redis_cached.get('cached_at', None),
                        'stale': not is_fresh,
                        'cache_age_seconds': int(_age_seconds(redis_cached.get('cached_at')) or 0)
                    }
                else:
                    # Truly cold — return skeleton, background thread will populate
                    cold_count += 1
                    dashboard['countries'][target] = {
                        'probability': None,
                        'momentum': 'unknown',
                        'timeline': 'Awaiting first scan',
                        'confidence': 'None',
                        'total_articles': 0,
                        'flight_disruptions': 0,
                        'cached': False,
                        'warming': True
                    }

        dashboard['all_cached'] = cold_count == 0
        dashboard['cache_cold'] = cold_count > 0
        dashboard['cold_count'] = cold_count
        return jsonify(dashboard)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500






try:
    from travel_advisories import register_travel_advisories
    register_travel_advisories(app, '/api/asia/travel-advisories', TRAVEL_ADVISORY_TARGETS, _public_force_allowed)
except Exception as e:
    print(f"[Travel Advisories] not registered: {e}")


@app.route('/api/asia/cache-status', methods=['GET'])
def api_asia_cache_status():
    """See cache freshness for all endpoints."""
    status = {}
    targets = list(TARGET_KEYWORDS.keys())
    for target in targets:
        key = f'threat_{target}_7d'
        age = cache_age(key)
        status[target] = {
            'cached': age is not None,
            'age_minutes': int(age / 60) if age else None,
            'fresh': age is not None and age < CACHE_TTL,
        }
    return jsonify({
        'success': True,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'cache_ttl_hours': CACHE_TTL / 3600,
        'targets': status,
        'airspace': 'see /api/airspace/health',
        'flights': {'cached': cache_get('flights') is not None},
    })


@app.route('/rate-limit', methods=['GET'])
def rate_limit_status():
    return jsonify(get_rate_limit_info())


@app.route('/robots.txt')
def robots():
    return "User-agent: *\nDisallow: /api/\n", 200, {'Content-Type': 'text/plain'}


@app.route('/favicon.ico', methods=['GET', 'HEAD'])
def favicon():
    """v1.1.0 — Prevent 500 error spam from browser favicon requests."""
    return '', 204


@app.route('/', methods=['GET'])
def home():
    return jsonify({
        'status': 'Backend is running',
        'message': f'Asifah Analytics — Asia API v{ASIA_BACKEND_VERSION}',
        'version': ASIA_BACKEND_VERSION,
        'region': 'asia',
        'features': [
            'In-memory response caching (4-hour TTL)',
            'Background refresh thread (auto-refreshes all caches)',
            'Single dashboard endpoint (/api/asia/dashboard)',
            'Force fresh scan with ?force=true',
            'GDELT multilingual: English, Mandarin, Korean, Urdu, Dari, Japanese',
        ],
        'targets': list(TARGET_KEYWORDS.keys()),
        'endpoints': {
            '/api/asia/threat/<target>': 'Get threat assessment (cached, ?force=true for fresh)',
            '/api/asia/dashboard': 'Get all country scores in one call (cached)',
            '/api/asia/notams': 'Get Asia-Pacific NOTAMs (cached, ?force=true for fresh)',
            '/api/asia/flights': 'Get Asia-Pacific flight disruptions (cached)',
            '/api/asia/travel-advisories': 'Get State Dept travel advisories',
            '/api/asia/cache-status': 'See cache freshness for all endpoints',
            '/api/military/posture': 'Full military posture scan (all actors, ?force=true)',
            '/api/military/posture/<target>': 'Military posture for specific target',
            '/rate-limit': 'Get rate limit status',
            '/health': 'Health check',
        }
    })


# ========================================
# MILITARY POSTURE PROXY (v1.0.0 — April 2026)
# ========================================
# Asia backend doesn't scan military posture itself — that's ME's job.
# These endpoints proxy requests to ME backend, which has military_tracker.py
# installed and runs the periodic scans. Benefits:
#   - Single source of truth for military_tracker.py (lives on ME only)
#   - No duplicate scans across backends
#   - No memory pressure on Asia from military scanning
#   - Frontend code is identical regardless of region
# URL path preserved as /api/military/posture/<target> for Asia frontend compat
ME_BACKEND_URL = 'https://asifah-backend.onrender.com'
MILITARY_PROXY_TIMEOUT = 10  # seconds
MILITARY_PROXY_CACHE_TTL = 600  # cache ME responses locally for 10 min
_military_proxy_cache = {}  # {target: (timestamp, data)}


def _military_proxy_safe_default(error_msg=None):
    """Safe-default response when ME is unreachable — keeps frontend from breaking."""
    resp = {
        'alert_level': 'normal',
        'alert_label': 'Normal',
        'alert_color': 'green',
        'military_bonus': 0,
        'show_banner': False,
        'banner_text': '',
        'top_signals': [],
    }
    if error_msg:
        resp['_proxy_error'] = error_msg
    return resp


@app.route('/api/military/posture', methods=['GET', 'OPTIONS'])
def military_posture():
    """Proxy: forward full posture scan request to ME backend."""
    if request.method == 'OPTIONS':
        return '', 200
    try:
        days = int(request.args.get('days', 7))
        force = (request.args.get('force', 'false').lower() == 'true' and _public_force_allowed(request.path))
        me_url = f'{ME_BACKEND_URL}/api/military-posture?days={days}&refresh={force}'
        r = requests.get(me_url, timeout=30)  # longer timeout — full scan
        if r.status_code != 200:
            return jsonify({'error': f'ME backend returned {r.status_code}'}), r.status_code
        return jsonify(r.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/military/posture/<target>', methods=['GET', 'OPTIONS'])
def military_posture_target(target):
    """
    Proxy: forward per-target military posture requests to ME backend.
    Asia caches ME's response briefly to reduce cross-backend traffic.
    """
    if request.method == 'OPTIONS':
        return '', 200

    # Check local proxy cache
    now = time.time()
    cached = _military_proxy_cache.get(target)
    if cached and (now - cached[0] < MILITARY_PROXY_CACHE_TTL):
        resp = dict(cached[1])
        resp['_proxy_cache'] = True
        resp['_proxy_cache_age_s'] = int(now - cached[0])
        return jsonify(resp)

    # Fetch from ME backend
    try:
        me_url = f'{ME_BACKEND_URL}/api/military-posture/{target}'
        r = requests.get(me_url, timeout=MILITARY_PROXY_TIMEOUT)
        if r.status_code != 200:
            print(f"[Military Proxy] {target}: ME returned HTTP {r.status_code}")
            return jsonify(_military_proxy_safe_default(f'ME backend returned {r.status_code}')), 200
        data = r.json()
        _military_proxy_cache[target] = (now, data)
        data['_proxy_cache'] = False
        return jsonify(data)
    except requests.exceptions.Timeout:
        print(f"[Military Proxy] {target}: ME backend timeout")
        return jsonify(_military_proxy_safe_default('ME backend timeout')), 200
    except Exception as e:
        print(f"[Military Proxy] {target}: {str(e)[:100]}")
        return jsonify(_military_proxy_safe_default(str(e)[:100])), 200


# ── /health (Dec 22 2026) ──────────────────────────────────────────────
# /health used to build the feed report and Brave budget on every request:
# one Upstash call per feed, each with a 5 s timeout. UptimeRobot pings it
# every 5 minutes, so right after a deploy (every tracker scanning, Upstash
# busy) the ping timed out and the monitor read "down". Now /health answers
# at once from a snapshot that is rebuilt in the background at most every
# 10 minutes. Same JSON shape, so the ME source census keeps working.
# /health/full builds the report fresh, the way /health used to.
HEALTH_SNAPSHOT_SEC = 10 * 60
_health_snap = {'at': 0.0, 'feeds': None, 'brave_budget': None, 'building': False}
_health_snap_lock = threading.Lock()


def _health_slow_parts():
    feeds = (_feed_report('asia') if _feed_report else
             {'state': 'could_not_assess',
              'reason': 'feed_health module not installed'})
    brave = (_gw_brave_stats() if _gw_brave_stats else
             {'note': 'brave_gateway not installed -- '
                      'spend is uncapped and unattributed'})
    return feeds, brave


def _rebuild_health_snapshot():
    try:
        feeds, brave = _health_slow_parts()
        with _health_snap_lock:
            _health_snap.update(at=time.time(), feeds=feeds, brave_budget=brave)
    except Exception as e:
        print(f"[Health] snapshot rebuild failed: {str(e)[:120]}")
    finally:
        with _health_snap_lock:
            _health_snap['building'] = False


def _health_body(feeds, brave, snapshot_age=None):
    return {
        'status': 'healthy',
        'version': f'{ASIA_BACKEND_VERSION}-asia',
        'region': 'asia',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'cache_entries': len(_cache),
        'reddit': REDDIT_HEALTH,
        # v1.3.0 -- feeds report their own silence; gateways report their spend.
        'gateways': {'gdelt': _GDELT_GATEWAY, 'brave': _BRAVE_GATEWAY,
                     'feed_health': _FEED_HEALTH},
        'feeds': feeds,
        'brave_budget': brave,
        'snapshot_age_seconds': snapshot_age,
        'boot_gate': _boot_gate_status() if _boot_gate_status else None,
        'targets': list(TARGET_KEYWORDS.keys()),
    }


@app.route('/health', methods=['GET'])
def health():
    with _health_snap_lock:
        snap = dict(_health_snap)
        stale = time.time() - snap['at'] > HEALTH_SNAPSHOT_SEC
        rebuild = stale and not snap['building']
        if rebuild:
            _health_snap['building'] = True
    if rebuild:
        threading.Thread(target=_rebuild_health_snapshot, daemon=True).start()
    pending = {'state': 'warming_up',
               'reason': 'Report is being built in the background; '
                         'see /health/full for a fresh one.'}
    age = round(time.time() - snap['at']) if snap['at'] else None
    return jsonify(_health_body(snap['feeds'] or pending,
                                snap['brave_budget'] or pending, age))


@app.route('/health/full', methods=['GET'])
def health_full():
    feeds, brave = _health_slow_parts()
    with _health_snap_lock:
        _health_snap.update(at=time.time(), feeds=feeds, brave_budget=brave)
    return jsonify(_health_body(feeds, brave, 0))


@app.route('/debug/routes', methods=['GET'])
def debug_routes():
    """
    Temporary diagnostic endpoint -- lists every Flask route + allowed methods.
    Confirms what's actually registered in the URL map.
    """
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append({
            'rule':     str(rule),
            'methods':  sorted(rule.methods - {'HEAD', 'OPTIONS'}),
            'endpoint': rule.endpoint,
        })
    routes.sort(key=lambda r: r['rule'])
    return jsonify({
        'total_routes':       len(routes),
        'taiwan_routes':      [r for r in routes if 'taiwan' in r['rule']],
        'china_routes':       [r for r in routes if 'china' in r['rule']],
        'rhetoric_routes':    [r for r in routes if 'rhetoric' in r['rule']],
        'china_loaded_flag':  CHINA_RHETORIC_AVAILABLE,
        'taiwan_loaded_flag': TAIWAN_RHETORIC_AVAILABLE,
        'asia_bluf_flag':     ASIA_BLUF_AVAILABLE,
    })


# ========================================
# START BACKGROUND REFRESH ON BOOT
# ========================================
if CHINA_RHETORIC_AVAILABLE:
    register_china_rhetoric_endpoints(app)

if TAIWAN_RHETORIC_AVAILABLE:
    register_taiwan_rhetoric_endpoints(app)

if PAKISTAN_RHETORIC_AVAILABLE:
    register_pakistan_rhetoric_endpoints(app)

if AFGHANISTAN_RHETORIC_AVAILABLE:
    register_afghanistan_rhetoric_endpoints(app)

if JAPAN_RHETORIC_AVAILABLE:
    register_japan_rhetoric_endpoints(app)

if VIETNAM_RHETORIC_AVAILABLE:
    register_vietnam_rhetoric_endpoints(app)

if PHILIPPINES_RHETORIC_AVAILABLE:
    register_philippines_rhetoric_endpoints(app)

if SOUTH_KOREA_RHETORIC_AVAILABLE:
    register_south_korea_rhetoric_endpoints(app)

if AUSTRALIA_RHETORIC_AVAILABLE:
    register_australia_rhetoric_endpoints(app)
    register_asia_migration_endpoints(app)

# DPRK leverage tracker -- endpoints + 12h background scanner (cross-worker locked)
if DPRK_RHETORIC_AVAILABLE:
    register_dprk_rhetoric_endpoints(app)
    start_dprk_rhetoric_scanner()
    print("[Asia Backend] ✅ DPRK rhetoric routes registered + scanner started")

if ASIA_BLUF_AVAILABLE:
    register_asia_bluf_routes(app)

# Asia Actor Matrix (Nov 2 2026) -- reads the same trackers as the BLUF; scans nothing.
try:
    from asia_actor_matrix import register_asia_actor_matrix
    register_asia_actor_matrix(app)
except Exception as _e:
    print(f"[Asia Backend] ⚠️ Asia Actor Matrix unavailable: {_e}")

if CHINA_STABILITY_AVAILABLE:
    register_china_stability_endpoints(app)

if PAKISTAN_STABILITY_AVAILABLE:
    register_pakistan_stability_endpoints(app)

if CHINA_HUMANITARIAN_AVAILABLE:
    register_china_humanitarian_endpoints(app)

if AFGHANISTAN_HUMANITARIAN_AVAILABLE:
    register_afghanistan_humanitarian_endpoints(app)

if CONVERGENCE_PROXY_AVAILABLE:
    register_convergence_proxy(app)

if COMMODITY_PROXY_AVAILABLE:
    register_commodity_proxy(app)

if ASIA_MARKET_AVAILABLE:
    register_asia_market_endpoints(app)

if ABSORPTION_PROXY_AVAILABLE:
    register_absorption_proxy(app)

if JAWBONING_PROXY_AVAILABLE:
    register_jawboning_proxy(app)
    print("[Asia Backend] ✅ Jawboning proxy endpoints registered")

if INDIA_RHETORIC_AVAILABLE:
    register_india_rhetoric_endpoints(app)

# On Render with gunicorn, this runs once per worker.
start_background_refresh()


# ── Airspace Watch (shared module, Nov 1 2026) ─────────────────────────
# Replaces the old FAA NOTAM code (dead: FAA NOTAM website form, HTTP 403). Same file on all five
# backends; this backend sees only its own regions.
try:
    from airspace_watch import register_airspace_endpoints
    register_airspace_endpoints(app, 'asia', legacy_route='/api/asia/notams')
except Exception as _e:
    print(f"[Asia] ⚠️ Airspace Watch unavailable: {_e}")


# ── Flight Watch (shared module, Nov 1 2026) ───────────────────────────
# Live airline suspensions / cancellations / declared end dates / resumptions from
# Google News, leader-only every 6 h. Same file on all five backends; this backend
# sees only its own destinations. Requests only ever read the Redis cache.
try:
    from flight_watch import register_flight_endpoints
    register_flight_endpoints(app, 'asia', legacy_routes=['/api/asia/flights'])
except Exception as _e:
    print(f"[Asia] ⚠️ Flight Watch unavailable: {_e}")


@app.route('/api/social-search-status', methods=['GET'])
def social_search_status():
    """Bluesky keyword search + Lemmy: what was read, per source and target."""
    from reddit_status import health_block as _rhb
    return jsonify({
        'reddit': _rhb(),
        'social_search': (social_search.get_status() if SOCIAL_SEARCH_AVAILABLE
                          else {'state': 'module_unavailable'}),
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
