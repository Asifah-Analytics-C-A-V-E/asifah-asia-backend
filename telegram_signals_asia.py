"""
Telegram Signal Source for Asia-Pacific Conflict Dashboard
v1.0.0 — March 2026

Bridges Telethon (async) with Flask (sync) to pull messages
from monitored Telegram channels and feed them into the
Asia-Pacific conflict probability scanner.

Channels monitored:
- Taiwan Strait / PLA activity watchers
- North Korea missile/nuclear monitoring
- Afghanistan/Taliban/ISIS-K reporting
- Pakistan military and border conflict
- India-Pakistan / India-China border
- Japan/South Korea defense
- OSINT aggregators covering Indo-Pacific theatre

Usage:
    from telegram_signals_asia import fetch_asia_telegram_signals
    messages = fetch_asia_telegram_signals(hours_back=24)
    # Returns list of dicts with 'title', 'url', 'published', 'source' keys
"""

import os
import asyncio
import base64
from datetime import datetime, timezone, timedelta

from post_ads import without_ads

# Telethon import with graceful fallback
try:
    from telethon import TelegramClient
    from telethon.errors import FloodWaitError, UsernameInvalidError, UsernameNotOccupiedError
    from telethon.tl.functions.messages import GetHistoryRequest
    TELETHON_AVAILABLE = True
except ImportError:
    TELETHON_AVAILABLE = False
    print("[Telegram Asia] ⚠️ telethon not installed — Telegram signals disabled")


# ========================================
# CONFIGURATION
# ========================================

TELEGRAM_API_ID = os.environ.get('TELEGRAM_API_ID')
TELEGRAM_API_HASH = os.environ.get('TELEGRAM_API_HASH')
TELEGRAM_PHONE = os.environ.get('TELEGRAM_PHONE')
SESSION_NAME = 'asifah_session'

# Core Asia-Pacific conflict channels — verified working March 2026
ASIA_CHANNELS = [
    # OSINT aggregators — high volume, high signal
    'IntelSlava',              # Intel Slava — broad OSINT incl. Indo-Pacific
    'OSINTdefender',           # OSINT Defender — high signal, covers Asia
    'ClashReport',             # Clash Report — global conflict monitoring
    'WarMonitors',             # War Monitor — multilingual conflict
    'C_Military1',             # Military conflict OSINT

    # Afghanistan / Taliban / ISIS-K
    'AfghanistanInternational', # Afghanistan Intl — exile media, active
    'kabulnow',                # Kabul Now — Afghan ground reporting
    'AfghanistanTaliban',      # Taliban activity monitoring
    'AfghanOSINT',             # Afghan OSINT aggregator

    # Pakistan
    'GeoNews',                 # Geo News Pakistan
    # (Dec 22 2026) dropped 'dawn_official' and 'thenews_intl': neither handle
    # exists on Telegram any more. Dawn and The News still arrive by RSS, and
    # 'thenewsinternational' below is The News's live handle.
    'ARYNEWSOfficial',         # ARY News — Pakistan

    # Japan
    'NHKWorldNews',            # NHK World — Japan public broadcaster

    # South Korea
    'yonhapnewsagency',        # Yonhap News Agency — South Korea wire

    # General English news
    'BBCBreaking',             # BBC Breaking News
    'HMIntelligence',          # HM Intelligence -- OSINT aggregator, China coverage
]

