"""
asia_market_quotes.py
Asifah Analytics — Asia backend market quotes
v1.3.0 — December 24, 2026   (v1.2.0 December 24, 2026; v1.1.0 November 2, 2026; v1.0.0 July 26, 2026)

v1.3.0 (Dec 24 2026):
  * Australia: ASX 200, the Australian dollar, and one listed company for each
    thing the world buys there: BHP (iron ore), PLS (lithium), Lynas (rare
    earths) and Woodside (gas). AUD/USD is quoted the other way round from the
    other currencies here: a RISING number is a STRONGER Australian dollar.
  * The Sydney session follows daylight saving.

v1.2.0 (Dec 24 2026):
  * South Korea (KOSPI, won, Samsung Electronics, SK hynix, HD Korea Shipbuilding)
    with `linkage`: how the KOSPI has moved next to Taiwan, Japan, Hong Kong and
    the previous night's Wall Street session over the last 60 trading days. It
    describes movement, never cause, and says so.
  * FIX: the one-day change on every card was really the one-month change.
    Yahoo's chartPreviousClose is the close before the CHART starts, not
    yesterday's. Seen live Dec 24: Nikkei +3.36% "today" against a true +0.70%.
    The change is now worked out from the daily closes, and each quote carries
    the date of the session it describes (`as_of`).

v1.1.0 (Nov 2 2026):
  * Multi-country. COUNTRIES registry: japan (unchanged) + philippines
    (PSEi PSEI.PS, USD/PHP PHP=X, Brent BZ=F).
  * Every country payload now ALSO carries `financial_pulse` in the canonical
    Financial Pulse Card shape (tiles + market_status) used by China, Saudi,
    Qatar, UAE, Nigeria, Mexico -- so Market Watch and stability pages read
    one shape. `instruments` is kept unchanged for the Japan page.
  * market_status is recomputed at RESPONSE time, not cached: a 6h-old cache
    used to freeze the pill (Market Watch simply hard-coded Japan 'closed').
  * Polarity-aware tiers: a RISING USD/PHP or Brent is stress for an importer.
  * Sparkline points carry dates ({time, value}) like the China card.

Server-side quote fetcher for Asian indices and currencies.

────────────────────────────────────────────────────────────────────────────
WHY SERVER-SIDE (this is the whole reason the module exists)
────────────────────────────────────────────────────────────────────────────
An earlier build put this in page JavaScript and it failed on every load. Two
reasons, both fatal to a browser call and both absent server-side:

  1. CORS. Yahoo's finance endpoints send no Access-Control-Allow-Origin for
     arbitrary origins, so the browser blocks the response before the page
     ever sees it.
  2. User-Agent. Yahoo 429s datacenter and non-browser UAs. From a page you
     cannot set it; from Python you can, which is exactly what
     us_stability.py already does for the NYSE card.

Market closure is NOT a failure mode here: the v8 chart endpoint returns
historical daily closes, so a Sunday request answers with Friday's close.
A blank card means the FETCH failed, never that the market is shut.

────────────────────────────────────────────────────────────────────────────
WHY BOTH THE NIKKEI AND THE YEN
────────────────────────────────────────────────────────────────────────────
The Nikkei alone is misleading. A weak yen mechanically lifts the index --
exporter earnings translate up -- so "Nikkei rising" can mean genuine strength
OR currency debasement, and the index cannot distinguish them.

The yen is the richer instrument because it reads TWO WAYS:
    weak yen   -> import-cost inflation, BOJ credibility pressure, MOF
                  intervention risk. DOMESTIC stress.
    strong yen -> safe-haven inflows. A GLOBAL RISK-OFF read that says little
                  about Japan, and the carry-trade unwind mechanism that
                  transmitted yen strength into a worldwide equity cascade in
                  August 2024.

So the analytic output is the DIVERGENCE, computed here rather than left to
the page:
    Nikkei up + yen down  -> currency effect, not strength
    Nikkei up + yen up    -> aligned, the durable version
    Nikkei down + yen up  -> risk-off signature, usually IMPORTED

────────────────────────────────────────────────────────────────────────────
GENERALISES TO MARKET WATCH
────────────────────────────────────────────────────────────────────────────
INSTRUMENTS below is a plain registry. Adding HKEX (^HSI), KOSPI (^KS11),
Sensex (^BSESN) or a currency pair is a dict entry, not new code. The same
pattern serves the Market Watch expansion (TASE, HKEX, Tadawul, NSE, MOEX)
without forking this file.

CACHE: asia:market:<country>  (6h TTL — quotes move, but not per page load)
ENDPOINTS:
  GET /api/asia/market/<country>              japan | philippines | south_korea | australia
  GET /api/asia/market/<country>?force=true   refetch from Yahoo (free, no key)
  GET /debug/asia-market

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import os
import json
import requests
from datetime import datetime, timezone, timedelta
from flask import jsonify, request
from market_day_change import previous_close as _previous_close

__version__ = '1.3.0'

UPSTASH_REDIS_URL = (os.environ.get('UPSTASH_REDIS_URL')
                     or os.environ.get('UPSTASH_REDIS_REST_URL'))
UPSTASH_REDIS_TOKEN = (os.environ.get('UPSTASH_REDIS_TOKEN')
                       or os.environ.get('UPSTASH_REDIS_REST_TOKEN'))

CACHE_KEY = 'asia:market:japan'
CACHE_TTL = 6 * 3600
TIMEOUT   = 12

# Yahoo 429s non-browser UAs. us_stability.py learned this the hard way.
BROWSER_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')

# Registry. Adding an instrument is a dict entry, not new code.
INSTRUMENTS = [
    {
        'key': 'nikkei', 'name': 'Nikkei 225', 'symbol': '^N225',
        'icon': '\U0001F4C8', 'unit': 'JPY', 'decimals': 0,
        'note': ('Tokyo Stock Exchange headline index. Exporter-heavy, so a '
                 'weaker yen mechanically lifts it -- read alongside USD/JPY, '
                 'never alone.'),
    },
    {
        'key': 'yen', 'name': 'USD/JPY', 'symbol': 'JPY=X',
        'icon': '\U0001F4B4', 'unit': 'JPY per USD', 'decimals': 2,
        'note': ('A RISING number means a WEAKER yen. MOF/BOJ intervention has '
                 'historically clustered in the 152-160 band; sustained moves '
                 'through it are observable events, not forecasts.'),
    },
]


# ============================================================
# REDIS
# ============================================================
def _redis_get(key):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return None
    try:
        r = requests.get(f"{UPSTASH_REDIS_URL}/get/{key}",
                         headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}"},
                         timeout=6)
        if r.status_code != 200:
            return None
        raw = r.json().get('result')
        return json.loads(raw) if raw else None
    except Exception:
        return None


def _redis_set(key, value, ttl=CACHE_TTL):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return False
    try:
        r = requests.post(f"{UPSTASH_REDIS_URL}/setex/{key}/{ttl}",
                          headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}"},
                          data=json.dumps(value), timeout=8)
        return r.status_code == 200
    except Exception:
        return False


# ============================================================
# YAHOO FETCH  (query1 -> query2 failover, same as us_stability.py)
# ============================================================
def _prev_close(meta, points):
    """(previous session's close, date of the session the price belongs to).

    The last daily bar may or may not be the live session: Yahoo can hand back
    today's price with today's bar still empty. Compare dates, then pick."""
    if not points:
        return None, None
    day = points[-1]['time']
    try:
        off = int(meta.get('gmtoffset') or 0)
        ts = meta.get('regularMarketTime')
        if ts:
            day = datetime.fromtimestamp(int(ts) + off, tz=timezone.utc).date().isoformat()
    except Exception:
        pass
    before = [p for p in points if p['time'] < day]
    return (before[-1]['value'] if before else None), day


def _fetch_quote(symbol):
    """One instrument, 1-month daily. Returns None on failure -- never a zero.

    Yahoo load-balances query1/query2 and rate-limits per host, so when one
    429s the other usually answers.
    """
    from urllib.parse import quote as urlquote
    sym = urlquote(symbol, safe='')
    for host in ('query1', 'query2'):
        try:
            r = requests.get(
                f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}",
                params={'range': '1mo', 'interval': '1d'},
                headers={'User-Agent': BROWSER_UA}, timeout=TIMEOUT)
            if r.status_code != 200:
                print(f"[Asia Market] {symbol} via {host}: HTTP {r.status_code}")
                continue
            res = ((r.json().get('chart') or {}).get('result') or [None])[0]
            if not res:
                continue
            meta = res.get('meta') or {}
            quotes = ((res.get('indicators') or {}).get('quote') or [{}])[0]
            raw_close = quotes.get('close') or []
            stamps = res.get('timestamp') or []
            _off = int(meta.get('gmtoffset') or 0)      # the exchange's own calendar day
            points = [{'time': datetime.fromtimestamp(ts + _off, tz=timezone.utc).date().isoformat(),
                       'value': round(float(c), 4)}
                      for ts, c in zip(stamps, raw_close) if isinstance(c, (int, float))]
            closes = [c for c in raw_close if isinstance(c, (int, float))]
            if not closes:
                continue
            last = meta.get('regularMarketPrice') or closes[-1]
            prev, as_of = _prev_close(meta, points)
            # market_day_change.py: a future compares within one contract month, and
            # a chart with a single bar (Manila's index, 24 Dec 2026) compares with
            # the session before it. With neither, the change is unknown, not 0%.
            if prev is None or symbol.endswith('=F'):
                prev = _previous_close(res, symbol) or prev
            one = len(closes) < 2
            first = closes[0]
            return {
                'price': round(float(last), 4),
                'change_1d': round(float(last) - float(prev), 4) if prev else None,
                'change_pct_1d': round(((last - prev) / prev) * 100, 2) if prev else None,
                'change_pct_30d': round(((last - first) / first) * 100, 2) if first and not one else None,
                'spark': [round(float(c), 4) for c in closes[-21:]],
                'spark_points': points[-21:],
                'point_count': len(closes),
                'as_of': as_of,
                'source': f'Yahoo/{host}',
            }
        except Exception as e:
            print(f"[Asia Market] {symbol} via {host}: {str(e)[:90]}")
    return None


# ============================================================
# DIVERGENCE READ  -- computed here, not left to the page
# ============================================================
def _divergence(nikkei, yen):
    """The reason both instruments are fetched.

    Thresholds are +/-1% over 30 days: below that the move is noise and
    claiming a divergence would be reading a rounding error.
    """
    if not (nikkei and yen):
        return {
            'state': 'incomplete',
            'color': '#6b7280',
            'text': ('Divergence read needs BOTH instruments and is suppressed '
                     'rather than estimated -- a partial read here would be '
                     'worse than none, since either alone is ambiguous.'),
        }
    n30 = nikkei['change_pct_30d'] or 0.0
    y30 = yen['change_pct_30d'] or 0.0   # USD/JPY up == yen WEAKER
    n_up, n_dn = n30 > 1, n30 < -1
    y_weak, y_strong = y30 > 1, y30 < -1

    if n_up and y_weak:
        return {'state': 'divergent_currency_effect', 'color': '#f59e0b',
                'text': (f'DIVERGENCE -- the Nikkei is up {n30:.1f}% over 30 days while the '
                         f'yen has weakened {y30:.1f}%. Read the index gain as largely '
                         f'CURRENCY EFFECT rather than underlying strength: a weaker yen '
                         f'mechanically lifts exporter earnings. Note the domestic read is '
                         f'the opposite of the market read -- a weak yen raises import costs '
                         f'for an economy importing ~99% of its oil.')}
    if n_up and y_strong:
        return {'state': 'aligned_strength', 'color': '#22c55e',
                'text': (f'ALIGNED -- the Nikkei is up {n30:.1f}% AND the yen has strengthened '
                         f'{abs(y30):.1f}%. Equity gains alongside a firming currency are not '
                         f'a translation effect, which makes this the more durable version of '
                         f'a rally.')}
    if n_dn and y_strong:
        return {'state': 'risk_off', 'color': '#dc2626',
                'text': (f'RISK-OFF SIGNATURE -- the Nikkei is down {abs(n30):.1f}% while the '
                         f'yen has strengthened {abs(y30):.1f}%. That pairing is the classic '
                         f'safe-haven inflow pattern and is usually IMPORTED rather than '
                         f'domestic. It is also the carry-trade unwind mechanism that '
                         f'transmitted yen strength into a global equity cascade in August '
                         f'2024 -- worth reading against the GPI, not only this page.')}
    if n_dn and y_weak:
        return {'state': 'both_weakening', 'color': '#f97316',
                'text': (f'BOTH WEAKENING -- equities down {abs(n30):.1f}% and the yen down '
                         f'{y30:.1f}%. Currency weakness failing to support the index is the '
                         f'combination that reads as domestic rather than translational stress.')}
    return {'state': 'no_divergence', 'color': '#6b7280',
            'text': (f'No meaningful divergence this cycle -- Nikkei {n30:+.1f}% and USD/JPY '
                     f'{y30:+.1f}% over 30 days. The pairing is the signal here; either '
                     f'instrument alone would be ambiguous.')}


# ============================================================
# COUNTRIES (v1.1.0) -- adding a market is a registry entry
# ============================================================
PH_INSTRUMENTS = [
    {
        'key': 'psei', 'name': 'PSEi', 'symbol': 'PSEI.PS', 'tile': 'PSEI',
        'icon': '\U0001F4C8', 'unit': 'PHP', 'decimals': 0, 'polarity': 'standard',
        'band': 1.0, 'session': 'pse',
        'note': ('Philippine Stock Exchange index, 30 blue chips (banks, property, '
                 'conglomerates, telecoms).'),
    },
    {
        'key': 'peso', 'name': 'USD / PHP', 'symbol': 'PHP=X', 'tile': 'USD_PHP',
        'icon': '\U0001F4B1', 'unit': 'PHP per USD', 'decimals': 2, 'polarity': 'inverted',
        'band': 0.5, 'session': 'fx',
        'note': ('A RISING number means a WEAKER peso. Record lows near 59 per dollar '
                 '(2022, 2024) drew central bank (BSP) intervention.'),
    },
    {
        'key': 'brent', 'name': 'Brent Crude', 'symbol': 'BZ=F', 'tile': 'BRENT',
        'icon': '\U0001F6E2\uFE0F', 'unit': 'USD/bbl', 'decimals': 2, 'polarity': 'inverted',
        'band': 1.0, 'session': 'fx',
        'note': 'Global oil benchmark. The Philippines imports nearly all of its oil.',
    },
]

KR_INSTRUMENTS = [
    {
        'key': 'kospi', 'name': 'KOSPI', 'symbol': '^KS11', 'tile': 'KOSPI',
        'icon': '\U0001F4C8', 'unit': 'KRW', 'decimals': 0, 'polarity': 'standard',
        'band': 1.0, 'session': 'krx',
        'note': ('Korea Exchange main index. Samsung Electronics and SK hynix were 44.6% of its value on 11 December 2026, '
                 'so it moves with memory chips.'),
    },
    {
        'key': 'won', 'name': 'USD / KRW', 'symbol': 'KRW=X', 'tile': 'USD_KRW',
        'icon': '\U0001F4B1', 'unit': 'KRW per USD', 'decimals': 1, 'polarity': 'inverted',
        'band': 0.5, 'session': 'fx',
        'note': ('A RISING number means a WEAKER won. Foreign investors selling Korean shares usually sell the won too, so the '
                 'two are read together.'),
    },
    {
        'key': 'samsung', 'name': 'Samsung Electronics', 'symbol': '005930.KS', 'tile': 'SAMSUNG',
        'icon': '\U0001F4BE', 'unit': 'KRW', 'decimals': 0, 'polarity': 'standard',
        'band': 1.5, 'session': 'krx',
        'note': 'Largest maker of DRAM memory: 38% of world sales in the third quarter of 2026 (Counterpoint).',
    },
    {
        'key': 'hynix', 'name': 'SK hynix', 'symbol': '000660.KS', 'tile': 'SK_HYNIX',
        'icon': '\U0001F9E0', 'unit': 'KRW', 'decimals': 0, 'polarity': 'standard',
        'band': 1.5, 'session': 'krx',
        'note': ('Second in DRAM (29%, third quarter of 2026, Counterpoint) and first in the stacked memory that AI chips need.'),
    },
    {
        'key': 'shipyards', 'name': 'HD Korea Shipbuilding', 'symbol': '009540.KS', 'tile': 'SHIPYARDS',
        'icon': '\U0001F6A2', 'unit': 'KRW', 'decimals': 0, 'polarity': 'standard',
        'band': 1.5, 'session': 'krx',
        'note': ('Stands in for the shipyards. Korean yards won 57.9% of large LNG carrier orders in January to October 2026 '
                 '(Clarksons).'),
    },
]

AU_INSTRUMENTS = [
    {
        'key': 'asx', 'name': 'ASX 200', 'symbol': '^AXJO', 'tile': 'ASX_200',
        'icon': '\U0001F4C8', 'unit': 'AUD', 'decimals': 0, 'polarity': 'standard',
        'band': 1.0, 'session': 'asx',
        'note': 'The 200 largest companies on the Australian exchange. Banks and miners carry most of the weight.',
    },
    {
        'key': 'aud', 'name': 'AUD / USD', 'symbol': 'AUDUSD=X', 'tile': 'AUD_USD',
        'icon': '\U0001F4B1', 'unit': 'USD per AUD', 'decimals': 4, 'polarity': 'standard',
        'band': 0.5, 'session': 'fx',
        'note': ('A RISING number means a STRONGER Australian dollar. Traders often buy and sell it as a stand-in for demand from '
                 'China.'),
    },
    {
        'key': 'bhp', 'name': 'BHP (iron ore, copper)', 'symbol': 'BHP.AX', 'tile': 'BHP',
        'icon': '\u26CF\uFE0F', 'unit': 'AUD', 'decimals': 2, 'polarity': 'standard',
        'band': 1.5, 'session': 'asx',
        'note': 'One of the three big iron ore exporters. China buys most of the world\'s traded ore.',
    },
    {
        'key': 'pls', 'name': 'PLS (lithium)', 'symbol': 'PLS.AX', 'tile': 'LITHIUM',
        'icon': '\U0001F50B', 'unit': 'AUD', 'decimals': 2, 'polarity': 'standard',
        'band': 2.5, 'session': 'asx',
        'note': 'Formerly Pilbara Minerals. A pure lithium miner, so it stands in for the price of battery metal.',
    },
    {
        'key': 'lynas', 'name': 'Lynas (rare earths)', 'symbol': 'LYC.AX', 'tile': 'RARE_EARTHS',
        'icon': '\U0001F9F2', 'unit': 'AUD', 'decimals': 2, 'polarity': 'standard',
        'band': 2.5, 'session': 'asx',
        'note': 'The largest rare earth producer outside China. It tends to rise when Beijing tightens exports.',
    },
    {
        'key': 'woodside', 'name': 'Woodside (gas)', 'symbol': 'WDS.AX', 'tile': 'GAS',
        'icon': '\U0001F525', 'unit': 'AUD', 'decimals': 2, 'polarity': 'standard',
        'band': 1.5, 'session': 'asx',
        'note': 'Australia\'s largest listed gas producer. Japan, China and South Korea are the main buyers of Australian gas.',
    },
]

# Japan keeps its v1.0 instruments and keys; tile ids/polarity added for the pulse.
for _inst in INSTRUMENTS:
    _inst.setdefault('tile', {'nikkei': 'NIKKEI', 'yen': 'USD_JPY'}.get(_inst['key'], _inst['key'].upper()))
    _inst.setdefault('polarity', 'inverted' if _inst['key'] == 'yen' else 'standard')
    _inst.setdefault('band', 0.5 if _inst['key'] == 'yen' else 1.0)
    _inst.setdefault('session', 'fx' if _inst['key'] == 'yen' else 'tse')

COUNTRIES = {
    'japan': {
        'instruments': INSTRUMENTS, 'cache_key': CACHE_KEY, 'code': 'JP',
        'card_label': 'Japan Financial Pulse',
        'source_note': ('Source: Yahoo Finance (^N225, JPY=X), 1-month daily, fetched server-side. '
                        'USD/JPY rising = yen weakening. Market data is context for the stability '
                        'read, not a stability score in itself.'),
    },
    'philippines': {
        'instruments': PH_INSTRUMENTS, 'cache_key': 'asia:market:philippines', 'code': 'PH',
        'card_label': 'Philippines Financial Pulse',
        'source_note': ('Source: Yahoo Finance (PSEI.PS, PHP=X, BZ=F), 1-month daily, fetched '
                        'server-side. USD/PHP rising = peso weakening. PSE session times are '
                        'approximate and do not account for Philippine holidays.'),
    },
    'south_korea': {
        'instruments': KR_INSTRUMENTS, 'cache_key': 'asia:market:south_korea', 'code': 'KR',
        'card_label': 'South Korea Financial Pulse',
        'source_note': ('Source: Yahoo Finance (^KS11, KRW=X, 005930.KS, 000660.KS, 009540.KS), 1-month daily, fetched '
                        'server-side. USD/KRW rising = won weakening. Each tile shows the date of its last session. Korea '
                        'Exchange holidays are not counted. Market data is context, not a stability score.'),
    },
    'australia': {
        'instruments': AU_INSTRUMENTS, 'cache_key': 'asia:market:australia', 'code': 'AU',
        'card_label': 'Australia Financial Pulse',
        'source_note': ('Source: Yahoo Finance (^AXJO, AUDUSD=X, BHP.AX, PLS.AX, LYC.AX, WDS.AX), 1-month daily, fetched '
                        'server-side. AUD/USD rising = stronger Australian dollar. Each tile shows the date of its last session. '
                        'Exchange holidays are not counted. Market data is context, not a stability score.'),
    },
}


# ============================================================
# MARKET STATUS -- computed at response time
# ============================================================
def _session_status(session, now=None):
    now = now or datetime.now(timezone.utc)
    if session == 'tse':        # Tokyo 09:00-11:30, 12:30-15:30 JST (UTC+9)
        local, windows = now.astimezone(timezone(timedelta(hours=9))), [(540, 690), (750, 930)]
        pre, post = (480, 540), (930, 1080)
    elif session == 'krx':      # Seoul 09:00-15:30 KST (UTC+9), no lunch break
        local, windows = now.astimezone(timezone(timedelta(hours=9))), [(540, 930)]
        pre, post = (510, 540), (930, 1080)
    elif session == 'asx':      # Sydney 10:00-16:00, with daylight saving
        try:
            from zoneinfo import ZoneInfo
            local = now.astimezone(ZoneInfo('Australia/Sydney'))
        except Exception:
            local = now.astimezone(timezone(timedelta(hours=10)))
        windows = [(600, 960)]
        pre, post = (420, 600), (960, 1130)
    elif session == 'pse':      # Manila ~09:30-12:00, 13:00-15:00 PHT (UTC+8), approximate
        local, windows = now.astimezone(timezone(timedelta(hours=8))), [(570, 720), (780, 900)]
        pre, post = (540, 570), (900, 1020)
    else:                       # FX / Brent: weekday trading, weekend closed
        return 'open' if now.weekday() < 5 else 'closed'
    if local.weekday() >= 5:
        return 'closed'
    m = local.hour * 60 + local.minute
    if any(a <= m <= b for a, b in windows):
        return 'open'
    if pre[0] <= m < pre[1]:
        return 'pre-market'
    if (len(windows) > 1 and windows[0][1] < m < windows[1][0]) or post[0] < m <= post[1]:
        return 'after-hours'
    return 'closed'


def _aggregate_status(statuses):
    """Same rules as the China / Saudi cards: all-open -> open, all-closed -> closed, mixed -> partial."""
    u = set(statuses)
    if not u:
        return 'closed'
    if u == {'open'}:
        return 'open'
    if u == {'closed'}:
        return 'closed'
    if 'open' in u:
        return 'partial'
    if 'pre-market' in u:
        return 'pre-market'
    if 'after-hours' in u:
        return 'after-hours'
    return 'closed'


def _tier(chg, polarity, band):
    """stress / warning / stable / rally. band = the 'warning' move in %
    (1.0 for equities and oil, 0.5 for a currency, which moves less)."""
    chg = float(chg or 0)
    if polarity == 'inverted':
        chg = -chg
    if chg <= -2 * band:
        return 'stress'
    if chg <= -band:
        return 'warning'
    if chg >= 2 * band:
        return 'rally'
    return 'stable'


def build_financial_pulse(country, instruments_out, now=None):
    """Canonical Financial Pulse Card payload from fetched instruments."""
    cfg = COUNTRIES[country]
    tiles, statuses = {}, []
    for inst in cfg['instruments']:
        q = instruments_out.get(inst['key'])
        status = _session_status(inst['session'], now)
        if not q:
            continue
        statuses.append(status)
        tiles[inst['tile']] = {
            'name':           inst['name'],
            'ticker':         inst['symbol'],
            'value':          q.get('price'),
            'change_pct_24h': q.get('change_pct_1d', 0),
            'change_pct_30d': q.get('change_pct_30d', 0),
            'tier':           _tier(q.get('change_pct_1d', 0), inst['polarity'], inst['band']),
            'polarity':       inst['polarity'],
            'note':           inst['note'],
            'source':         'Yahoo Finance',
            'market_status':  status,
            'timestamp':      q.get('fetched_at'),
            'as_of':          q.get('as_of'),
            'sparkline':      q.get('spark_points') or [],
        }
    return {
        'country':        cfg['code'],
        'card_label':     cfg['card_label'],
        'market_status':  _aggregate_status(statuses),
        'last_refreshed': datetime.now(timezone.utc).isoformat(),
        'tiles':          tiles,
        'tile_order':     [i['tile'] for i in cfg['instruments'] if i['tile'] in tiles],
    }


def _refresh_status(payload, country):
    """Cached payloads get a fresh market_status; prices stay as cached."""
    fp = payload.get('financial_pulse')
    if not isinstance(fp, dict):
        return payload
    sess = {i['tile']: i['session'] for i in COUNTRIES[country]['instruments']}
    st = []
    for k, t in (fp.get('tiles') or {}).items():
        t['market_status'] = _session_status(sess.get(k, 'fx'))
        st.append(t['market_status'])
    fp['market_status'] = _aggregate_status(st)
    return payload


# ============================================================
# LINKAGE (v1.2.0) -- how Seoul has moved next to its neighbours
# ============================================================
LINK_PEERS = [
    # key, name, symbol, same_day: Asian markets trade in the same hours, so the
    # same calendar day is compared. Wall Street closes after Seoul, so it is the
    # PREVIOUS US session that Seoul can have reacted to.
    ('taiex', 'Taiwan (TAIEX)', '^TWII', True),
    ('nikkei', 'Japan (Nikkei 225)', '^N225', True),
    ('hsi', 'Hong Kong (Hang Seng)', '^HSI', True),
    ('spx', 'Wall Street the night before (S&P 500)', '^GSPC', False),
]
LINK_WINDOW = 60          # trading days
LINK_BIG_MOVE = 2.0       # percent: a "big day" in Seoul
LINK_MIN_DAYS = 30


def _daily_returns(symbol):
    """{date: % change from the previous close}, about six months. {} on failure."""
    from urllib.parse import quote as urlquote
    sym = urlquote(symbol, safe='')
    for host in ('query1', 'query2'):
        try:
            r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}",
                             params={'range': '6mo', 'interval': '1d'},
                             headers={'User-Agent': BROWSER_UA}, timeout=TIMEOUT)
            if r.status_code != 200:
                continue
            res = ((r.json().get('chart') or {}).get('result') or [None])[0] or {}
            off = int((res.get('meta') or {}).get('gmtoffset') or 0)
            closes = ((res.get('indicators') or {}).get('quote') or [{}])[0].get('close') or []
            rows = [(datetime.fromtimestamp(ts + off, tz=timezone.utc).date().isoformat(), float(c))
                    for ts, c in zip(res.get('timestamp') or [], closes) if isinstance(c, (int, float)) and c]
            if len(rows) > LINK_MIN_DAYS:
                return {d: (c / p - 1) * 100 for (_, p), (d, c) in zip(rows, rows[1:])}
        except Exception as e:
            print(f"[Asia Market] linkage {symbol} via {host}: {str(e)[:90]}")
    return {}


def _corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    if not sx or not sy:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def _link_word(c):
    c = abs(c)
    return 'very closely' if c >= 0.75 else 'closely' if c >= 0.5 else 'loosely' if c >= 0.25 else 'hardly at all'


def compute_linkage(seoul, peers):
    """Pure: seoul = {date: return}, peers = {key: {date: return}}. None when thin."""
    days = sorted(seoul)[-LINK_WINDOW:]
    if len(days) < LINK_MIN_DAYS:
        return None
    rows = []
    for key, name, _sym, same_day in LINK_PEERS:
        p = peers.get(key) or {}
        pairs = []
        if same_day:
            pairs = [(d, seoul[d], p[d]) for d in days if d in p]
        else:
            pdays = sorted(p)
            for d in days:
                before = [x for x in pdays if x < d]
                if before:
                    pairs.append((d, seoul[d], p[before[-1]]))
        if len(pairs) < LINK_MIN_DAYS:
            continue
        c = _corr([x for _, x, _ in pairs], [y for _, _, y in pairs])
        if c is None:
            continue
        falls = [(x, y) for _, x, y in pairs if x <= -LINK_BIG_MOVE]
        rows.append({
            'key': key, 'name': name, 'same_day': same_day, 'days': len(pairs), 'correlation': round(c, 2), 'word': _link_word(c),
            'big_falls': len(falls), 'fell_too': sum(1 for _, y in falls if y < 0),
            'avg_on_big_falls': round(sum(y for _, y in falls) / len(falls), 2) if falls else None,
        })
    if not rows:
        return None
    last = days[-1]
    asia = [r for r in rows if r['same_day']]
    top = max(asia, key=lambda r: r['correlation']) if asia else None
    spx = next((r for r in rows if r['key'] == 'spx'), None)
    plain = ''
    if top:
        plain = (f"Over the last {top['days']} shared trading days, Seoul has moved most closely with {top['name']}: "
                 f"the two moved together {top['word']} (correlation {top['correlation']}, where 1 is lockstep and 0 is no link).")
        if top['big_falls']:
            plain += (f" On the {top['big_falls']} days the KOSPI fell {LINK_BIG_MOVE:.0f}% or more, {top['name']} fell too on "
                      f"{top['fell_too']} of them.")
    if spx:
        plain += (f" Seoul has followed the night before on Wall Street {spx['word']} (correlation {spx['correlation']})"
                  + (', so a shared US shock explains part of this.' if spx['correlation'] >= 0.25 else '.'))
    return {
        'window_days': len(days), 'from': days[0], 'to': last, 'seoul_last_pct': round(seoul[last], 2), 'rows': rows, 'plain': plain,
        'caveat': ('This shows markets moving together. It does not show that Seoul moved the others: one shock, often a US '
                   'chip or interest-rate story, can hit all of them at once. Where we say Seoul spreads a shock, that is our reading.'),
        'source': 'Yahoo Finance daily closes; Asifah calculation',
    }


def _linkage():
    seoul = _daily_returns('^KS11')
    if not seoul:
        return None
    return compute_linkage(seoul, {k: _daily_returns(sym) for k, _n, sym, _s in LINK_PEERS})


def _korea_read(out):
    """One plain sentence on the KOSPI and the won together (30-day change)."""
    k, w = out.get('kospi'), out.get('won')
    if not (k and w):
        return {'state': 'incomplete', 'text': 'This read needs both the KOSPI and the won, and one is missing right now.'}
    a, b = k['change_pct_30d'], w['change_pct_30d']      # b > 0 = weaker won
    head = f"Over the past month the KOSPI is {'up' if a >= 0 else 'down'} {abs(a):.1f}% and the won is {'weaker' if b >= 0 else 'stronger'} by {abs(b):.1f}% against the dollar. "
    if a <= -3 and b >= 1:
        return {'state': 'money_leaving', 'text': head + 'Shares and currency falling together is the pattern of foreign money leaving.'}
    if a >= 3 and b <= -1:
        return {'state': 'money_arriving', 'text': head + 'Shares and currency rising together is the pattern of foreign money arriving.'}
    if a >= 3 and b >= 1:
        return {'state': 'exporter_lift', 'text': head + 'A weaker won lifts exporters, so part of the share gain may be currency.'}
    if a <= -3 and b <= -1:
        return {'state': 'share_specific', 'text': head + 'Shares fell while the currency held up, which points at the companies rather than the country.'}
    return {'state': 'no_clear_pattern', 'text': head + 'Neither move is large enough to call a pattern.'}


def _australia_read(out):
    """One plain sentence on the ASX 200, the Australian dollar and BHP together (30-day change)."""
    k, w, b = out.get('asx'), out.get('aud'), out.get('bhp')
    if not (k and w) or k.get('change_pct_30d') is None or w.get('change_pct_30d') is None:
        return {'state': 'incomplete', 'text': 'This read needs both the ASX 200 and the Australian dollar, and one is missing right now.'}
    a, c = k['change_pct_30d'], w['change_pct_30d']      # c > 0 = stronger Australian dollar
    head = (f"Over the past month the ASX 200 is {'up' if a >= 0 else 'down'} {abs(a):.1f}% and the Australian dollar is "
            f"{'stronger' if c >= 0 else 'weaker'} by {abs(c):.1f}% against the US dollar. ")
    if c <= -1.5 and b and (b.get('change_pct_30d') or 0) <= -5:
        return {'state': 'china_demand', 'text': head + 'BHP fell too. The dollar and the miners falling together usually means less demand expected from China.'}
    if a <= -3 and c <= -1.5:
        return {'state': 'money_leaving', 'text': head + 'Shares and currency falling together is the pattern of money moving to safer places.'}
    if a >= 3 and c >= 1.5:
        return {'state': 'money_arriving', 'text': head + 'Shares and currency rising together is the pattern of investors willing to take more risk.'}
    return {'state': 'no_clear_pattern', 'text': head + 'Neither move is large enough to call a pattern.'}


# ============================================================
# BUILD
# ============================================================
def build_country_market(country, force=False):
    cfg = COUNTRIES[country]
    if not force:
        cached = _redis_get(cfg['cache_key'])
        if cached and cached.get('financial_pulse'):
            cached['from_cache'] = True
            return _refresh_status(cached, country)

    out = {}
    now_iso = datetime.now(timezone.utc).isoformat()
    for inst in cfg['instruments']:
        q = _fetch_quote(inst['symbol'])
        out[inst['key']] = None if q is None else dict(q, **{
            'name': inst['name'], 'icon': inst['icon'], 'unit': inst['unit'],
            'decimals': inst['decimals'], 'note': inst['note'],
            'symbol': inst['symbol'], 'fetched_at': now_iso,
        })

    live = [k for k, v in out.items() if v]
    payload = {
        'success': bool(live),
        'country': country,
        'instruments': out,
        'live_count': len(live),
        'expected_count': len(cfg['instruments']),
        'missing': [k for k, v in out.items() if not v],
        'financial_pulse': build_financial_pulse(country, out),
        'note': cfg['source_note'],
        'updated_at': now_iso,
        'module_version': __version__,
    }
    if country == 'japan':
        payload['divergence'] = _divergence(out.get('nikkei'), out.get('yen'))
        payload['prose'] = ('Japan\'s financial read requires both instruments. A weak yen flatters '
                            'the Nikkei through exporter earnings, so the index alone cannot separate '
                            'genuine strength from currency effect -- the divergence between them is '
                            'the actual signal.')
    if country == 'south_korea':
        payload['read'] = _korea_read(out)
        try:
            payload['linkage'] = _linkage()
        except Exception as e:
            print(f"[Asia Market] linkage skipped: {str(e)[:120]}")
            payload['linkage'] = None
    if country == 'australia':
        payload['read'] = _australia_read(out)
    if live:
        _redis_set(cfg['cache_key'], payload)
    else:
        print(f"[Asia Market] {country}: all instruments failed -- cache NOT written "
              "(absence-honest: a blank card is a fetch failure, not a quiet market)")
    return payload


def build_japan_market(force=False):
    """v1.0 name, kept for any caller that imports it."""
    return build_country_market('japan', force=force)


# ============================================================
# FLASK
# ============================================================
def register_asia_market_endpoints(app):
    @app.route('/api/asia/market/<country>', methods=['GET'])
    def asia_market_country(country):
        country = (country or '').lower()
        if country not in COUNTRIES:
            return jsonify({'success': False, 'error': f'unknown market {country}',
                            'available': sorted(COUNTRIES)}), 404
        force = request.args.get('force', '').lower() in ('true', '1', 'yes')
        try:
            return jsonify(build_country_market(country, force=force))
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)[:200]}), 500

    @app.route('/debug/asia-market', methods=['GET'])
    def debug_asia_market():
        rows = {}
        for c, cfg in COUNTRIES.items():
            cached = _redis_get(cfg['cache_key']) or {}
            rows[c] = {
                'instruments_registered': [i['symbol'] for i in cfg['instruments']],
                'cache_present': bool(cached),
                'cached_live_count': cached.get('live_count'),
                'cached_missing': cached.get('missing'),
                'has_financial_pulse': bool(cached.get('financial_pulse')),
                'updated_at': cached.get('updated_at'),
            }
        return jsonify({'module': f'asia_market_quotes v{__version__}',
                        'redis_url_set': bool(UPSTASH_REDIS_URL), 'countries': rows})
