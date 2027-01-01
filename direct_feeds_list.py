"""
direct_feeds_list.py -- Asifah Analytics, Asia backend
v1.2.0 -- 1 January 2027: South Korea, with Korea Pro as its first outlet of its own
v1.1.0 -- 30 December 2026: outlets that refuse this server are out, others are in their place
v1.0.0 -- 27 December 2026

The free public feeds that direct_feeds.py reads when Google News refuses a search.

Each feed was opened on Dec 27 2026 and checked: it is the outlet's own address, it
had stories of the last few days, and the stories had links and dates. Left out:
sites that refuse automated reading, and sites that refuse this server (HTTP 403).
Dec 30 2026, after three days of feed health: KabulNow answered 14 of 14 checks with no story.

FEEDS
  name    the outlet's own name, as it is counted
  aka     other names for the same outlet, so that it never counts twice
  region  True: the outlet covers many countries, so its headline must name this one
  lang    the feed's language

COUNTRIES
  feeds   read in this order
  words   a story counts only when one of these is in it. Whole words; a * ends an open word.
  local   more words, for the country's own outlets only: names that mean something else abroad
  without phrases to look past, such as "South Sudan" for Sudan
"""

BACKEND = 'asia'

FEEDS = {
    'amu': {'name': 'Amu TV', 'url': 'https://amu.tv/feed/', 'lang': 'en',
        'aka': ('amu.tv',)},
    'afintl': {'name': 'Afghanistan International', 'url': 'https://www.afintl.com/en/feed', 'lang': 'en',
        'aka': ('afintl.com', 'Afghanistan International English')},
    'hasht': {'name': 'Hasht-e Subh', 'url': 'https://8am.media/eng/feed/', 'lang': 'en',
        'aka': ('8am.media', 'Hasht-e Subh Daily', '8AM Media')},
    'arabnewspk': {'name': 'Arab News', 'url': 'https://www.arabnews.pk/rss.xml', 'lang': 'en', 'region': True,
        'aka': ('arabnews.pk', 'arabnews.com', 'Arab News PK', 'Arab News Pakistan')},
    'tribunepk': {'name': 'The Express Tribune', 'url': 'https://tribune.com.pk/feed/pakistan', 'lang': 'en', 'region': True,
        'aka': ('tribune.com.pk', 'Express Tribune')},
    'aje': {'name': 'Al Jazeera', 'url': 'https://www.aljazeera.com/xml/rss/all.xml', 'lang': 'en', 'region': True,
        'aka': ('aljazeera.com', 'Al Jazeera English')},
    'ary': {'name': 'ARY News', 'url': 'https://arynews.tv/feed/', 'lang': 'en', 'region': True,
        'aka': ('arynews.tv', 'ARY NEWS')},
    # Korea Pro and NK News have one publisher: the tracker counts them as one (outlet_names there).
    'koreapro': {'name': 'Korea Pro', 'url': 'https://koreapro.org/feed/', 'lang': 'en',
        'aka': ('koreapro.org', 'KOREA PRO')},
}

COUNTRIES = {
    'afghanistan': {
        'feeds': ['amu', 'afintl', 'hasht', 'arabnewspk', 'tribunepk', 'aje'],
        'words': ['afghan*', 'taliban*', 'kabul', 'kandahar', 'herat', 'mazar-i-sharif', 'jalalabad', 'nangarhar', 'badakhshan',
                  'panjshir', 'kunduz', 'helmand', 'khost', 'paktika', 'paktia', 'haqqani', 'hibatullah',
                  'akhundzada', 'iskp', 'is-k', 'isis-k', 'torkham', 'durand line']},
    'pakistan': {
        'feeds': ['ary', 'arabnewspk', 'aje'],
        'words': ['pakistan*', 'islamabad', 'karachi', 'lahore', 'peshawar', 'quetta', 'balochistan', 'khyber', 'waziristan',
                  'rawalpindi', 'ttp', 'bla', 'ispr', 'munir', 'shehbaz', 'nawaz', 'bilawal'],
        'local': ['ajk']},
    # KBS World is read in every scan (the tracker's own rss_feeds), so it is not here.
    'south_korea': {
        'feeds': ['koreapro', 'aje'],
        'words': ['south korea*', 's. korea*', 's korea*', 'seoul', 'inter-korean', 'korean peninsula', 'lee jae-myung', 'lee jae myung',
                  'kospi', 'kosdaq', 'usfk', 'forces korea', 'camp humphreys', 'demarcation line', 'samsung electronics', 'sk hynix',
                  'hanwha', 'hd hyundai']},
}