# Extended channels — deeper regional coverage (verified or best-guess replacements)
EXTENDED_ASIA_CHANNELS = [
    # North Korea — replacements for dead nknewsorg/northkoreatech
    'NorthKoreaNews',          # NK news aggregator

    # Taiwan / China
    'Taiwan_News',             # Taiwan news
    'StraitsTimesSG',          # Straits Times — Singapore, covers Taiwan Strait
    'scmpnews',                # South China Morning Post

    # India / Pakistan / Afghanistan
    'thenewsinternational',    # The News International — Pakistan

    # ── v1.1 — Pakistan-specific extended (Apr 2026) ──
    'ISPR_Official',           # Inter-Services Public Relations (Army)

    # ── v1.2 — Dec 22 2026: replacements for six handles Telegram no longer
    # knows (PIB_India, PakistanArmy, KashmirOSINT, BalochOSINT, TTPMonitor,
    # PakistanDefence). Each one below was checked as a live public channel.
    'Insurgent_Zone',          # Pak-Afghan insurgency tracker — TTP, Jamaat-ul-Ahrar, Baloch groups (English)
    'TheBalochistanPost',      # Balochistan Post — BLA, disappearances, Gwadar/Reko Diq (mostly Urdu; Baloch-nationalist outlook)
    'daily_excelsior_official',  # Daily Excelsior — Jammu & Kashmir paper of record (Indian side of the LoC)

    # ── v1.3 — Dec 22 2026: active channels added beside ones that still exist
    # but posted nothing in the week to Dec 22 (StraitsTimesSG, Taiwan_News,
    # yonhapnewsagency, NorthKoreaNews, GeoNews, ARYNEWSOfficial, ISPR_Official,
    # thenewsinternational, AfghanistanTaliban, AfghanOSINT, BBCBreaking).
    # Those stay listed in case they wake up; the shared fetch reads each
    # channel once per 30 min, so a quiet one costs one empty read.
    'StraitsTimes',            # Straits Times feed (unofficial relay, 14.5K) — Singapore, Malaysia, Myanmar, Taiwan Strait
    'phlnews',                 # Philippine News — Inquirer / GMA / Philstar relay; West Philippine Sea
    'xinhua_news_agency_en',   # Xinhua English wire relay (unofficial) — Beijing's official line; Xinhua RSS is dead

    # Myanmar

    # Broader Indo-Pacific
]


# ── DPRK channel list (v1.1.0 — Jul 13 2026) ──
# Used by rhetoric_tracker_dprk.py (mode='actor' tempo target).
#
# CURATION LOGIC — and the discipline here is the OPPOSITE of Poland's:
#
# Poland runs mode='tape' and its channel list is deliberately NARROW, because
# Russia never claims and war-OSINT pollution would corrupt the tempo baseline.
#
# The DPRK runs mode='actor', and the thing we are measuring is KCNA'S OWN
# CADENCE. So the list must be weighted toward DPRK-SPECIFIC monitors and
# state-media mirrors, not toward general conflict OSINT. A channel that posts
# about Ukraine forty times a day and Pyongyang twice a week will not corrupt
# the count -- because we count Pyongyang statements, not channel volume -- but
# it will drown the corpus-health denominator in noise and make the sources_live
# figure meaningless.
#
# HARD RULE INHERITED FROM HUNGARY v1.1.0: no generic war-OSINT feeds
# (IntelSlava, WarMonitors, OSINTdefender). They inflated Hungary's score 92%
# with Ukraine-war leakage. For a tempo target the cost is worse than an
# inflated score -- a polluted baseline is worse than no baseline, because every
# future deviation call is measured against it.
DPRK_CHANNELS = [
    # ── DPRK-specific monitors (the core — these ARE the corpus) ──
    # (Dec 22 2026) kcnawatch, nknewsorg, dailynk and northkoreatech no longer
    # exist on Telegram. NK News and Daily NK still arrive by RSS in the DPRK
    # tracker. The two channels below put KCNA's own output back in the corpus.
    'korean_central_news_agency',  # KCNA mirror — THE tempo source
    'PyongyangNews',       # DPRK News — mirrors KCNA, Rodong Sinmun, Pyongyang Times, Naenara

    # ── ROK wires (fastest on launches; the DMZ side of the dyad) ──
    'yonhapnewsagency',    # Yonhap — the ROK wire, first on most launches

    # ── Regional context (Japan is the other audience for an IRBM overflight) ──
    'NHKWorldNews',        # NHK World — Japan's read on overflights and alerts
]


def _telegram_available():
    """Check if Telegram integration is fully configured."""
    if not TELETHON_AVAILABLE:
        return False
    if not all([TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_PHONE]):
        print("[Telegram Asia] ⚠️ Missing environment variables")
        return False
    return True


def _ensure_session_file():
    """Decode session file from base64 env var if needed."""
    session_path = f'{SESSION_NAME}.session'
    if os.path.exists(session_path):
        return True

    session_b64 = os.environ.get('TELEGRAM_SESSION_BASE64')
    if session_b64:
        try:
            session_data = base64.b64decode(session_b64)
            with open(session_path, 'wb') as f:
                f.write(session_data)
            print(f"[Telegram Asia] ✅ Session file decoded ({len(session_data)} bytes)")
            return True
        except Exception as e:
            print(f"[Telegram Asia] ❌ Session decode error: {str(e)[:100]}")
            return False

    print("[Telegram Asia] ⚠️ No session file and no TELEGRAM_SESSION_BASE64 env var")
    return False


