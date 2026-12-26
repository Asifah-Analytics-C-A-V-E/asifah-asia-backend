"""The backend's own wrapper around the shared line reader must accept every argument the
shared reader passes. On Dec 26 2026 it did not, and each line it covers stopped updating.
Run: python tests/test_hub_line_wrapper.py"""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hub_spoke_countries
import hub_spokes

now = datetime.now(timezone.utc)
ITEMS = [
    ('china', 'russia', 'China and Russia sign a gas pipeline deal', 'Reuters'), ('china', 'russia', 'Russia and China hold talks in Moscow', 'AP'),
    ('china', 'taiwan', 'China sends warships near Taiwan as drills begin', 'Reuters'), ('china', 'taiwan', 'China sends warplanes around Taiwan', 'AP'),
    ('dprk', 'south_korea', 'North Korea fires missile toward sea, South Korea says', 'Yonhap'), ('dprk', 'south_korea', 'North Korea threatens South Korea over drills', 'AP')]
for hub, country in sorted({(h, c) for h, c, _t, _o in ITEMS}):
    rows = [{'title': t, 'source': o, 'url': 'https://example.org/' + o, 'published': now.isoformat()} for h, c, t, o in ITEMS if (h, c) == (hub, country)]
    p = hub_spokes.build(hub, country, rows, hostile=country in ('taiwan', 'south_korea'), now=now)
    assert p['items'] >= 1 and p['level'] >= 1, (hub, country, p)
    print('ok', hub, country, 'L%d' % p['level'], p['top_signal'])
