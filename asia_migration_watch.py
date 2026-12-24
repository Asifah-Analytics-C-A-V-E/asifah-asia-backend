"""
asia_migration_watch.py -- Asifah Analytics -- Asia backend
v1.0.0 -- 24 December 2026

MIGRATION LANE FOR THE ASIA AND PACIFIC TRACKERS
Rachel, Dec 24 2026: "Add migration" (to the Australia build). This module gives
Australia the same shape of answer that wha_migration_watch.py gives Honduras
(state, reading, latest, year earlier, series, dated facts, source, scope note),
so the two can be read side by side.

WHAT IT READS
  * Net overseas migration, yearly to June: Australian Bureau of Statistics.
    The ABS data service is offline over the holidays (until 9am, 4 Jan 2027,
    Canberra time), so v1.0.0 holds the figures released on 18 Dec 2026 as dated
    facts, labelled as such. A live read can replace them after that.
  * People UNHCR counts as refugees or asylum seekers in Naoero (Nauru) and in
    Australia: read from the shared store that the Middle East backend's
    unhcr_feeds.py already fills once a day. No second scanner, no new calls.
  * Dated reference facts, each with its source. They never set a level.

STATE: rising / steady / falling / unread. These are yearly totals, so a change
of 3% or more counts as movement (the Honduras lane compares single months, which
jump around, and so asks for 50%).

OUTPUT
  GET /api/asia/migration/<country>
Absence-honest: a source that was not read says "unread", never "steady" or zero.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

__version__ = '1.0.0'

MOVE_PCT = 3.0

ABS_PAGE = 'https://www.abs.gov.au/statistics/people/population/overseas-migration'

# Net overseas migration, financial year to June. ABS, released 18 Dec 2026.
SERIES = {
    'australia': {
        'unit': 'people', 'released': '2026-12-18',
        'values': [('2015-16', 206230), ('2016-17', 263350), ('2017-18', 238220), ('2018-19', 241340), ('2019-20', 192700),
                   ('2020-21', -84940), ('2021-22', 207910), ('2022-23', 538340), ('2023-24', 429160), ('2024-25', 301480),
                   ('2025-26', 286410)],
        'source': {'name': 'Australian Bureau of Statistics, Overseas Migration, released 18 Dec 2026', 'url': ABS_PAGE},
        'scope_note': ('Arrivals minus departures of people staying 12 months or more, whatever their visa. Most are students, workers and '
                       'family members. Asylum seekers sent to Naoero are not in this number.'),
    },
}

FACTS = {
    'australia': {
        'as_of': '2026-12-24',
        'lines': [
            ('Naoero (Nauru) is to be paid up to A$2.5 billion over 30 years to take about 350 people whom Australia cannot hold or '
             'deport.', 'AFP, 8 Dec 2026'),
            ('Eight of them had been sent by 6 May 2026, the day the High Court upheld the power to send them.',
             'Human Rights Law Centre, May 2026'),
            ('Offshore processing on the island cost more than A$4.5 billion in the ten years to 2025-26. On average 99 people were '
             'held there in 2024-25.', 'ABC News, from documents released under freedom of information, 20 Dec 2026'),
            ('Germany, Denmark, Austria, Greece and the Netherlands agreed in principle in November 2026 on a similar centre in Rwanda, '
             'aiming for 2027.', 'CBS News, Nov 2026'),
        ],
    },
}

# Which UNHCR reads to show beside each country: (label, store key).
UNHCR_READS = {'australia': [('In Naoero (Nauru)', 'nauru'), ('In Australia', 'australia')]}


def _read_series(slug):
    s = SERIES[slug]
    vals = s['values']
    (yr, latest), (_p, prev) = vals[-1], vals[-2]
    pct = round((latest - prev) * 100.0 / prev, 1) if prev else None
    state = 'steady' if pct is None or abs(pct) < MOVE_PCT else ('rising' if pct > 0 else 'falling')
    peak_y, peak = max(vals, key=lambda v: v[1])
    streak = 0
    for i in range(len(vals) - 1, 0, -1):
        if vals[i][1] < vals[i - 1][1]:
            streak += 1
        else:
            break
    move = '' if pct is None else (', %.0f%% %s than the year before' % (abs(pct), 'higher' if pct > 0 else 'lower'))
    reading = 'Net migration was %s in %s%s.' % (format(latest, ','), yr, move)
    if streak >= 2:
        reading += ' It has fallen %s years in a row' % {2: 'two', 3: 'three', 4: 'four', 5: 'five'}.get(streak, streak)
        reading += ' from a peak of %s in %s.' % (format(peak, ','), peak_y)
    return {'state': state, 'latest_period': yr, 'latest': latest, 'year_earlier': prev, 'change_pct': pct, 'reading': reading,
            'series': [{'period': y, 'value': v} for y, v in vals], 'peak': {'period': peak_y, 'value': peak}, 'unit': s['unit'],
            'data_kind': 'dated', 'released': s['released'], 'source': s['source'], 'scope_note': s['scope_note']}


def country_view(slug, redis_get=None):
    slug = str(slug or '').lower().replace('-', '_')[:32]
    if slug not in SERIES:
        return {'success': False, 'country': slug, 'state': 'unread', 'reading': 'No migration read exists for this country yet.'}
    out = dict({'success': True, 'country': slug, 'version': __version__}, **_read_series(slug))
    out['facts'] = FACTS.get(slug)
    held = []
    for label, key in UNHCR_READS.get(slug, []):
        h = {}
        try:
            h = ((redis_get('unhcr:%s:latest' % key) if redis_get else None) or {}).get('hosted') or {}
        except Exception:
            h = {}
        if h.get('data_year'):
            held.append({'label': label, 'country': key, 'state': 'read', 'year': h['data_year'], 'refugees': h.get('refugees'),
                         'asylum_seekers': h.get('asylum_seekers'), 'total': h.get('total')})
        else:
            held.append({'label': label, 'country': key, 'state': 'unread'})
    out['unhcr'] = {'rows': held, 'source': {'name': 'UNHCR Refugee Data Finder', 'url': 'https://www.unhcr.org/refugee-statistics/'}}
    return out


def migration_read(slug):
    """extra_reads entry for a tracker: stored figures only, no fetch inside a scan."""
    return lambda redis_get: country_view(slug, redis_get)


def register_asia_migration_endpoints(app, redis_get=None):
    from flask import jsonify

    if redis_get is None:
        from asia_rhetoric_engine import redis_get

    @app.route('/api/asia/migration/<country>', methods=['GET'])
    def api_asia_migration_country(country):
        try:
            return jsonify(country_view(country, redis_get))
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)[:200]}), 500

    print('[Asia Migration] v%s route: /api/asia/migration/<country>' % __version__)