# ── One Telegram client at a time (Dec 22 2026) ──
# Every fetch opens a client on the same session file, so fetches queue for it
# instead of sharing it.
# (Dec 23 2026) The "Could not find a matching Constructor ID" failures first
# blamed on this came from mixed Telethon versions across the five backends,
# which share one Telegram login -- see the note in requirements.txt.
import threading as _client_threading
_client_lock = _client_threading.Lock()
CLIENT_WAIT_SEC = 120


def _run_fetch(channels, hours_back, label):
    """Run one Telegram fetch while holding the session; [] if it stays busy."""
    if not _client_lock.acquire(timeout=CLIENT_WAIT_SEC):
        print(f"[{label}] Session busy for {CLIENT_WAIT_SEC}s — skipping this fetch")
        return []
    try:
        try:
            asyncio.get_running_loop()
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, _async_fetch_messages(channels, hours_back))
                return future.result(timeout=120)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(_async_fetch_messages(channels, hours_back))
            finally:
                loop.close()
    finally:
        _client_lock.release()


# ── Saved channel lookups (Dec 22 2026) ──
# Telegram rate-limits username lookups per account. Every deploy starts from
# the session in TELEGRAM_SESSION_BASE64, which has no saved lookups, so each
# deploy looked up every channel again -- about nine times between Dec 21 and
# 22 -- and Telegram answered with waits of 5 to 19 hours. Each lookup is now
# saved in Upstash (channel id + access hash, tied to this account), so a
# deploy reuses it and only a channel never seen before costs a lookup. When
# Telegram does impose a wait, it is remembered too, and no new lookups are
# tried until it ends (asking again only lengthens the wait).
import json as _json
import time as _ptime
import requests as _requests
try:
    from telethon import utils as _tg_utils
    from telethon.tl.types import InputPeerChannel as _InputPeerChannel, InputPeerUser as _InputPeerUser
except ImportError:          # telethon missing: fetches are already disabled above
    _tg_utils = _InputPeerChannel = _InputPeerUser = None

_UPSTASH_URL = os.environ.get('UPSTASH_REDIS_URL') or os.environ.get('UPSTASH_REDIS_REST_URL')
_UPSTASH_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN') or os.environ.get('UPSTASH_REDIS_REST_TOKEN')
PEERS_KEY = 'tg:asia:peers'                 # hash: username (lowercase) -> {"t": "c"|"u", "id": .., "h": ..}
LOOKUP_BLOCK_KEY = 'tg:asia:lookup_block_until'
_peers_mem = {}
_lookup_block_mem = [0.0]


def _redis(cmd):
    if not (_UPSTASH_URL and _UPSTASH_TOKEN):
        return None
    try:
        r = _requests.post(_UPSTASH_URL, headers={'Authorization': 'Bearer %s' % _UPSTASH_TOKEN},
                           json=cmd, timeout=5)
        if r.ok:
            return (r.json() or {}).get('result')
    except Exception as e:
        print(f"[Telegram Asia] saved-lookup store unreachable: {str(e)[:80]}")
    return None


def _load_saved_peers():
    raw = _redis(['HGETALL', PEERS_KEY])
    pairs = {}
    if isinstance(raw, list):
        pairs = {raw[i]: raw[i + 1] for i in range(0, len(raw) - 1, 2)}
    elif isinstance(raw, dict):
        pairs = raw
    for name, val in pairs.items():
        try:
            _peers_mem[name] = _json.loads(val)
        except Exception:
            pass
    block = _redis(['GET', LOOKUP_BLOCK_KEY])
    try:
        _lookup_block_mem[0] = max(_lookup_block_mem[0], float(block or 0))
    except (TypeError, ValueError):
        pass


def _save_peer(channel, entity):
    peer = _tg_utils.get_input_peer(entity)
    if isinstance(peer, _InputPeerChannel):
        rec = {'t': 'c', 'id': peer.channel_id, 'h': peer.access_hash}
    elif isinstance(peer, _InputPeerUser):
        rec = {'t': 'u', 'id': peer.user_id, 'h': peer.access_hash}
    else:
        return
    _peers_mem[channel.lower()] = rec
    _redis(['HSET', PEERS_KEY, channel.lower(), _json.dumps(rec)])


def _forget_peer(channel):
    if _peers_mem.pop(channel.lower(), None) is not None:
        _redis(['HDEL', PEERS_KEY, channel.lower()])


