"""Dec 27 2026: leader_voices.py credits words to a leader only when the headline does."""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import leader_voices as LV  # noqa: E402

NOW = datetime(2026, 12, 27, 16, 0, tzinfo=timezone.utc)
SAID = [
    ('trump', "Oil will fall 'very fast', says Trump", True),
    ('trump', 'Trump Says He Will Sign AI Chip Exports Control Bill Despite His Reservations', True),
    ('trump', 'Trump envoy Witkoff says Iran talks to resume', False),
    ('putin', 'Russia could halt gas to Europe now: Putin', True),
    ('putin', 'Kremlin says Putin to discuss gas with Xi', False),
    ('fed_chair', "Fed's Warsh says rate hikes may continue", True),
    ('fed_chair', 'Trump says Warsh should cut rates', False),
    ('china_commerce', "China's commerce ministry spokesperson says rare earth export controls lawful", True),
    ('china_commerce', "India's commerce ministry says chip exports up", False),
]


def test_only_the_speakers_own_words_count():
    for voice, title, want in SAID:
        s = [{'title': title, 'publishedAt': NOW.isoformat(), 'source': {'name': 'Test'}, 'url': 'https://example.org/a'}]
        assert bool(LV.read(voice, s, NOW)) is want, (voice, title)


if __name__ == '__main__':
    test_only_the_speakers_own_words_count()
    print('ALL PASS')