def _saved_peer(channel):
    rec = _peers_mem.get(channel.lower())
    if not rec:
        return None
    if rec.get('t') == 'c':
        return _InputPeerChannel(int(rec['id']), int(rec['h']))
    if rec.get('t') == 'u':
        return _InputPeerUser(int(rec['id']), int(rec['h']))
    return None


def _block_lookups(seconds):
    until = _ptime.time() + int(seconds)
    _lookup_block_mem[0] = max(_lookup_block_mem[0], until)
    _redis(['SET', LOOKUP_BLOCK_KEY, str(int(until)), 'EX', str(int(seconds) + 60)])


async def _async_fetch_messages(channels, hours_back=24):
    """
    Async function to fetch messages from Telegram channels.
    Returns list of messages compatible with Asia backend article format.
    """
    if not _ensure_session_file():
        return []

    messages = []
    since = datetime.now(timezone.utc) - timedelta(hours=hours_back)
    if not _peers_mem:
        _load_saved_peers()
    skipped_lookups = 0

    try:
        client = TelegramClient(SESSION_NAME, int(TELEGRAM_API_ID), TELEGRAM_API_HASH)
        await client.connect()

        if not await client.is_user_authorized():
            print("[Telegram Asia] ❌ Session not authorized")
            await client.disconnect()
            return []

        print(f"[Telegram Asia] ✅ Connected, fetching from {len(channels)} channels...")

        for channel in channels:
            try:
                entity = _saved_peer(channel)
                if entity is None:
                    if _ptime.time() < _lookup_block_mem[0]:
                        skipped_lookups += 1    # Telegram wait still running: don't ask again
                        continue
                    entity = await client.get_entity(channel)
                    _save_peer(channel, entity)
                history = await client(GetHistoryRequest(
                    peer=entity,
                    limit=50,
                    offset_date=None,
                    offset_id=0,
                    max_id=0,
                    min_id=0,
                    add_offset=0,
                    hash=0
                ))

                channel_count = 0
                for msg in history.messages:
                    if msg.date and msg.date.replace(tzinfo=timezone.utc) > since and msg.message:
                        body = without_ads(msg.message)
                        if not body:            # nothing but an advert
                            print(f"[Telegram Asia] @{channel}: advert only, skipped: {msg.message[:120]!r}")
                            continue
                        messages.append({
                            'title': body[:500],
                            'body': body[:500],
                            'url': f'https://t.me/{channel}/{msg.id}',
                            'published': msg.date.replace(tzinfo=timezone.utc).isoformat(),
                            'query': f'telegram_{channel}',
                            'source': f'Telegram @{channel}',
                            'views': getattr(msg, 'views', 0) or 0,
                            'forwards': getattr(msg, 'forwards', 0) or 0,
                        })
                        channel_count += 1

                print(f"[Telegram Asia] @{channel}: {channel_count} messages (last {hours_back}h)")

            except FloodWaitError as e:
                print(f"[Telegram Asia] @{channel} flood wait {e.seconds}s — skipping")
                if _saved_peer(channel) is None:
                    _block_lookups(e.seconds)   # it was the lookup that was refused
                continue
            except (UsernameInvalidError, UsernameNotOccupiedError):
                print(f"[Telegram Asia] @{channel} username invalid — skipping")
                continue
            except Exception as e:
                print(f"[Telegram Asia] @{channel} error: {str(e)[:100]}")
                if 'CHANNEL_INVALID' in str(e) or 'CHANNEL_PRIVATE' in str(e) or 'PEER_ID_INVALID' in str(e):
                    _forget_peer(channel)       # saved lookup no longer works: look it up again next time
                continue

        await client.disconnect()
        print(f"[Telegram Asia] ✅ Total: {len(messages)} messages from {len(channels)} channels"
              + (f" ({skipped_lookups} new lookups held until Telegram's wait ends)" if skipped_lookups else ""))

    except Exception as e:
        print(f"[Telegram Asia] ❌ Connection error: {str(e)[:200]}")
        try:
            await client.disconnect()
        except Exception:
            pass

    return messages


# ── Shared result cache (Dec 22 2026) ──
# China, Taiwan, Vietnam, Philippines, India and Pakistan each ask for the
# same 72-hour list, usually within minutes of each other (and all at once
# after a deploy). Each ask was a fresh Telegram login and ~30 channel reads.
# Now one fetch serves every identical ask for FETCH_CACHE_SEC; a caller that
# arrives mid-fetch waits for that fetch instead of starting its own.
import threading as _threading
import time as _time
FETCH_CACHE_SEC = 30 * 60
_fetch_cache = {}          # (hours_back, include_extended) -> (fetched_at, messages)
_fetch_locks = {}
_fetch_locks_guard = _threading.Lock()


def fetch_asia_telegram_signals(hours_back=24, include_extended=True):
    """Cached front door for _fetch_asia_telegram_signals (same args, same result)."""
    key = (hours_back, bool(include_extended))
    with _fetch_locks_guard:
        lock = _fetch_locks.setdefault(key, _threading.Lock())
    with lock:
        hit = _fetch_cache.get(key)
        if hit and _time.time() - hit[0] < FETCH_CACHE_SEC:
            print(f"[Telegram Asia] Using shared fetch ({int(_time.time() - hit[0])}s old, "
                  f"{len(hit[1])} msgs)")
            return [dict(m) for m in hit[1]]
        msgs = _fetch_asia_telegram_signals(hours_back, include_extended)
        if msgs:   # never cache an empty or failed fetch
            _fetch_cache[key] = (_time.time(), msgs)
        return [dict(m) for m in msgs]


def _fetch_asia_telegram_signals(hours_back=24, include_extended=True):
    """
    Synchronous wrapper to fetch Asia-Pacific Telegram messages.

    Args:
        hours_back: How many hours back to fetch (default 24)
        include_extended: Whether to include extended channel list

    Returns:
        List of dicts with keys: title, url, published, query, source, views, forwards
    """
    if not _telegram_available():
        print("[Telegram Asia] Signals unavailable — skipping")
        return []

    channels = ASIA_CHANNELS.copy()
    if include_extended:
        channels.extend(EXTENDED_ASIA_CHANNELS)

    # Bridge async to sync (one client at a time — see _run_fetch)
    try:
        return _run_fetch(channels, hours_back, 'Telegram Asia')
    except Exception as e:
        print(f"[Telegram Asia] ❌ fetch error: {str(e)[:200]}")
        return []


def fetch_dprk_telegram_signals(hours_back=72):
    """
    Fetch Telegram signals for the DPRK leverage tracker (v1.0.0, Jul 13 2026).

    72h window. The DPRK's declaratory rhythm is measured in DAYS, not hours --
    KCNA publishes on a cadence, not a news cycle -- and a 24h window would
    mistake an ordinary quiet Tuesday for an anomaly.

    Key signals:
      - KCNA / Rodong Sinmun statement CADENCE (this is the tempo stream itself:
        for a CLAIMING actor, a drop below baseline is the signal, not the noise)
      - Kim Jong Un appearances, and conspicuous absences from staged events
      - Kim Yo Jong statements -- she is the voice used when the principal wants
        deniability, so her carrying the message while he is unseen is itself a read
      - Missile launches: type, and LOCATION, which is the audience
      - Punggye-ri / Sohae site activity (feeds the nuclear tripwire)
      - Sidelining tells: skipped ceremonies, scrubbed Russian presence, exclusion
        from Ukraine settlement talks -- the leverage-decay instrument

    Returns [] on any failure. The tracker soft-imports this, so a Telegram
    outage degrades the corpus; it never breaks the scan.
    """
    if not _telegram_available():
        print("[Telegram DPRK] Signals unavailable — skipping")
        return []
    try:
        return _run_fetch(DPRK_CHANNELS, hours_back, 'Telegram DPRK')
    except Exception as e:
        print(f"[Telegram DPRK] ❌ fetch error: {str(e)[:200]}")
        return []


def get_asia_telegram_status():
    """Return status info for health check / debugging."""
    return {
        'telethon_installed': TELETHON_AVAILABLE,
        'api_configured': bool(TELEGRAM_API_ID and TELEGRAM_API_HASH),
        'phone_configured': bool(TELEGRAM_PHONE),
        'session_available': os.path.exists(f'{SESSION_NAME}.session') or bool(os.environ.get('TELEGRAM_SESSION_BASE64')),
        'core_channels': ASIA_CHANNELS,
        'extended_channels': EXTENDED_ASIA_CHANNELS,
        'ready': _telegram_available() and (
            os.path.exists(f'{SESSION_NAME}.session') or
            bool(os.environ.get('TELEGRAM_SESSION_BASE64'))
        )
    }
