"""
Asifah Analytics -- Asia Signal Matcher v1.1.0
November 2, 2026; v1.1.0 December 24, 2026   (Asia backend; used by every Asia tracker)

v1.1.0 (Dec 24 2026) -- ONLY FRESH, ON-TOPIC NEWS SETS A LEVEL
  China sat at L4 on stories up to a year old, and Taiwan on the words "Han
  Kuang exercise". One phrase in one story, of any age, forced L4. The rules
  that stop this already run on the Africa backend; Asia now uses the same
  files (recency_gate.py and tracker_discipline.py, copied unchanged):
    fresh()            drops stories older than the scan window
    tripwire_outlets() a tripwire needs two outlets, and last year's named
                       drill does not count as this year's
    hold_to_evidence() volume tops out at L2; L3+ needs two outlets at that level
    phrase_in()        whole words: "lac" is not in "Lachit", "isi" is not in "Irish"

WHY THIS EXISTS
  Same defect the Africa trackers had (see africa_signal_matcher.py, Nov 2):
  actor levels come from EXACT PHRASES -- 'china warns japan', 'china coast
  guard vietnam', 'china incursion vanguard' -- that real headlines almost never
  contain word for word:
      "Chinese coast guard ships enter Japan's waters near Senkakus"
      "China water-cannons Philippine boat near Second Thomas Shoal"
  Live /debug read Nov 2 2026, with China's own PLA actor at L4 and Taiwan's
  PLA-pressure actor at L4:
      Japan  china_threat 0, senkaku_intrusion 0, okinawa_pressure 0, dprk_threat 0
      Vietnam china_scs_pressure 0, beijing_coercion 0, maritime_posture 0
  A broken sensor reporting calm.

WHAT IT DOES
  Two-part (co-occurrence) matching: a rule fires when EVERY one of its term
  groups appears in the same headline + summary. English plus Chinese,
  Japanese, Vietnamese and Filipino terms where the trackers fetch them.
  * Text is normalised (lowercase, accents stripped, apostrophes unified).
    Latin terms match whole words; 'stem*' matches a word start. CJK terms
    match as substrings (no word boundaries in those scripts).
  * CORROBORATION: L3+ needs 2+ different outlets at that level; one outlet
    alone tops out at L2. Same rule as the ME and Africa trackers.
  * It only ever RAISES an actor (or vector) level -- max(old, co-occurrence).
    Every raise is recorded: the rule, in plain words, in matched_triggers, the
    headlines in top_articles (marked via='cooccurrence'), and a
    `cooccurrence` report on the payload.

  Two entry points:
    apply_actor_cooccurrence(tracker, articles, actor_results)   -- actor trackers
    vector_cooccurrence(tracker, articles)                        -- India: new
        vectors (china_lac, pakistan_loc, us_pressure) so the Actor Matrix can
        finally read China -> India on the LAC separately from Pakistan.
"""

import re
import unicodedata
from datetime import datetime as _datetime, timezone as _timezone
from urllib.parse import urlparse

import army_toll
import kashmir_words as _K      # Kashmir's places, acts and leaders, one list for two pages
import strike_words as _SW     # who struck: a state, an army, jets, drones
import warning_memory as _WM   # which outlets carried a leader's warning in the last seven days
import old_strikes as _OLD     # a year's total, an answer to criticism or a vow is no new strike
import beijing_reads as _B     # who speaks, bans or drills in a headline on China

MATCHER_VERSION = '1.10.3'   # Jan 1 2027: Pakistan and Afghanistan: a year's total of strikes, an answer to criticism, a vow or a verdict on earlier strikes is no new strike (old_strikes.py). Jan 1 2027: India and Pakistan: a scan remembers for seven days which outlets carried a leader's warning (warning_memory.py). Jan 1 2027: India and Pakistan: "Pakistan warns India" with nobody named counts as the second outlet of that day's leader. Dec 31 2026: level rules for China and Taiwan. Dec 31 2026: China and Taiwan: who speaks, who bans and who drills is read in the headline; a report on last year's drill is no drill (beijing_reads.py). Dec 30 2026: India: a border alone is not tension, fewer troops is not a build-up, last year's US report is no event; Kashmir's words in one list (India and Pakistan). Dec 28 2026: dead militants are not an attack, and ten or more people killed is L4 (Pakistan); gunmen who kill, and a Baloch group's own claim; and a mine blast, a crash or a fire is not an attack (Pakistan)


# ----------------------------------------------------------------------------
# NORMALISATION + MATCHING
# ----------------------------------------------------------------------------
def norm(text):
    t = str(text or '').replace('’', "'").replace('‘', "'").replace('ʼ', "'")
    t = unicodedata.normalize('NFKD', t)
    t = ''.join(c for c in t if not unicodedata.combining(c))
    t = unicodedata.normalize('NFC', t).lower()      # v1.1.0: put Korean syllables back together
    # 'South China Sea' / 'East China Sea' are places, not the actor China.
    t = t.replace('south china sea', 'southchinasea').replace('east china sea', 'eastchinasea')
    return t


_NONLATIN = re.compile(r'[؀-ۿ぀-ヿ㐀-鿿가-힯]')
_RX = {}


def _term_rx(term):
    rx = _RX.get(term)
    if rx is None:
        t = norm(term)
        if _NONLATIN.search(t):
            rx = re.compile(re.escape(t))
        elif t.endswith('*'):
            rx = re.compile(r'(?<![a-z0-9])' + re.escape(t[:-1]))
        else:
            rx = re.compile(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])')
        _RX[term] = rx
    return rx


def has_any(ntext, terms):
    for t in terms:
        if hasattr(t, 'search'):                    # a pattern, for word order: "gunmen kill"
            hit = t.search(ntext)
            if hit:
                return hit.group(0)[-60:]
        elif _term_rx(t).search(ntext):
            return t
    return None


# ----------------------------------------------------------------------------
# THE SHARED DISCIPLINE (v1.1.0) -- same rules as the Africa backend
# ----------------------------------------------------------------------------
SCAN_WINDOW_DAYS = 7
_ASCII_ONLY = re.compile(r'^[\x00-\x7f]+$')
_PHRASE_RX = {}


def phrase_in(phrase, text):
    """True when `phrase` appears in lower-cased `text` as words, not as a
    fragment. The last word may carry an ending when it is long enough to be
    safe ('pakistan' finds 'pakistani'); a short one must stand alone ('pla'
    does not find 'place'). Other scripts match as written."""
    if not phrase:
        return False
    if not _ASCII_ONLY.match(phrase):
        return phrase in text
    rx = _PHRASE_RX.get(phrase)
    if rx is None:
        last = re.split(r'[^a-z0-9]+', phrase.strip())[-1]
        tail = '' if len(last) >= 5 else r"(?:s|ian|ians)?(?![a-z0-9])" if len(last) == 4 else r'(?![a-z0-9])'
        rx = re.compile(r'(?<![a-z0-9])' + re.escape(phrase) + tail)
        _PHRASE_RX[phrase] = rx
    return bool(rx.search(text))


# A tracker's phrase list ('north korea fired', 'pakistan airstrike afghan') was
# read letter for letter, and headlines are never written that way. loose_in()
# asks for the same words, in any order and with their usual endings, inside ONE
# headline or sentence. Phrases that turn on a small word (no, not, without)
# stay literal.
_UNITS = [(re.compile(r'\b(?:n\.? ?korean?s?|north koreans?|north korea|dprk|pyongyang)\b'), 'NKOREA'),
          (re.compile(r'\b(?:s\.? ?koreans?|s\.? ?korea|south koreans?|south korea|seoul)\b'), 'SKOREA'),
          (re.compile(r'\b(?:china|chinese|beijing)\b'), 'CHINA'), (re.compile(r'\b(?:russian?s?|moscow|kremlin)\b'), 'RUSSIA'),
          (re.compile(r'\b(?:japan|japanese|tokyo)\b'), 'JAPAN'),
          (re.compile(r'\bpakistani?s?\b'), 'PAKISTAN'), (re.compile(r'\bafghans?\b|\bafghanistan\b'), 'AFGHAN'),
          (re.compile(r'\biranians?\b|\biran\b|\btehran\b'), 'IRAN'),
          (re.compile(r'\bair ?strikes?\b'), 'airstrike'), (re.compile(r'\bkim jong[ -]un\b'), 'kim jong un'),
          (re.compile(r'\bkim yo[ -]jong\b'), 'kim yo jong')]
_LITERAL = re.compile(r'\b(?:no|not|without|with|by|a|of|to|has|did|out|up)\b')
_LOOSE = {}


def units_of(title, body=''):
    """The headline and each sentence of the text, ready for loose_in()."""
    t = re.sub(r'<[^>]+>', ' ', str(body or ''))[:900]
    raw = [str(title or '')] + re.split(r'(?<=[.!?])\s+|\n+', t)
    out = []
    for u in raw:
        u = norm(u)
        if len(u) < 8:
            continue
        for rx, word in _UNITS:
            u = rx.sub(word, u)
        out.append(u)
    return out


def loose_in(phrase, units):
    rxs = _LOOSE.get(phrase)
    if rxs is None:
        p = norm(phrase)
        for rx, word in _UNITS:
            p = rx.sub(word, p)
        words = [p] if (_NONLATIN.search(p) or _LITERAL.search(p)) else re.split(r"[^A-Za-z0-9'\-]+", p)
        rxs = []
        for w in [w for w in words if w]:
            if _NONLATIN.search(w):
                rxs.append(re.compile(re.escape(w)))
                continue
            root = re.sub(r'(?:ing|ed|es|s)$', '', w) if (len(w) > 4 and w.islower() and ' ' not in w) else w
            tail = r"(?:e|es|ed|ing|s|er|ers|ment)?" if root != w or (w.islower() and len(w) > 3) else ''
            rxs.append(re.compile(r'(?<![A-Za-z0-9])' + re.escape(root) + tail + r'(?![A-Za-z0-9])'))
        _LOOSE[phrase] = rxs
    return bool(rxs) and any(all(rx.search(u) for rx in rxs) for u in units)


def fresh_url(url, days=SCAN_WINDOW_DAYS):
    """A Google News search URL that asks for this week only. Google sorts by
    relevance, so without it most of the 15 to 20 items read are months old.
    Same number of fetches."""
    m = re.match(r'(https?://news\.google\.com/rss/search\?(?:[^#]*&)?q=)([^&#]*)(.*)$', str(url or ''))
    if not m or 'when:' in m.group(2) or 'when%3A' in m.group(2):
        return url
    return '%s%s+when:%dd%s' % (m.group(1), m.group(2), days, m.group(3))


def fresh(articles, tracker, days=SCAN_WINDOW_DAYS):
    """(articles inside the window, stats). recency_gate.filter_recent, the
    shared rule: older than the window plus a day is dropped, undated is kept
    and counted. Fails open."""
    try:
        from recency_gate import filter_recent
        for a in articles:
            if not a.get('published'):
                a['published'] = str(a.get('publishedAt') or '')
        kept, stats = filter_recent(articles, days)
        print('[%s] recency gate: %d kept, %d too old, %d undated' % (
            tracker, stats['kept'], stats['dropped_stale'], stats['undated_kept']))
        return kept, stats
    except Exception as e:
        return articles, {'error': 'recency gate failed open: %s' % str(e)[:100]}


def _past_event(phrase, text, now=None):
    """The text tells of an earlier year: an anniversary, or a named drill with
    last year's date on it ('Justice Mission 2025')."""
    from datetime import datetime, timezone
    year = (now or datetime.now(timezone.utc)).year
    try:
        from tracker_discipline import historical
        if historical(text):
            return True
    except Exception:
        pass
    for m in re.finditer(re.escape(phrase) + r"[\s\-'\u2019\u201d\"]*(?:exercises?|drills?)?[\s\-]*(20\d\d)", text):
        if int(m.group(1)) < year:
            return True
    return bool(re.search(r'\b%d\s+%s' % (year - 1, re.escape(phrase)), text))


def tripwire_outlets(phrase, articles, fold=None):
    """The outlets carrying a tripwire phrase as this week's news. The phrase
    may force a level only when there are two or more of them."""
    fold = fold or (lambda t: (t or '').lower())
    want, out = fold(phrase), set()
    for a in articles:
        text = fold('%s %s' % (a.get('title') or '', a.get('description') or ''))
        if phrase_in(want, text) and not _past_event(want, text):
            out.add(outlet_of(a))
    out.discard('unknown')
    return out


def hold_to_evidence(level, hits, tripwire=False):
    """Hold a summed level to what the stories say (the house rule: volume tops
    out at L2, and L3 or higher needs two outlets at that level).
    hits: every scored story, each with 'level', 'title' and 'source'."""
    if level <= 2:
        return min(level, max([h.get('level') or 0 for h in hits] + [0])) if hits else level
    for lv in range(level, 2, -1):
        if len({outlet_of(h) for h in hits if (h.get('level') or 0) >= lv}) >= 2:
            return lv
    return max(4 if tripwire else 0, min(2, max([h.get('level') or 0 for h in hits] + [0])))


def outlet_of(a):
    title = str(a.get('title') or '')
    if ' - ' in title:
        tail = title.rsplit(' - ', 1)[1].strip()
        if 0 < len(tail) <= 60:
            return tail.lower()
    src = a.get('source')
    if isinstance(src, dict):
        src = src.get('name')
    src = str(src or '').strip()
    if src and not src.lower().startswith(('gnews:', 'googlenews', 'gdelt')):
        return src.lower()
    host = urlparse(str(a.get('url') or '')).netloc.lower().replace('www.', '')
    return host or 'unknown'


def headline_of(a):
    """The headline without the publisher's name: "US, China extend trade truce -
    Pajhwok Afghan News" says nothing about Afghanistan."""
    title = str(a.get('title') or '')
    if ' - ' in title:
        head, tail = title.rsplit(' - ', 1)
        if head.strip() and 0 < len(tail.strip()) <= 60:
            return head
    return title


_ASKING = re.compile(r"^(could|would|might|may|will|can|should|what if|is|are|how)\b.*\?|\?\s*$", re.I)
_MAYBE = re.compile(r"\b(could|would|might|may|if|scenario\w*|wargam\w*|war game\w*|simulat\w*|prepar\w*|plan|plans|planning|"
                    r"fear\w*|warn\w*|risk\w*|drill\w*|exercise\w*|rehears\w*|hypothetical\w*|"
                    r"anniversary|years ago|history)\b", re.I)


def asking(a):
    """The headline asks whether something could happen: "Could China blockade Taiwan?" """
    return bool(_ASKING.search(headline_of(a).strip()))


def outlets_reporting(actor_results, actor_keys, phrases):
    """Outlets whose HEADLINE says one of the phrases as a thing that happened. Questions,
    warnings, drills and what-ifs are left out. Red lines read this: Dec 24 2026, one think-tank
    piece titled "Could China Blockade Taiwan?" had put "PLA Announces Active Blockade" on the page."""
    out = set()
    for aid in actor_keys:
        for a in (actor_results.get(aid) or {}).get('top_articles', []) or []:
            head = headline_of(a)
            if asking(a) or _MAYBE.search(head):
                continue
            nt = norm(head)
            if any(phrase_in(p, nt) for p in phrases):
                out.add(outlet_of(a))
    return out


def _text(a):
    head, full = headline_of(a), str(a.get('title') or '')
    body = re.sub(r'<[^>]+>|https?://\S+', ' ', f"{a.get('description', '') or ''} {a.get('content', '') or ''}")
    if head != full:                              # feeds repeat the publisher after the headline in the body
        body = body.replace(full.rsplit(' - ', 1)[1].strip(), ' ')
    return re.sub(r'<[^>]+>|https?://\S+', ' ', head) + ' ' + body


# An accident (Dec 28 2026). "Pakistan coal mine explosion kills at least 32 miners" and "Seven navy
# personnel martyred in Balochistan bus accident" had read as attacks: the rules saw a place, a death
# and the word "mine" or "soldiers". The words below are matched in lower-case text from norm().
_ACCIDENT = re.compile(
    r"\baccident(?:s|al|ally)?\b|\bmishaps?\b|\bcrash(?:es|ed)?\b|\bcollisions?\b|\bcollid\w*\b|\boverturn\w*\b|\bturn(?:s|ed) turtle\b|\bderail\w*\b|\bcapsiz\w*\b|\bdrown\w*\b|"
    r"\b(?:plung\w*|falls?|fell|veer\w*|skid\w*) (?:\w+ ){0,2}?(?:into|down|off) (?:an? |the )?(?:\w+ )?(?:ravine|gorge|ditch|valley|river|canal|well|road|bridge|cliff|nullah)\b|"
    r"\b(?:forest|bush|house|home|building|market|shop|factory|warehouse|depot|hospital|school|hotel|prison|camp|mill|bus|coach|van|car|truck|vehicle|tanker|train|boat|ship|plaza|mine) fires?\b|"
    r"\bfire at\b|\bfires? (?:in|aboard|inside|hits?|kills?|killed|guts?|engulfs?|destroys?|sweeps?|rips?|erupts?|breaks? out|broke out)\b|\b(?:catch(?:es)?|caught|on) fire\b|\bin(?:to)? flames\b|\bblaze\b|\binferno\b|"
    r"\b(?:gas|methane|cylinder|lpg|boiler)\b(?: \w+)? (?:explosion|blast|leak\w*|build-?up)\b|\bcarbon monoxide\b|\bsuffocat\w*\b|\belectrocut\w*\b|\bshort[- ]circuit\w*\b|\blightning\b|\bstampedes?\b|"
    r"\b(?:coal|chromite|marble|gold)[ -]?(?:mines?|pits?|field)\b[^.;]{0,30}\b(?:blasts?|explo\w*|collaps\w*|cave-?ins?|disaster|tragedy|flood\w*)\b|\b(?:blasts?|explosions?|collaps\w*|cave-?in|disaster) (?:at|in|inside|of) (?:an? |the )?(?:\w+ ){0,2}?(?:coal|chromite|marble|gold)?[ -]?(?:mines?|pits?|colliery)\b|"
    r"\bmine (?:blast|explosion)\b(?=.*\b(?:miners?|coal|labou?rers|workers|colliers|trapped)\b)|\b(?:miners?|coal|labou?rers|workers|colliers|trapped)\b.*\bmine (?:blast|explosion)\b|"
    r"\b(?:mines?|pit|quarry|tunnel|well|roof|wall|bridge|dam|building|house|school)\b(?: \w+)?[ ,-]+(?:partial(?:ly)? )?(?:collaps\w*|cave-?ins?|caves? in)\b|\bcollaps\w* of (?:an? |the )?(?:\w+ ){0,2}?(?:mine|pit|quarry|tunnel|well|roof|wall|bridge|dam|building|house|school)\b|"
    r"\b(?:landslides?|mudslides?|avalanches?|flash floods?|floods?|earthquakes?|quake|heat ?waves?|cyclone|(?:rain|sand|dust|wind|snow|thunder)-?storms?|torrential rains?)\b|"
    r"\bcauses? (?:of (?:\w+ ){1,4})?(?:is |are |was |remains? |still |yet )*(?:unknown|unclear|undetermined|under investigation|not (?:yet )?(?:known|clear))\b|\bunknown causes?\b")
# Who did it. One of these words beside the accident keeps the attack.
_DONE_BY = re.compile(
    r"\battack(?:s|ed|ers?|ing)?\b|\bassail\w*\b|\bassault\w*\b|\bambush\w*\b|\braid(?:s|ed|ers|ing)?\b|\bbomb\w*\b|\bied\b|\bexplosive (?:devices?|vests?)\b|\bland ?mines?\b|\bsuicide\b|\bgrenades?\b|\brockets?\b|\bmissiles?\b|\b(?:air ?|drone )strikes?\b|\bshell(?:s|ed|ing)\b|"
    r"\bgunm[ae]n\b|\bgunfire\b|\bgun ?(?:battle|fight)\w*\b|\bmilitants?\b|\bterroris\w*\b|\binsurgents?\b|\bseparatists?\b|\brebels?\b|\b(?:armed|unidentified|unknown) (?:men|persons|motorcyclists|assailants|suspects|groups?)\b|\b(?:bla|blf|bra|brg|ttp|iskp|isis|islamic state|baloch liberation army|baloch liberation front|tehreek-e-taliban|taliban)\b|"
    r"\bshoot(?:s|ing|out)?\b|\bshot (?:dead|at|by|down|and)\b|\bfiring\b|\bgunned\b|\b(?:open(?:s|ed|ing)?|exchang\w*(?: of)?|under|cross|sniper) fire\b|\b(?:troops|soldiers?|police|army|forces|guards?|men) (?:\w+ )?fires? (?:at|on|in|into)\b|"
    r"\bclaim\w* responsibility\b|\bhijack\w*\b|\bmassacres?\b|\bclash(?:es|ed)?\b|\barson\w*\b|\btorch(?:ed|es|ing)\b|\bset(?:s|ting)? (?:[\w'-]+ ){0,4}?(?:fire to|on fire|ablaze|alight)\b|\bsabotage\w*\b|\bblow(?:s|n)? up\b|\bblew up\b|\b(?:blast|explosion) (?:targets?|targeting|hits?|derails?)\b|\bderail\w* (?:\w+ ){0,2}?(?:after|by|in|following) (?:an? |the )?(?:\w+ )?(?:explosion|blast)\b|\btarget(?:s|ed|ing)\b")
_NO_ATTACK = re.compile(
    r"\b(?:no|not|without)\b(?:[ -]+(?:an?|any|the|of|to|by|signs?|evidence|linked|related|caused|result|act|suspected))*[ -]+(?:attacks?|bombs?|bombing|terror\w*|sabotage|arson|militants?)\b(?:,? (?:is |was )?suspected)?|"
    r"\brul(?:es?|ed|ing) out (?:\w+ ){0,3}?(?:attacks?|terror\w*|sabotage|arson|bomb\w*)\b")
_CLAIMED = re.compile(r"(?<!no group )(?<!no one )(?<!nobody )(?<!not )(?<!no group has )(?<!no one has )(?<!nobody has )(?<!has not )(?<!yet to )\bclaim(?:s|ed)? responsibility\b")


def an_accident(nhead, ntext=''):
    """The headline tells of a mine blast, a crash, a fire or a flood and names nobody who caused it.
    A claim of responsibility in the summary also makes it an attack. Both texts come from norm()."""
    def said(text):
        t = _NO_ATTACK.sub(' ', re.sub(r"\bcease-?\s?fires?\b", ' ', text))
        c = _SW.clean(t)
        return bool(_ACCIDENT.search(t)), bool(_DONE_BY.search(c)) or _SW.acted(c)
    accident, done_by = said(nhead)
    if done_by or _CLAIMED.search(ntext):
        return False
    return accident or said(ntext) == (True, False)     # "Death toll rises to 34": the summary says of what


# Pakistan's Baloch armed groups (Dec 28 2026). The short names mean other things too (a BLA is also a
# drug license), so the rules below ask for a place or an attack word beside them.
_GROUP = (r"(?:bla|blf|brg|baloch(?:istan)? liberation (?:army|front)|baloch republican (?:guards?|army)|majeed brigade|"
          r"baloch (?:separatists?|militants?|insurgents?|rebels?|armed groups?|fighters))")
_CLAIM = re.compile(r"\b" + _GROUP + r"\b(?: \([^)]{1,12}\))?(?: (?:has|have|had|also|again|group|spokes\w+|fighters|militants))* "
                    r"(?:claim(?:s|ed|ing)?|says?|said|announc\w+|(?:takes?|took|taken) responsibility|releas\w+ (?:\w+ )?(?:video|footage))\b"
                    r"|\b(?:claims?|says?|said|according to|claimed by) (?:the )?(?:banned |outlawed )?" + _GROUP + r"\b")
_DEED = re.compile(r"\b(?:kill(?:s|ed|ing)?|dead|deaths?|attack(?:s|ed)?|bomb\w*|blasts?|explosions?|ambush\w*|hijack\w*|raid(?:s|ed)?|shot|gunm[ae]n|storm(?:s|ed)?)\b")

# "BLA says Pakistani forces killed ten" accuses the army. It is not an attack by the group.
_ACCUSES = re.compile(r"\b(?:claims?|says?|said|claimed) (?:that )?(?:the )?(?:pakistan(?:i|'s)?|islamabad's|state|occupying) ?(?:army|forces|troops|military|jets|drones?|agencies|air force|police)?(?: \w+){0,2}? "
                      r"(?:kill(?:s|ed)?|attack(?:s|ed)?|bomb(?:s|ed)?|abduct\w*|raid(?:s|ed)?|struck|strikes|shell(?:s|ed)?)\b(?! (?:in|by|as|during|near|after)\b)(?!\s*(?:[,.;:]|$))")


def a_claim(nhead):
    """The headline tells what a Baloch armed group says that it did: "BLA claims 19 attacks", "35 soldiers killed,
    says BLA". Not a claim: "Blast kills 20 in Quetta, BLA claims responsibility" also tells the attack itself."""
    hit = _CLAIM.search(nhead)
    if not hit:
        return False
    if re.match(r"(?:says?|said|claims?|according)\b", hit.group(0)):
        return True                                 # "..., says BLA": the whole headline is the group's word
    return not _DEED.search(nhead[:hit.start()])


# "Gunmen kill 11 coal miners" had read as nothing: the rules knew "killed" and "kills" only. The attackers have to
# do it. "Security forces kill 20 terrorists" is an army raid, and it stays out.
_KILLERS = re.compile(r"^(?:(?!\b(?:forces|troops|soldiers|army|police|ctd|rangers|coal mines?)\b(?! (?:says?|said|confirms?)\b)).)*?"
                      r"\b(?:gunm[ae]n|militants|separatists|insurgents|terrorists|rebels|(?:armed|unidentified|unknown) (?:men|assailants|persons|attackers)|"
                      r"attackers|assailants|fighters|ttp|pakistani taliban|" + _GROUP + r")(?: [\w'-]+){0,4}? (?:kill|shoot dead|gun down|massacre)\b", re.S)
# A group's own media repeats the group. It does not confirm it.
_OWN_CHANNEL = re.compile(r"hakkal|zrumbesh|\bash[ou]b\b|baloch ?liberation|baloch ?republican|\b(?:bla|blf|brg)\b|bla_?(?:official|media)|majeed ?brigade", re.I)



def _copies(a, b):
    """Two headlines that are one text on two sites: the same letters, or nearly the same words."""
    a, b = (re.findall(r"[a-z0-9]+", norm(x)) for x in (a, b))
    if ''.join(a) == ''.join(b):
        return True
    sa, sb = set(a), set(b)
    return min(len(sa), len(sb)) >= 6 and len(sa & sb) >= 0.75 * len(sa | sb)


def _which_group(nhead):
    hit = re.search(r"\b" + _GROUP + r"\b", nhead)
    g = hit.group(0) if hit else ''
    for short, words in (('bla', 'liberation army'), ('blf', 'liberation front'), ('brg', 'republican guard')):
        if g == short or words in g:
            return short
    return 'other'


def claim_sources(articles):
    """How many sources carry one group's own claim, at best. One agency's text on three sites is one source, a group's
    own channel is none, and the claims of two groups do not confirm each other."""
    best = 0
    items = [(headline_of(a), outlet_of(a)) for a in articles]
    items = [(h, o, _which_group(norm(h))) for h, o in items if a_claim(norm(h)) and not _OWN_CHANNEL.search(o)]
    for g in {i[2] for i in items}:
        texts = []                                  # one entry a text: the outlets that carry it
        for h, o, _ in (i for i in items if i[2] == g):
            same = [t for t in texts if any(_copies(h, x) for x in t[0])]
            for t in same:
                texts.remove(t)
            texts.append(([h] + [x for t in same for x in t[0]], {o}.union(*[t[1] for t in same])))
        # Two texts count as two sources only when two outlets carry them.
        best = max(best, min(len(texts), len(set().union(*[t[1] for t in texts]))))
    return best


def _R(name, level, groups, exclude=None, title=False, attack=False, told=None, by_group=False, victims=False, needs=None):
    """title=True: the headline itself has to say it. Used for rules at L4 and up
    where an article's body often names the same words about another story.
    attack=True: the rule reads an attack, so an accident does not fire it.
    told: 'fact' leaves out a headline that is only an armed group's claim, 'claim' reads nothing else.
    by_group=True: the group has to be the attacker, so its own dead do not fire it (army_toll.py).
    victims=True: the rule counts the dead, and dead militants are not among them.
    needs: a test that the headline has to pass, such as "China is the one that bans" (beijing_reads.py)."""
    return {'name': name, 'level': level, 'groups': groups, 'exclude': exclude or [], 'title': title, 'attack': attack,
            'told': told, 'by_group': by_group, 'victims': victims, 'needs': needs}


def fire_rules(ntext, rules, ntitle=None):
    body = ntext
    for r in sorted(rules, key=lambda x: -x['level']):
        ntext = ntitle if (r.get('title') and ntitle) else body
        if r.get('by_group'):
            ntext = army_toll.without_fighters(ntext, mixed=False)
        elif r.get('victims'):
            ntext = army_toll.without_fighters(ntext)
        if r.get('exclude') and has_any(ntext, r['exclude']):
            continue
        if r.get('attack') and an_accident(ntitle or body, body):
            continue
        if r.get('told') and a_claim(ntitle or body) != (r['told'] == 'claim'):
            continue
        if r.get('needs') and not r['needs'](ntitle or body):
            continue
        hits = []
        for g in r['groups']:
            h = has_any(ntext, g)
            if not h:
                break
            hits.append(h)
        else:
            if r['name'] == 'baloch_attack' and ARMY_OPS[0] in r['exclude'] and _FORCES_AMBUSH.search(ntitle or body):
                _shadow_ambush(ntitle or body)
            return r['level'], r['name'], hits
    return 0, None, None


def _shadow_ambush(text):
    """Shadow only (shadow_count.py): the army's own ambush fired the Balochistan attack rule."""
    try:
        import shadow_count
        shadow_count.note('ambush', rule='baloch_attack', headline=str(text)[:160])
    except Exception:
        pass


def corroborated_level(levels_by_outlet):
    for L in range(5, 0, -1):
        n = sum(1 for v in levels_by_outlet.values() if v >= L)
        if n >= (2 if L >= 3 else 1):
            return L
    return 0


# ----------------------------------------------------------------------------
# SHARED TERM SETS
# ----------------------------------------------------------------------------
CN = ['china', 'chinese', 'beijing', 'pla', "people's liberation army", 'prc', 'xi jinping', 'ccg',
      'china coast guard', 'chinese coast guard', 'maritime militia', 'chinese navy', 'plan',
      '中国', '中國', '解放军', '解放軍', '北京', '海警', 'trung quoc', 'trung quốc', 'tsina']
# China as the actor doing something physical. Bare 'china' is too loose for
# L3+ physical rules: "Japan drills to counter China" is not a Chinese drill.
CN_ACT = ['chinese', "china's", 'pla', "people's liberation army", 'ccg', 'china coast guard',
          'maritime militia', 'plan', 'china sends', 'china deploys', 'china dispatch*', 'china flies',
          'china sails', 'china conducts', 'china launches', 'china holds', 'china stages', 'china fires',
          'china rams', 'china blocks', 'china water-cannons', 'china water cannons', 'china seizes',
          'china harasses', 'china swarms', 'china survey*', 'china encircl*', 'china blockade*',
          '中国海警', '解放军', '解放軍', '海警', 'trung quoc', 'tsina']
WEATHER = ['typhoon*', 'storm*', 'flood*', 'landslide*', 'earthquake*', 'tsunami', 'cyclone*', 'monsoon',
           'capsiz*', 'missing at sea', 'heat wave', 'bagyo']
JP = ['japan', 'japanese', 'tokyo', 'jsdf', 'self-defense force*', 'self-defence force*', 'senkaku*',
      'okinawa', 'ryukyu', 'yonaguni', 'ishigaki', 'miyako', 'nansei', 'kyushu', 'hokkaido', '日本', '尖閣', '沖縄']
TW = ['taiwan', 'taiwanese', 'taipei', 'taiwan strait', 'lai ching-te', 'roc', 'kinmen', 'matsu', 'penghu',
      '台湾', '台灣', '台海']
VN = ['vietnam', 'vietnamese', 'hanoi', 'viet nam', 'việt nam', 'vanguard bank', 'tu chinh', 'tư chính']
PH = ['philippines', 'philippine', 'filipino', 'filipinos', 'manila', 'marcos', 'pilipinas', 'pinoy']
WPS = ['west philippine sea', 'scarborough', 'bajo de masinloc', 'panatag', 'second thomas', 'ayungin',
       'sierra madre', 'sabina', 'escoda', 'thitu', 'pag-asa', 'reed bank', 'recto bank', 'iroquois reef',
       'sandy cay', 'whitsun', 'julian felipe', 'huangyan', 'ren\'ai', 'xianbin', 'spratly', 'spratlys',
       '黄岩岛', '仁爱礁', '仙宾礁']
SCS = ['south china sea', 'east sea', 'bien dong', 'biển đông', 'spratly', 'spratlys', 'paracel*', 'truong sa',
       'trường sa', 'hoang sa', 'hoàng sa', '南海', '西沙', '南沙']
US = ['united states', 'u.s.', 'us forces', 'us military', 'us navy', 'american', 'washington', 'pentagon',
      'hegseth', 'trump', 'rubio', 'indopacom', 'indo-pacific command', '7th fleet', 'seventh fleet']
NK = ['north korea', 'north korean', 'dprk', 'pyongyang', 'kim jong un', 'kim yo jong', '北朝鮮', '북한', '朝鲜']
# A launch is a launch verb beside the missile, in the same clause: "fires ballistic missile", "missile test".
# "Missile units on combat alert" has no launch verb; "fires missile, Seoul says it will respond" keeps its launch,
# so words such as will, could or Russia elsewhere in the title do not cancel it (Dec 30 2026).
# A plan, a warning or a threat is no launch ("may launch", "plans to launch", "will fire if provoked"), and neither is
# a drill against missiles ("South Korea launches drill against North Korean missiles") (Dec 30 2026).
NK_LAUNCH = [re.compile(r"(?<![a-z])(?<!may )(?<!might )(?<!could )(?<!will )(?<!would )(?<!to )(?<!can )(?<!ready )(?<!preparing )"
                        r"(?:fire[sd]?|firing|launch(?:es|ed|ing)?|test-fir(?:e[sd]?|ing)|test-launch\w*|lobs?|shoots?)"
                        r"(?:\s+(?!drills?\b|exercises?\b|against\b|defen[cs]e\b|intercept\w*)[\w.-]+){0,5}?\s+(?:missile|icbm|ballistic|rocket|projectile)"),
             re.compile(r"(?:missile|icbm|rocket|projectile)s?(?:\s+[\w-]+)?\s+(?:launch(?:ed)?|tests?|test-fired|fired|fell|falls|landed|lands|flies|flew|splashed down)(?![a-z])")]
RU = ['russia', 'russian', 'moscow', 'kremlin']
IND = ['india', 'indian', 'new delhi', 'delhi', 'modi', 'jaishankar', 'rajnath', 'indian army']
PAK = ['pakistan', 'pakistani', 'islamabad', 'rawalpindi', 'shehbaz', 'munir', 'ispr', 'pakistan army']

KINETIC_SEA = ['ram', 'rams', 'rammed', 'ramming', 'water cannon*', 'water-cannon*', 'collid*', 'collision',
               'laser*', 'boarded', 'boarding', 'seiz*', 'flares', 'injur*', 'assault*', 'opened fire',
               'warning shot*', 'blockade*', 'blocked', 'blocking', 'sideswip*']
GRAY = ['coast guard', 'ccg', 'militia', 'warship*', 'vessel*', 'ships', 'incursion*', 'intru*', 'harass*',
        'dangerous', 'swarm*', 'shadow*', 'survey ship*', 'survey vessel*', 'territorial waters',
        'contiguous zone', 'loiter*', 'anchored', 'tail*']
JOINT = ['joint patrol*', 'joint exercise*', 'joint drill*', 'joint sail*', 'cooperation agreement', 'hotline']
AIR = ['aircraft carrier', 'carrier', 'bomber*', 'drone*', 'fighter*', 'jets', 'warplane*', 'sortie*', 'adiz',
       'airspace', 'scramble*', 'radar lock', 'lock-on', 'transit*', 'passage']
WORDS = ['warn*', 'condemn*', 'protest*', 'summon*', 'threat*', 'retaliat*', 'demand*', 'oppose*', 'provocat*',
         'slam*', 'accus*', 'vow*', 'rebuk*', 'lodg*']
# Dec 26 2026: 'import*' also matched "important", so a professor's "important role" read as pressure.
ECON = ['ban', 'bans', 'banned', 'banning', 'restrict*', 'tariff*', 'sanction*', 'export control*', 'export ban', 'rare earth*', 'halt*',
        'suspend*', 'boycott*', 'travel advisory', 'customs', 'anti-dumping', 'unreliable entity', 'import', 'imports', 'imported', 'importing', 'importer*']

# v1.1.0: a suspended SENTENCE, a tariff truce and a virus notice are not economic pressure.
NOT_ECON = ['suspended sentence', 'suspended jail', 'suspended prison', 'suspended term', 'jail term', 'prison term',
            'truce', 'lifts ban', 'lifted ban', 'lifts tariff*', 'eases', 'eased', 'resumes imports', 'mers', 'virus',
            'outbreak', 'comicomment']
# v1.1.0: Beijing announcing an operation around Taiwan is pressure in itself (Dec 24 2026).
CN_ACT = CN_ACT + ['beijing launches', 'beijing sends', 'beijing stages', 'beijing conducts', 'beijing deploys',
                   'beijing holds', 'china has launched', 'china launched', 'china begins', 'china starts']
_OPERATION = ['maritime operation', 'maritime operations', 'enforcement operation*', 'maritime enforcement',
              'law enforcement operation*', 'special operation', 'special maritime operation', 'maritime drill*',
              '海上专项行动', '海上專項行動', '专项执法行动', '專項執法行動']
_FEWER = ['sorties down', 'taiwan down', 'fewer', 'decreas*', 'declin*', 'lowest']

# ----------------------------------------------------------------------------
# PROFILES -- keyed by the tracker's own actor ids
# ----------------------------------------------------------------------------
PROFILES = {}

# A missile that reaches Japan, judged in the clause that holds it (Dec 30 2026). A modal or a plan right before the
# verb ("may fire over Japan", "threatens to fire over Japan") is no flight; "could be new ICBM" after it does not
# cancel one. "Fell outside Japan's EEZ" is not a reach.
_NO_MODAL = r"(?<!may )(?<!might )(?<!could )(?<!would )(?<!will )(?<!to )(?<!can )(?<!ready )"
_JP_PLACE = r"(?:northern\s+|central\s+|southern\s+)?(?:japan(?:'s)?|japanese|hokkaido|honshu|tohoku|aomori|okinawa|ryukyu)"
JP_REACH = [
    re.compile(r"(?:missile|icbm|rocket|projectile|warhead|it|they)s?(?:\s+[\w'-]+){0,3}?\s+" + _NO_MODAL +
               r"(?:fl(?:y|ies|ew|own|ying)|fell|falls?|falling|land(?:s|ed|ing)?|pass(?:es|ed|ing)?|splash(?:es|ed|ing)?|crash(?:es|ed|ing)?|"
               r"overfl(?:y|ies|ew|own|ying)|travel(?:s|led|ed|ling)?|soar(?:s|ed|ing)?)(?:\s+down)?\s+(?:over|across|in|into|inside|within|on|onto)\s+"
               r"(?:the\s+)?(?:" + _JP_PLACE + r"|its\s+(?:eez|exclusive economic zone|territorial waters|airspace))"),
    re.compile(_NO_MODAL + r"(?<![a-z])(?:fire[sd]?|firing|launch(?:es|ed|ing)?|lobs?|lobbed|shoots?|sends?|sent)(?:\s+[\w'-]+){0,4}?\s+(?:missile|icbm|rocket)s?"
               r"(?:\s+[\w'-]+){0,2}?\s+(?:over|across|into)\s+(?:the\s+)?" + _JP_PLACE),
    re.compile(r"(?<![a-z])(?:overfl(?:ew|ies|ight|own)|flyover|over-flight)(?:\s+[\w'-]+){0,4}?\s+(?:of\s+|over\s+)?" + _JP_PLACE),
    re.compile(r"(?<![a-z])(?:in|inside|within|into)\s+(?:japan's\s+|japanese\s+|its\s+|the\s+)(?:exclusive economic zone|eez|territorial waters|airspace)"),
    re.compile(r"(?<![a-z])j-?alert(?!\s+(?:test|drill|system test))"),
    re.compile(r"(?<![a-z])over\s+" + _JP_PLACE + r"(?:\s+[\w'-]+){0,3}?\s+(?:missile|icbm)"),
]

PROFILES['japan'] = {
    'china_threat': [
        _R('kinetic_contact', 4, [CN_ACT, ['radar lock', 'lock-on', 'laser*', 'warning shot*', 'collid*', 'collision',
                                       'rammed', 'ramming', 'water cannon*', 'flares'], JP]),
        _R('military_presence', 3, [CN_ACT, AIR + ['warship*', 'incursion*', 'intru*', 'drill*', 'exercise*',
                                               'territorial waters', 'violat*'], JP],
           # a break-in at an embassy, and the court case after it, is not a military move
           exclude=['japan-china summit', 'embassy', 'consulate']),
        _R('coercive_words', 2, [CN, WORDS + ECON + ['seafood', 'travel warning'], JP]),
        _R('tension', 1, [CN, JP, ['tension*', 'dispute*', 'row', 'spat', 'feud']]),
    ],
    'senkaku_intrusion': [
        _R('senkaku_contact', 4, [['senkaku*', 'diaoyu', '尖閣', '钓鱼岛'], ['rammed', 'ramming', 'collid*', 'water cannon*',
                                                                          'boarded', 'chased', 'expelled']]),
        _R('senkaku_incursion', 3, [['senkaku*', 'diaoyu', '尖閣', '钓鱼岛'],
                                    ['coast guard', 'ccg', 'vessel*', 'ships', 'incursion*', 'intru*',
                                     'territorial waters', 'contiguous zone', 'enter*', 'record']]),
        _R('senkaku_mention', 2, [['senkaku*', 'diaoyu', '尖閣', '钓鱼岛'], CN]),
    ],
    'okinawa_pressure': [
        _R('southwest_military', 3, [['okinawa', 'miyako', 'ryukyu', 'yonaguni', 'ishigaki', 'sakishima', 'nansei',
                                      'southwest islands', '沖縄', '宮古'], CN_ACT, AIR + ['warship*', 'exercise*',
                                                                                    'drill*', 'strait']]),
        _R('southwest_mention', 2, [['okinawa', 'miyako strait', 'yonaguni', 'ishigaki', 'sakishima', 'nansei'], CN]),
    ],
    'taiwan_strait_proximity': [
        _R('drills_near_japan', 3, [CN_ACT, TW, ['drill*', 'exercise*', 'blockade*', 'live-fire', 'encircl*', 'strait thunder',
                                         'joint sword'], ['yonaguni', 'japan', 'eez', 'okinawa', 'ishigaki']]),
    ],
    'dprk_threat': [
        # L4 needs a missile that reaches Japan's waters, airspace or land. "North Korea launches missile, Japan says"
        # and a landing in the Sea of Japan outside the EEZ are launches, L3 (Dec 30 2026).
        _R('missile_at_japan', 4, [NK + ['n. korea', 'n. korean', 'n.korea', 'n korea', 'kcna'], ['missile*', 'icbm', 'ballistic', 'rocket*'], JP_REACH],
           exclude=['j-alert drill', 'j-alert test', 'evacuation drill', 'anniversary', 'years ago', 'years since']),
        # A launch needs a launch word beside the missile: "two missile units on combat alert" or Russia's use of
        # missiles it bought from the North is no launch this week (Dec 30 2026).
        _R('missile_launch', 3, [NK + ['n. korea', 'n. korean', 'n.korea', 'n korea', 'kim jong-un', 'kcna'], NK_LAUNCH],
           exclude=['ukrain*', 'kyiv', 'kharkiv', 'anniversary', 'years ago']),
        _R('nk_threat_japan', 2, [NK, WORDS + ['nuclear'], JP]),
    ],
    'russia_threat': [
        _R('russia_military_japan', 3, [RU, AIR + ['warship*', 'fleet', 'drill*', 'exercise*', 'incursion*'],
                                        JP + ['kuril*', 'northern territories', 'soya', 'tsushima', 'la perouse']]),
        _R('russia_words_japan', 2, [RU, WORDS + ECON, JP]),
    ],
    'pm_cabinet': [
        _R('survival_threatening', 3, [['takaichi', 'prime minister', 'cabinet', 'kantei', '高市', 'chief cabinet'],
                                       ['survival-threatening', 'existential', 'collective self-defense',
                                        'collective self-defence', '存立危機', '集団的自衛権'], TW + CN]),
        _R('pm_on_china_taiwan', 2, [['takaichi', 'prime minister', 'cabinet', 'kantei', '高市'], TW + CN,
                                     ['defend*', 'contingency', 'deter*', 'counterstrike', 'counter-strike',
                                      'defense spending', 'defence spending', 'warn*', 'remark*', 'comment*']]),
    ],
    'mod_jsdf': [
        _R('deployment', 3, [['jsdf', 'self-defense force*', 'self-defence force*', 'jmsdf', 'jasdf', 'jgsdf',
                              'defense ministry', 'defence ministry', 'defense minister', 'koizumi', '自衛隊', '防衛省'],
                             ['deploy*', 'dispatch*', 'transit*', 'mobiliz*', 'missile unit*', 'tomahawk',
                              'counterstrike', 'stand-off missile*', 'long-range missile*'],
                             TW + CN + NK + RU + ['senkaku*', 'okinawa', 'yonaguni']]),
        _R('routine_response', 2, [['jsdf', 'self-defense force*', 'jmsdf', 'jasdf', 'defense ministry', '防衛省'],
                                   ['scramble*', 'intercept*', 'exercise*', 'drill*', 'monitor*'],
                                   CN + NK + RU]),
    ],
    'us_alliance': [
        _R('alliance_commitment', 3, [US, JP, ['article 5', 'article v', 'extended deterrence', 'deploy*',
                                               'typhon', 'nmesis', 'defend*', 'commit*']]),
        _R('alliance', 2, [US, JP, ['alliance', 'joint exercise*', 'summit', 'treaty']]),
    ],
}

_PLA_HEAVY = ['blockade*', 'live-fire', 'encircl*', 'joint sword', 'strait thunder', 'justice mission', 'combat readiness patrol',
              'quarantine', 'decapitation']
_PLA_MED = ['drill*', 'exercise*', 'aircraft carrier', 'carrier', 'warship*', 'incursion*', 'median line', 'adiz',
            'sortie*', 'military aircraft', 'warplane*', 'balloon*', 'drone*', 'naval vessels']
_NAMED_DRILLS = ('joint sword', 'strait thunder', 'justice mission')
_TW_OWN = ['han kuang', 'taiwan military holds', "taiwan's military holds", 'taiwanese military drill*',
           'taiwan army', 'taiwan navy', 'taiwan holds drill*', 'taiwan stages', 'taiwan conducts']
_TW_ISLANDS = ['pratas', 'dongsha', 'taiping island', 'itu aba', 'wuqiu']
_TAO = ['taiwan affairs office', 'tao', 'chen binhua', 'zhu fenglian', 'song tao', '国台办', '國台辦']

_FORCES = ['pla', 'army', 'troops', 'military', 'navy', 'armed forces', 'marines', 'rocket force', 'air force', 'theater command', 'generals', 'commanders', 'soldiers',
           '军', '軍', '部队', '部隊', '战区', '戰區', '兵', '武力', '打仗', '战备', '戰備']

PROFILES['china'] = {
    'pla_operational': [
        # Level rules of Dec 31 2026. "Two outlets" is the shared rule for L3 and up (corroborated_level).
        _R('attack_or_blockade', 5, [CN, TW + _TW_ISLANDS], needs=_B.attack_or_blockade),
        _R('trade_ships_stopped', 4, [CN, TW + _TW_ISLANDS], needs=_B.stops_trade_ships),
        _R('declared_operation', 4, [CN_ACT, _OPERATION, TW], exclude=_TW_OWN, needs=_B.operation_under_way),
        _R('pla_heavy', 4, [CN_ACT, _PLA_HEAVY, TW + ['taiwan strait']], exclude=_TW_OWN, needs=_B.happening_now),
        _R('restricted_waters', 3, [CN, TW + _TW_ISLANDS], needs=_B.in_restricted_waters),
        _R('closed_zone', 3, [CN, TW + _TW_ISLANDS + ['fujian', 'pingtan']], needs=_B.closes_a_zone),
        _R('declared_operation', 3, [CN_ACT + ['china concludes', 'china ends', 'china ended', 'china completes', 'china wraps up'], _OPERATION, TW], exclude=_TW_OWN, needs=_B.happening_now),
        _R('pla_presence', 3, [CN_ACT, _PLA_MED, TW + JP + PH + VN + ['south china sea', 'taiwan strait']], exclude=_TW_OWN + JOINT + _FEWER, needs=_B.presence),
        _R('daily_count', 2, [CN, _PLA_MED + ['aircraft', 'planes', 'ships', 'vessels'], TW], needs=_B.ordinary_count),
    ],
    'tao': [
        _R('tao_threat', 3, [_TAO, ['separatis*', 'punish*', 'sanction*', 'die-hard', 'independence', 'bounty',
                                    'wanted', 'warn*']]),
        _R('tao_statement', 2, [_TAO, TW]),
    ],
    # v1.1.0: Beijing's own words. These two actors had only exact phrases, so
    # "China protests to Japan" read as nothing.
    'mfa_globaltimes': [
        _R('cuba_as_a_reason', 3, [CN, ['cuba', 'cuban', 'havana'], TW], needs=_B.cuba_as_a_reason),
        # Jan 1 2027: the headline itself has to hold the threat (beijing_reads.py). The groups only say who and about whom.
        _R('threat_of_force', 3, [CN + _TAO + ['外交部', '国防部', '國防部', '外长', '外長'], TW + JP + PH + VN + US + IND + ['台独', '台獨', '台', '谋独', '謀獨', '赖清德', '賴清德', '美方', '美国', '美國', '日方', '统一', '統一', '使用武力']],
           needs=_B.threat_in_headline),
        _R('mfa_words', 2, [['china', 'beijing', "china's foreign ministry", 'chinese foreign ministry', 'chinese embassy', '外交部', '国防部', '國防部'],
                            ['warns', 'warned', 'condemn*', 'protests', 'protested', 'summon*', 'slam*', 'demands', 'demanded',
                             'vows', 'lodged', 'lodges', 'accuses', 'rebuk*', '停止', '警告', '谴责', '譴責', '反对', '反對', '敦促', '不会得逞', '不會得逞'],
                            TW + JP + PH + VN + US + IND + ['australia', 'south korea', 'lithuania', 'cuba', 'us', '美方', '美国', '美國', '古巴', '统一', '統一']],
           exclude=JOINT, needs=_B.beijing_speaks),
    ],
    'xi_cmc': [
        # Jan 1 2027: the headline itself has to carry the threat. "Reunification" alone is Xi's line of every year: L2.
        _R('xi_on_force', 3, [['xi jinping', 'xi', 'central military commission', "china's president", "china's leader", 'chinese president', 'chinese leader', '习近平', '習近平'],
                              TW + _FORCES + ['reunif*', 'independence', '台独', '台獨', '以台制华', '统一', '統一']], exclude=['trump-xi', 'xi-trump'], needs=_B.xi_on_force),
        _R('xi_on_taiwan', 2, [['xi jinping', 'xi', '习近平'], TW + ['pla', 'military commission']], exclude=['barely discussed'], needs=_B.xi_on_coercion),
    ],
    'economic_coercion': [
        _R('econ_measure', 3, [CN, ECON, ['japan', 'japanese', 'taiwan', 'taiwanese', 'philippines', 'philippine', 'vietnam', 'united states', 'u.s.',
                                          'eu', 'europe', 'lithuania', 'australia', 'india', 'korea', 'netherlands']], exclude=NOT_ECON,
           needs=_B.beijing_bans),
        _R('econ_pressure', 2, [CN, ['trade', 'export*', 'import', 'imports', 'imported', 'importing', 'importer*'], ['retaliat*', 'pressure', 'coerc*', 'weaponi*']], title=True),
    ],
    'us_commitment': [
        _R('us_arms_taiwan', 3, [US, TW, ['arms sale*', 'arms package', 'weapons', 'defend*', 'commit*',
                                          'transit*', 'deploy*', 'troops', 'trainers', 'six assurances']]),
        _R('us_taiwan', 2, [US, TW, ['support', 'partnership', 'visit*', 'delegation', 'policy']]),
    ],
    'taiwan_defense': [
        _R('taiwan_military', 3, [TW, ['military', 'armed forces', 'defense', 'defence', 'coast guard', 'han kuang',
                                       'reserv*', 'missile*', 'special budget', 'conscript*'],
                                  ['china', 'chinese', 'pla', 'beijing', 'invasion', 'blockade']]),
    ],
    'japan_regional': [
        _R('japan_on_taiwan', 3, [['japan', 'japanese', 'tokyo', 'takaichi', 'jsdf'], TW + ['china', 'chinese'],
                                  ['defend*', 'contingency', 'survival-threatening', 'deploy*', 'missile*',
                                   'counterstrike', 'transit*']]),
        _R('japan_china_friction', 2, [['japan', 'japanese', 'tokyo', 'takaichi'], ['china', 'chinese', 'beijing'],
                                       WORDS + ['dispute*', 'tension*', 'row']]),
    ],
    'china_iran_axis': [
        _R('china_iran_materiel', 3, [CN, ['iran', 'iranian', 'tehran', 'irgc'],
                                      ['weapons', 'missile*', 'drone*', 'satellite*', 'radar*', 'components', 'dual-use',
                                       'propellant', 'perchlorate', 'arms', 'beidou', 'ships']]),
        _R('china_iran_ties', 2, [CN, ['iran', 'iranian', 'tehran'], ['oil', 'crude', 'sanction*', 'ties', 'talks',
                                                                    'cooperation', 'visit*']]),
    ],
}

PROFILES['taiwan'] = {
    'pla_pressure': PROFILES['china']['pla_operational'],
    'beijing_coercion': [
        _R('cuba_as_a_reason', 3, [CN, ['cuba', 'cuban', 'havana'], TW], needs=_B.cuba_as_a_reason),
        _R('threat_of_force', 3, [CN + _TAO + ['xi', '外交部', '国防部', '國防部', '习近平', '習近平'], TW + ['台独', '台獨', '台', '谋独', '謀獨', '赖清德', '賴清德']],
           needs=_B.threat_on_taiwan),
        _R('beijing_threat', 3, [CN + _TAO + ['mainland'], ['separatis*', 'punish*', 'reunification', 'reunify', 'sanction*',
                                             'die-hard', 'bounty', 'wanted list', 'warn*'], TW], needs=_B.beijing_speaks),
        _R('beijing_words', 2, [CN + _TAO, WORDS, TW], needs=_B.beijing_speaks),
    ],
    'economic_pressure': [
        _R('econ_on_taiwan', 3, [CN, ECON + ['ecfa'], TW], exclude=NOT_ECON, needs=_B.beijing_bans),
    ],
    'us_partnership': PROFILES['china']['us_commitment'],
    'roc_defense': PROFILES['china']['taiwan_defense'],
    'asymmetric_resilience': [
        _R('resilience', 2, [TW, ['civil defense', 'civil defence', 'whole-of-society', 'resilience', 'reservist*',
                                  'asymmetric', 'urban resilience', 'han kuang', 'drone*']]),
    ],
}

PROFILES['vietnam'] = {
    'china_scs_pressure': [
        _R('lethal', 5, [CN_ACT, ['killed', 'sank', 'sunk', 'dead'], VN + ['fishermen', 'fishing boat*']], exclude=WEATHER),
        _R('contact', 4, [CN_ACT, KINETIC_SEA + ['beaten', 'detain*'], VN + ['fishermen', 'fishing boat*']], exclude=WEATHER + JOINT),
        _R('gray_zone', 3, [CN_ACT, GRAY + ['haiyang dizhi', 'oil rig'], VN], exclude=JOINT),
        _R('scs_presence', 2, [CN, SCS, VN]),
    ],
    'beijing_coercion': [
        _R('sovereignty_claim', 3, [CN, ['sovereignty', 'indisputable', 'historic rights', 'nine-dash', 'ten-dash',
                                         'baseline*', 'jurisdiction'], VN + ['paracel*', 'spratly', 'spratlys']]),
        _R('beijing_words', 2, [CN, WORDS, VN]),
    ],
    'economic_pressure': [
        _R('econ_measure', 3, [CN, ECON + ['border gate*', 'durian*'], VN], exclude=NOT_ECON),
    ],
    'maritime_posture': [
        _R('vn_maritime_action', 3, [VN, ['coast guard', 'navy', 'naval', 'fisheries surveillance', 'militia'],
                                     ['deploy*', 'patrol*', 'escort*', 'expel*', 'drive away', 'drove away',
                                      'reclamation', 'build*', 'outpost*', 'island-building', 'dredg*']]),
        _R('vn_sovereignty', 2, [VN, SCS, ['sovereignty', 'protest*', 'defend*', 'reject*', 'oppose*']]),
    ],
    'us_partnership': [
        _R('us_vn_security', 3, [US, VN, ['defense', 'defence', 'military', 'navy', 'coast guard', 'cutter*',
                                          'port call', 'carrier', 'arms', 'security']]),
        _R('us_vn', 2, [US, VN, ['partnership', 'cooperation', 'visit*', 'trade']]),
    ],
}

PH_MIL = ['philippine navy', 'philippine coast guard', 'pcg', 'armed forces of the philippines', 'philippine military',
          'philippine troops', 'bfar', 'tarriela', 'brawner', 'teodoro', 'philippine air force', 'philippine marines']
PH_GOV = ['marcos', 'malacanang', 'malacañang', 'dfa', 'department of foreign affairs', 'manalo', 'lazaro',
          'national security council', 'nsc', 'national maritime council', 'palace']

MINDANAO = ['mindanao', 'marawi', 'sulu', 'basilan', 'maguindanao', 'lanao', 'cotabato', 'zamboanga', 'tawi-tawi',
            'bangsamoro', 'barmm']
MINDANAO_ARMED = ['dawlah islamiyah', 'abu sayyaf', 'maute', 'biff', 'bangsamoro islamic freedom fighters',
                  'isis', 'islamic state', 'is-linked', 'isis-linked', 'militants', 'militant']
MINDANAO_PAST = ['anniversary', 'years after', 'years since', 'memorial', 'rehabilitation', 'rebuild*',
                 'film', 'movie', 'documentary', 'remembers', 'compensation']

# What counts as an act at sea for the Philippines' L3, judged in the clause that holds it (Dec 30 2026):
# - a Chinese ship, jet or crew as the one who acts: swarms, blocks, cuts across, prevents, comes within metres;
# - or a named dangerous or unsafe move during one operation ("'dangerous' actions in high-seas medevac").
# Words about past acts ("Marcos slams China's aggressive actions"), the Philippines acting ("drives away Chinese
# vessel") and shadowing or tailing with no close approach are not one. Ramming, water cannon, lasers, flares and
# boarding are L4 on the contact rule above it.
_PH_ACT_VERB = (r"(?:swarm(?:s|ed|ing)?|surround(?:s|ed|ing)?|box(?:es|ed|ing)?\s+in|corner(?:s|ed|ing)?|block(?:s|ed|ing|ades?|aded)?|cut(?:s|ting)?\s+(?:across|in front|off)|prevent(?:s|ed|ing)?|"
                r"bar(?:s|red|ring)|stop(?:s|ped|ping)|obstruct\w*|harass(?:es|ed|ing)?|intercept(?:s|ed|ing)?|encircl\w*|"
                r"(?:comes?|came|coming|sail(?:s|ed|ing)?|gets?|got|getting|moves?|moved)\s+(?:within|dangerously close|too close|close to)|"
                r"nearly\s+(?:collid\w*|ram\w*|hit\w*)|near-collision|drives?\s+away|drove\s+away|chase[sd]?\s+(?:away|off)|expel(?:s|led|ling)?)")
PH_SEA_ACT = [re.compile(r"(?<![a-z])(?:chinese|china|ccg|pla|plan|maritime militia)(?:'s)?(?:\s+[\w'-]+){0,3}?\s+" + _PH_ACT_VERB + r"(?![a-z])"),
              re.compile(r"(?<![a-z])(?:dangerous|unsafe|aggressive|risky|reckless)['\"]?\s+(?:actions?|man(?:eu|oeu)vers?|man(?:eu|oeu)vres?|moves?|behaviou?r|conduct|intercepts?)"
                         r"\s+(?:in|during|at|near|against|toward|towards|on)\s+(?:a\s+|the\s+|an\s+)?(?:[\w'-]+\s+){0,2}?"
                         r"(?:medevac|medical evacuation|evacuation|resupply|rotation|mission|patrol boat|vessel|vessels|ship|ships|boat|boats|aircraft|plane|fishermen|fisherfolk|crew)(?![a-z])")]

PROFILES['philippines'] = {
    'china_scs_pressure': [
        _R('lethal', 5, [CN_ACT, ['killed', 'sank', 'sunk', 'dead', 'drown*'], PH + WPS], exclude=WEATHER),
        _R('contact', 4, [CN_ACT, KINETIC_SEA + ['dangerous maneuver*', 'dangerous manoeuvre*'], PH + WPS], exclude=WEATHER + JOINT),
        # L3 needs an act against Philippine ships or people: blocking, swarming, a dangerous move. Patrols and ships
        # seen at a shoal stay at L2 (her yes, Dec 30 2026). Two outlets still decide, as on every L3 rule.
        _R('gray_zone', 3, [CN_ACT, PH_SEA_ACT, WPS + PH], exclude=JOINT),
        _R('wps_presence', 2, [CN_ACT, WPS]),
        _R('wps_presence', 2, [CN_ACT, GRAY, PH]),
    ],
    'beijing_coercion': [
        _R('sovereignty_claim', 3, [CN, ['sovereignty', 'nature reserve', 'baseline*', 'indisputable', 'territorial sea',
                                         'jurisdiction', 'administrative', 'historic rights', 'arbitral'],
                                    WPS + PH]),
        _R('beijing_words', 2, [CN, WORDS, PH]),
    ],
    'economic_pressure': [
        _R('econ_measure', 3, [CN, ECON + ['banana*', 'tourism', 'pogo'], PH], exclude=NOT_ECON),
        _R('econ_link', 2, [CN, PH, ['trade', 'investment*', 'loan*', 'belt and road']]),
    ],
    'marcos_state': [
        _R('diplomatic_protest', 3, [PH_GOV + PH, ['diplomatic protest', 'protest*', 'summon*', 'note verbale',
                                                  'arbitral', 'unclos', '2016 ruling', 'reject*'],
                                     CN + WPS]),
        _R('state_on_china', 2, [PH_GOV, CN + WPS + ['south china sea']]),
    ],
    'afp_pcg': [
        _R('posture_action', 3, [PH_MIL, ['resupply', 'rotation and resupply', 'deploy*', 'patrol*', 'escort*',
                                          'maritime cooperative activit*', 'joint sail*', 'exercise*', 'missile*',
                                          'brahmos', 'typhon', 'nmesis', 'drill*'], WPS + CN + ['south china sea']]),
        _R('posture_monitor', 2, [PH_MIL, CN, ['monitor*', 'track*', 'shadow*', 'challenge*', 'warn*', 'radio*']]),
    ],
    'us_alliance': [
        _R('mdt_invoked', 4, [US, PH, ['invok* the mutual defense', 'invok* mutual defense', 'article iv invoked']]),
        _R('alliance_military', 3, [US, PH, ['mutual defense treaty', 'mdt', 'article iv', 'article 4', 'typhon',
                                             'nmesis', 'edca', 'balikatan', 'kamandag', 'deploy*', 'troops',
                                             'missile system*', 'task force']]),
        _R('alliance', 2, [US, PH, ['alliance', 'partnership', 'visit*', 'joint statement', 'aid']]),
    ],
    'regional_partners': [
        _R('partner_military', 3, [['japan', 'japanese', 'australia', 'australian', 'vietnam', 'india', 'indian',
                                    'south korea', 'canada', 'france', 'new zealand', 'uk', 'britain'], PH,
                                   ['reciprocal access agreement', 'raa', 'visiting forces', 'sofa', 'sofva',
                                    'joint exercise*', 'joint sail*', 'maritime cooperative activit*',
                                    'patrol vessel*', 'defense pact', 'defence pact', 'brahmos']]),
        _R('partner_security', 2, [['japan', 'australia', 'vietnam', 'india', 'south korea', 'canada', 'france'], PH,
                                   ['defense', 'defence', 'security', 'maritime', 'coast guard']]),
    ],
    'duterte_faction': [
        # v1.2.0: the pull toward Beijing -- the Duterte name WITH China WITH a pivot word.
        _R('beijing_pull', 3, [['duterte'], CN, ['pivot*', 'closer ties', 'pro-china', 'pro-beijing', 'loan*',
                                                 'visit*', 'separation', 'friendship', 'set aside', 'joint development',
                                                 'accommodat*', 'warmer']], exclude=['anniversary']),
        # Dec 24 2026: the headline has to say it, because almost every story on the former
        # president's court case retells his arrest. The case itself, and rallies about it,
        # read as L2: "Canadian lawyer joins Duterte's ICC team" was the reason shown for L3.
        _R('fracture', 3, [['duterte'], ['impeach*', 'arrest*', 'extradit*', 'destabiliz*', 'coup']],
           exclude=['anniversary', 'icc', 'the hague'], title=True),
        _R('court_case', 2, [['duterte'], ['icc', 'the hague', 'arrest*', 'extradit*']]),
        _R('fracture', 2, [['duterte'], ['impeach*', 'rally', 'protest*']]),
        _R('faction', 2, [['duterte'], ['china', 'pro-china', 'election*', 'senate', 'marcos']]),
    ],
    # v1.2.0: the peace PROCESS and the armed groups that prey on it. Religion is
    # never a trigger word. Anniversaries, rehabilitation and films are history.
    'bangsamoro_security': [
        _R('militant_attack', 4, [MINDANAO_ARMED, ['bomb*', 'ambush*', 'killed', 'beheaded', 'kidnap*', 'attack*',
                                                  'clash*', 'firefight'], MINDANAO],
           exclude=MINDANAO_PAST, by_group=True),
        _R('militant_activity', 3, [MINDANAO_ARMED, MINDANAO + PH], exclude=MINDANAO_PAST),
        _R('process_strain', 3, [['bangsamoro', 'barmm', 'milf', 'moro islamic liberation front'],
                                 ['decommissioning', 'stall*', 'walk out', 'walkout', 'collapse*', 'deadlock*',
                                  'postpone*', 'suspend*', 'violation*', 'hung parliament', 'no majority']],
           exclude=MINDANAO_PAST),
        _R('process', 2, [['bangsamoro', 'barmm', 'milf'], ['parliament', 'chief minister', 'transition',
                                                          'normalization', 'normalisation', 'peace', 'election*']],
           exclude=MINDANAO_PAST),
    ],
}

# India: VECTORS, not actors (the actor 'adversary_crossreads' blends four adversaries).
HISTORY = ['anniversary', 'years after', 'years since', 'memorial', 'film', 'movie', 'book', 'remembers', 'documentary']
LAC = ['lac', 'line of actual control', 'ladakh', 'galwan', 'arunachal', 'depsang', 'demchok', 'doklam', 'sikkim',
       'tawang', 'eastern ladakh', 'yangtse', 'chumar']
# Kashmir's words are in kashmir_words.py, one list for the India page and the Pakistan page (Dec 30 2026).
# Dec 30 2026: what held India at L2 on Dec 29 and 30 was an essay ("Queering the India-Pakistan Border")
# and three stories on one Pentagon report, one of them "Fewer troops at LAC", read as a build-up.
FEWER_TROOPS = ['fewer troops', 'fewer chinese troops', 'fewer pla troops', 'fewer soldiers', 'troop reduction*', 'reduces troops',
                'reduced troops', 'cuts troops', 'withdraws troops', 'withdrew troops', 'troop withdrawal*', 'troops withdraw*',
                'pulls back troops', 'pulled back troops', 'troops pull back', 'troops pulled back']
# Two countries and the word 'border' are a place, not an event. One of these words makes it an event.
AT_THE_BORDER = ['kill*', 'shot', 'shoot*', 'fires', 'fired', 'firing', 'clash*', 'incident*', 'standoff', 'stand-off', 'face-off',
                 'attack*', 'drone*', 'closes', 'closed', 'closure', 'shuts', 'shut', 'seal*', 'violat*', 'transgress*', 'incursion*',
                 'accus*', 'blam*', 'row', 'spat', 'collapse*', 'fail*', 'stall*', 'called off', 'calls off', 'cancel*', 'suspend*',
                 'deploy*', 'scrambl*', 'buildup', 'build-up', 'reinforc*', 'war games', 'missile*']
INDIA_VECTORS = {
    'china_lac': [
        _R('lac_clash', 4, [CN, ['clash*', 'killed', 'skirmish*', 'firing', 'brawl*', 'scuffle*'], LAC],
           exclude=HISTORY),
        _R('lac_buildup', 3, [CN, ['troops', 'standoff', 'face-off', 'incursion*', 'transgress*', 'buildup',
                                   'build-up', 'deploy*', 'infrastructure', 'village*'], LAC],
           exclude=HISTORY + ['disengagement complete', 'patrolling resumed', 'patrolling arrangement'] + FEWER_TROOPS),
        _R('china_claims', 2, [CN, ['zangnan', 'renam*', 'stapled visa', 'yarlung', 'brahmaputra', 'medog', 'dam'],
                               IND + ['arunachal']]),
        _R('china_india_tension', 2, [CN, IND, ['tension*', 'warn*', 'protest*', 'dispute*']]),
        _R('china_india_tension', 2, [CN, IND, ['border', 'lac'], AT_THE_BORDER], exclude=FEWER_TROOPS),
    ],
    'pakistan_loc': [
        # Dec 24 2026: both countries in the headline and no Afghan place in it.
        # Pakistan's airstrikes in Afghanistan had read as an India-Pakistan war.
        _R('cross_border_strikes', 5, [_K.PAKISTAN + _K.PAKISTANI_TARGETS, _K.INDIA, _K.STRIKE],
           exclude=_K.NOT_KASHMIR + _K.PAST_OPERATION + _K.WARNING + _K.NOT_A_STRIKE, title=True),
        _R('cross_border_strikes', 5, [_K.PAKISTAN, _K.INDIAN_TARGETS + _K.LINE, _K.STRIKE],
           exclude=_K.NOT_KASHMIR + _K.PAST_OPERATION + _K.WARNING + _K.NOT_A_STRIKE, title=True),
        # One side's jet shot down by the other: the two armies in combat, L4 like fire across the line.
        _R('air_combat', 4, [_K.PAKISTAN, _K.INDIA + _K.PLACES, _K.JETS, _K.SHOT_DOWN],
           exclude=_K.NOT_KASHMIR + _K.PAST_OPERATION + _K.RETOLD_JETS + _K.DRONE + _K.NOT_A_STRIKE, title=True),
        # Fire across the line itself. Dec 30 2026: gunmen "opened fire on a Pakistan Coast Guards" boat off Gwadar had read
        # as fire across the line, so the headline has to name Kashmir or India too. A police shooting at a protest is unrest.
        _R('loc_fire', 4, [_K.PLACES + _K.INDIA, _K.LINE + _K.PAKISTAN + ['international border'], _K.FIRE_ACROSS],
           exclude=_K.NOT_KASHMIR + _K.DRONE + ['protest*', 'police firing'], title=True),
        _R('loc_fire', 4, [_K.LINE, _K.FIRE_ACROSS_LOCAL], exclude=_K.NOT_KASHMIR + ['دراندازی', 'घुसपैठ', 'आतंक'], title=True),
        # Militant violence inside Kashmir: serious, but not the two armies.
        _R('kashmir_militancy', 3, [_K.PLACES + ['ihk', 'iiojk'], _K.MILITANCY],
           exclude=[w for w in _K.NOT_KASHMIR if w not in ('gorge', 'plunge*')] + _K.MISHAP + ['protest*'], title=True),
        # What one country does to the other. Talk about the water treaty is a standing position; an act on it is not.
        _R('india_pak_measure', 3, [_K.PAKISTAN, _K.INDIA, _K.MEASURE], exclude=_K.NOT_KASHMIR + _K.STANDING, title=True),
        _R('india_pak_measure', 3, [_K.INDIA + _K.PAKISTAN, _K.TREATY, _K.TREATY_ACT], exclude=_K.NOT_KASHMIR + _K.STANDING, title=True),
        # What one leader says to the other country. In _scan() one leader is one source, however many outlets carry it:
        # one leader's warning is L2 for the seven days of the scan, and L3 needs two leaders (Dec 30 2026).
        _R('india_pak_threat', 3, [_K.PAKISTAN + [_K.ASIF], _K.INDIA, _K.WARNING], 
           exclude=_K.NOT_CONFLICT + _K.NOT_YET + _K.AFGHAN + _K.RIVERS + ['flood*'] + _K.NOT_A_WARNING + _K.RETOLD_WARNING + _K.THIRD_PARTY, title=True),
        # Dec 24 2026: a diplomat summoned, or an intruder shot on the border, reads L2 too.
        _R('india_pak_tension', 2, [_K.PAKISTAN + ['intruder*'], _K.INDIA, _K.TENSION], exclude=_K.NOT_KASHMIR, title=True),
        _R('india_pak_tension', 2, [_K.PAKISTAN, _K.INDIA, ['border', 'talks'] + _K.LINE, AT_THE_BORDER], exclude=_K.NOT_KASHMIR, title=True),
        # A Pakistani drone over the line, or an Indian one: an incursion, not yet a fight.
        _R('border_drone', 2, [_K.DRONE, _K.PLACES + ['punjab'], _K.CROSS_BORDER + _K.PAKISTAN], exclude=_K.NOT_KASHMIR, title=True),
        _R('river_dispute', 2, [_K.RIVERS, _K.INDIA, _K.WATER_ACT], exclude=_K.OLD_NEWS, title=True),
        _R('kashmir_unrest', 2, [_K.PLACES, _K.UNREST], exclude=_K.OLD_NEWS + _K.DISASTER + ['film', 'movie', 'book'], title=True),
    ],
    'us_pressure': [
        _R('us_trade_coercion', 3, [US, IND, ['tariff*', 'sanction*', 'h-1b', 'h1b', 'penalt*']]),
        _R('us_india_trade', 2, [US, IND, ['trade', 'deal', 'talks']]),
    ],
}


# ----------------------------------------------------------------------------
# NORTH KOREA and AFGHANISTAN (v1.1.0). Both trackers read 0 signals for most
# actors, because their phrase lists never matched a real headline.
# ----------------------------------------------------------------------------
NKR = NK + ['n. korea', 'n. korean', 'n.korea', 'n korea', 'kim jong-un', 'kim yo-jong', 'kcna']
SKR = ['south korea', 'south korean', 's. korea', 's. korean', 'seoul', 'rok', 'lee jae-myung', 'lee jae myung', '한국']
RETOLD = ['anniversary', 'years ago', 'memorial', 'film', 'movie', 'documentary', 'book review']
MISSILE = ['missile*', 'ballistic', 'rocket*', 'icbm', 'hwasong*', 'projectile*', 'warhead*', '미사일', '탄도미사일']
FIRE = ['fires', 'fired', 'fire', 'firing', 'launch*', 'test-fire*', 'tests', 'tested', 'lobs', 'shoots', '발사']
KP_WAR = ['troop*', 'soldier*', 'shells', 'shell', 'munition*', 'artillery', 'missile*', 'drone*', 'weapon*', 'arms',
          'ammunition', 'kursk', 'deploy*', 'casualt*', 'sapper*', 'combat']

# An army raid that kills militants is no attack on Balochistan: "Six terrorists killed in separate operations
# in Balochistan" (Dec 30 2026). An attack that the army then answers names the attackers' act and stays.
# It counts as a raid only when no attack by the group is told: "Gunmen storm bank, security forces kill 7 attackers"
# and "Blast kills 9 during operation against militants" stay attacks.
ARMY_OPS = [re.compile(r"^(?!.*(?:attack|storm|stormed|bomb|blast|ambush|suicide|firefight|gunmen|explosion|ied\b|hijack|siege|assault|raided|struck|hits?\b))"
                       r".*(?:separate operations|intelligence-based operation|\bibo\b|operations? against|killed in (?:an? )?operation|"
                       r"security forces kill|troops kill|forces neutrali[sz]e|terrorists killed in|militants killed in)", re.S)]

# Dec 31 2026, shadow only (shadow_count.py): a narrower army-operation test. "Security forces ambushed
# militants in Sibi" is the army's own operation, but the word "ambush" stops ARMY_OPS, so it reads as an
# attack. This finds such headlines and notes them; it leaves nothing out until the fix is switched on.
# The forces come first and the militants after, and "ambushed by" is never the army's own act.
_FORCES_AMBUSH = re.compile(r"^(?!.*(?:attack|storm|stormed|bomb|blast|suicide|firefight|gunmen|explosion|ied\b|hijack|siege|assault|raided|struck|hits?\b))"
                            r"(?!.*\bambush\w*\s+by\b)"
                            r".*\b(?:security forces|forces|troops|soldiers|army|police|ctd|frontier corps|levies)\b[^.;:]{0,40}?"
                            r"\bambush\w*\b[^.;:]{0,60}?\b(?:militants?|terrorists?|insurgents?|separatists?|khawarij)\b", re.S | re.I)

PROFILES['dprk'] = {
    'kpa_missile_forces': [
        _R('nuclear_test', 5, [NKR, ['nuclear test'], ['conducts', 'conducted', 'carried out', 'carries out', 'detonat*']],
           exclude=RETOLD + ['could', 'may', 'possible', 'prepar*', 'ready', 'would', 'not', 'never', 'no', 'since', 'last']),
        _R('long_range_launch', 4, [NKR, FIRE, ['icbm', 'intercontinental', 'satellite', 'over japan', 'hypersonic']],
           exclude=RETOLD + ['ukraine', 'kyiv']),
        _R('missile_launch', 3, [NKR, FIRE, MISSILE], exclude=RETOLD + ['ukraine', 'ukrainian', 'kyiv', 'kharkiv', 'moscow']),
        _R('build_up', 2, [NKR, MISSILE + ['nuclear', 'enrichment', 'uranium', 'destroyer', 'submarine', 'parade', 'drills',
                                           'artillery', 'munitions factory', '핵']], exclude=RETOLD + ['has not', 'have not', 'kyiv', 'ukraine']),
    ],
    'kim_jong_un': [
        _R('kim_orders', 2, [['kim jong un', 'kim jong-un', '김정은', 'north korean leader', "north korea's kim"],
                             WORDS + ['order*', 'call* for', 'nuclear', 'war', 'inspect*', 'chair*']], exclude=RETOLD),
    ],
    'kim_yo_jong': [_R('yo_jong_speaks', 2, [['kim yo jong', 'kim yo-jong', '김여정'], WORDS + ['says', 'said', 'reject*']])],
    'kcna_state_media': [
        _R('state_media_threat', 2, [NKR, ['kcna', 'state media', 'rodong sinmun', 'foreign ministry', '조선중앙통신', '로동신문'],
                                     WORDS + ['denounc*', 'danger*', 'blast*', 'war']]),
    ],
    'russia_axis': [
        _R('fighting_for_russia', 3, [NKR, RU + ['ukraine', 'ukrainian', 'kursk'], KP_WAR], exclude=RETOLD),
        _R('russia_ties', 2, [NKR, RU + ['putin', 'lavrov', 'shoigu'], ['treaty', 'worker*', 'labo*', 'oil', 'fuel', 'visit*',
                              'trade', 'summit', 'talks', 'cooperation', 'partnership', 'halt*', 'suspend*', 'flight*', 'bridge']]),
    ],
    'china_axis': [
        _R('china_ties', 2, [NKR, CN, ['trade', 'bridge', 'border', 'coke', 'coal', 'fuel', 'oil', 'import', 'imports', 'imported', 'importing', 'importer*', 'export*', 'touris*',
                             'visit*', 'summit', 'talks', 'aid', 'yuan', 'exchange rate*', 'worker*', 'repatriat*', 'sanction*',
                             'smuggl*', 'yalu', 'dandong']]),
    ],
    'rok_us_alliance': [
        _R('border_incident', 3, [NKR, SKR, ['landmine*', 'land mine*', 'warning shots', 'crossed the border', 'crosses border',
                                  'exchange of fire', 'shelled', 'gps jamming', 'incursion*']], exclude=RETOLD),
        _R('alliance_posture', 2, [NKR + ['korean peninsula'], SKR + US, ['drill*', 'exercise*', 'deploy*', 'deterrence', 'troops',
                                   'missile*', 'talks', 'meet*', 'summit', 'sanction*', 'unification', 'dmz', 'nuclear']]),
    ],
}

AFG = ['afghan', 'afghans', 'afghanistan', 'taliban', 'kabul', 'kandahar', 'nangarhar', 'kunar', 'khost', 'paktika', 'nimroz',
       'spin boldak', 'torkham', 'chaman', 'durand line', 'islamic emirate', 'افغانستان', 'طالبان']
_NOT_AFG_TALIBAN = RETOLD + ['1971', 'cricket', 'asia cup']
# Dec 28 2026: Pakistan's ground forces go into Afghanistan. The headline tells it as done, so a plan, a
# threat, a denial or a pull-out does not count. Afghan people who cross into Pakistan do not either.
_AFG_LAND = (r"(?:(?:the|eastern|southern|northern|western|neighbou?ring|afghan|afghanistan's|remote|border) ){0,3}"
             r"(?:afghanistan|afghan (?:territory|soil|border|province|side|districts?|villages?)|kabul|kandahar|nangarhar|kunar|khost|paktika|paktia|spin boldak|jalalabad)\b")
_PAK_FORCE = r"\bpakistan(?:i|'s)?(?: (?:army|military|ground|special))*(?: (?:troops|forces|soldiers|army|military|tanks|commandos|infantry|armou?r|units|convoys?))?"
_PAK_GROUND = re.compile(
    r"^(?!.*\b(?:could|may|might|would|will|if|plans?|planning|threat\w*|warns?|warned|vows?|ready|prepar\w+|consider\w*|den(?:y|ies|ied)|reject\w*|no plans?|not|never|"
    r"ahead of|unless|withdr[ae]w\w*|pull(?:s|ed)? (?:out|back)|leaves?|left|aid|relief|trucks|refugees|migrants|drill\w*|exercis\w*|call(?:s|ed)? for|urges?|to (?:send|enter|invade|launch|deploy|cross))\b).*?(?:"
    + _PAK_FORCE + r" (?:have |has )?(?:enter(?:s|ed)?|cross(?:es|ed)?(?: (?:the )?(?:border|durand line))? (?:in)?to|cross(?:es|ed)? into|push(?:es|ed)? (?:deep(?:er)? )?into|roll(?:s|ed)? into|"
    r"mov(?:e|es|ed) (?:deep(?:er)? )?into|advanc(?:e|es|ed) (?:deep(?:er)? )?into|march(?:es|ed)? into|invad(?:e|es|ed)|storm(?:s|ed)? into|seiz(?:e|es|ed)|captur(?:e|es|ed)|occup(?:y|ies|ied)) " + _AFG_LAND
    + r"|\bpakistan (?:sends?|sent|deploys|deployed|moves|moved|orders|ordered) (?:[\w,-]+ ){0,3}?(?:troops|soldiers|forces|tanks|commandos|infantry) (?:[\w-]+ ){0,4}?(?:in|into|inside|to) " + _AFG_LAND
    + r"|\bpakistan(?:i|'s)?(?: (?:army|military|forces|troops))? (?:launch(?:es|ed)?|begins?|began|starts?|started|mounts?|opens?) (?:[\w-]+ ){0,3}?ground (?:offensive|operation|invasion|incursion|assault|war|attack) (?:in|into|inside|on|against) " + _AFG_LAND + r")(?! (?:talks|series|tour|match|final|deal|trade|market))", re.S)


def old_strike(title):
    """What kind of headline speaks of Pakistan's strikes in Afghanistan without a new one, or '' (old_strikes.py)."""
    return _OLD.old_strike(norm(headline_of({'title': title})))


def pakistan_ground(head):
    """The name of the act when a headline tells that Pakistan's ground forces went into Afghanistan, or ''."""
    h = norm(head)
    if h.rstrip().endswith('?') or has_any(h, _NOT_AFG_TALIBAN + ['fact check', 'fact-check']):
        return ''
    return 'ground' if _PAK_GROUND.search(h) else ''


PROFILES['afghanistan'] = {
    'pakistan_state': [
        _R('pakistan_ground', 4, [[_PAK_GROUND]], exclude=_NOT_AFG_TALIBAN + ['fact check', 'fact-check'], title=True),
        # Dec 24 2026: the headline has to say it, and a militant bombing inside
        # Pakistan is not a Pakistani strike on Afghanistan.
        _R('pakistan_strikes', 4, [PAK, ['airstrike*', 'air strike*', 'air raid*', 'airstrikes', 'drone strike*', 'fighter jets',
                                         'warplanes', 'shelling', 'shelled'], AFG],
           exclude=_NOT_AFG_TALIBAN + ['fact check', 'fact-check', 'funeral'] + _OLD.NOT_NEW, title=True),
        _R('pakistan_strikes', 4, [PAK, ['strikes', 'bombs', 'bombed', 'hits', 'targets'], AFG,
                                   ['strike', 'strikes', 'killed', 'kills', 'bomb*', 'raid*']],
           exclude=_NOT_AFG_TALIBAN + ['fact check', 'fact-check', 'funeral', 'suicide', 'mosque', 'blast', 'explosion'] + _OLD.NOT_NEW, title=True),
        _R('border_clash', 3, [PAK, ['clash*', 'exchange* fire', 'exchang* fire', 'closes border', 'border closure', 'border closed',
                               'shuts border', 'ceasefire', 'offensive'], AFG], exclude=_NOT_AFG_TALIBAN),
        _R('pakistan_pressure', 2, [PAK, ['deport*', 'expel*', 'refugee*', 'border', 'talks'] + WORDS, AFG], exclude=_NOT_AFG_TALIBAN),
    ],
    'iran_afghanistan': [
        _R('border_clash', 3, [['iran', 'iranian', 'tehran'], ['clash*', 'opened fire', 'border guard*', 'shot dead'], AFG]),
        _R('iran_pressure', 2, [['iran', 'iranian', 'tehran'], AFG + ['helmand', 'hirmand'], ['deport*', 'migrant*', 'refugee*', 'return*',
                                'water', 'dam', 'border', 'trade', 'transit', 'embassy', 'talks']]),
    ],
    'russia_engagement': [
        _R('russia_ties', 2, [RU + ['kabulov', 'lavrov'], AFG, ['recogni*', 'embassy', 'ambassador', 'trade', 'security', 'talks',
                              'visit*', 'cooperation', 'military', 'agreement', 'envoy']]),
    ],
    'china_engagement': [
        _R('attack_on_chinese', 3, [CN, AFG, ['workers', 'nationals', 'citizens', 'restaurant', 'miners'], ['attack*', 'killed', 'bomb*']]),
        _R('china_ties', 2, [CN, AFG, ['mine', 'mining', 'copper', 'oil', 'lithium', 'trade', 'wakhan', 'corridor', 'invest*',
                             'embassy', 'ambassador', 'talks', 'visit*', 'security', 'etim', 'uyghur*']]),
    ],
    'iskp': [
        _R('iskp_attack', 4, [['iskp', 'isis-k', 'is-k', 'isis khorasan', 'islamic state khorasan', 'islamic state in khorasan', 'داعش'],
                              ['attack*', 'bomb*', 'killed', 'claim*', 'blast']], exclude=RETOLD, by_group=True),
        _R('iskp_activity', 2, [['iskp', 'isis-k', 'is-k', 'isis khorasan', 'islamic state khorasan', 'داعش']]),
    ],
    'ttp': [
        _R('ttp_attack', 3, [['ttp', 'pakistani taliban', 'tehreek-e-taliban', 'tehrik-e-taliban', 'tehrik-i-taliban'],
                             ['attack*', 'bomb*', 'killed', 'claim*', 'blast', 'ambush*']], exclude=RETOLD),
        _R('ttp_activity', 2, [['ttp', 'pakistani taliban', 'tehreek-e-taliban', 'tehrik-e-taliban', 'tehrik-i-taliban']]),
    ],
    'un_rights': [
        _R('un_report', 2, [['unama', 'united nations', 'un', 'ohchr', 'human rights watch', 'amnesty', 'special rapporteur'], AFG,
                            ['report*', 'civilian*', 'women', 'girls', 'rights', 'killed', 'apartheid', 'flog*', 'detain*']]),
    ],
    'taliban_kandahar': [
        _R('repression', 2, [AFG, ['women', 'girls', 'flog*', 'execution', 'executed', 'stoning', 'morality', 'decree*', 'akhundzada'],
                             ['ban', 'bans', 'banned', 'public*', 'decree*', 'restrict*', 'law', 'order*', 'detain*', 'flog*']]),
    ],
    'drug_economy': [
        _R('drugs', 2, [AFG, ['methamphetamine', 'meth', 'opium', 'heroin', 'poppy', 'narcotic*', 'drug trafficking', 'unodc']]),
    ],
}
# 'TTP' inside a feed's web address is not the group, so _text() drops links and HTML.

# Pakistan: VECTORS its phrase ladders miss (the Khyber funeral bombing of Dec 24 2026 read as nothing).
MILITANT = ['ttp', 'pakistani taliban', 'tehreek-e-taliban', 'tehrik-i-taliban', 'militant*', 'suicide bomb*', 'suicide attack*',
            'terrorist*', 'gunmen', 'insurgent*', 'baloch liberation army']
KPK = ['khyber', 'pakhtunkhwa', 'peshawar', 'waziristan', 'bannu', 'bajaur', 'kurram', 'dera ismail khan', 'lakki marwat', 'swat',
       'tank district', 'kohat', 'hangu']
VIOLENCE = ['killed', 'kills', 'dead', 'bomb*', 'blast*', 'attack*', 'ambush*', 'gun battle', 'raid*']
SHORT_NAMES = ['bla', 'blf', 'brg']
GROUPS = SHORT_NAMES + ['baloch liberation army', 'baloch liberation front', 'balochistan liberation army', 'balochistan liberation front',
                        'baloch republican guards', 'majeed brigade']
NOT_THE_GROUP = HISTORY + ['fda', 'ema', 'biologics', 'biologic', 'license application', 'licence application', 'vaccine*', 'therapy', 'patients', 'drug',
                           'pharma*', 'heart attack*', 'lung', 'life support', 'bla bla', 'black lives', 'bar association', 'sistan*']
SOUTHWEST = ['southwest pakistan', 'southwestern pakistan', 'south-west pakistan', "pakistan's southwest"]
DEEDS = ['killed', 'kills', 'dead', 'attack*', 'bomb*', 'blast*', 'ambush*', 'hijack*', 'siege', _KILLERS]
BALOCH = ['balochistan', 'baluchistan', 'baloch', 'baluch', 'quetta', 'gwadar', 'reko diq', 'nushki', 'noshki', 'turbat', 'panjgur']
NORTHWEST = ['northwest pakistan', 'northwestern pakistan', 'north-west pakistan', 'north-western pakistan', "pakistan's northwest", 'tirah', 'hangu', 'karak',
             'mohmand', 'orakzai', 'mardan', 'nowshera', 'charsadda', 'swabi', 'buner', 'dera ismail khan']
# An attack that kills ten or more people is L4, on two outlets, as on the Africa pages (Dec 28 2026). "Militants attack
# kills 40 civilians in Khyber Pakhtunkhwa" read L3 on three outlets. The number has to count the dead of this attack:
# not the wounded, not a year's total, not the militants, and not a number that the army gives for its own raid.
_TEN = r"(?:1\d|[2-9]\d|[1-9]\d\d|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[- ]\w+)?|(?:a |two )?dozens?|scores|hundreds)(?![\w,.%-]*\d)(?!-|%)"
_SOME = r"(?:(?:at least|more than|over|nearly|almost|about|around|some|up to|as many as) )?"
_NOT_DEAD = r"(?:injur\w*|wound\w*|hurt|attacks?|hostages?|missing|others|percent|years?|days?|months?|weeks?|hours?|km|houses?|homes|vehicles?|trucks?|locations?|sites?|targets?)"
_MASS_TOLL = re.compile(
    r"\b(?:kill(?:s|ed|ing)?|massacre[sd]?|gun(?:s|ned)? down|shot dead|shoot dead|claims?(?= (?:at least |over |more than )?\S+ (?:more )?lives)) (?:off )?" + _SOME + _TEN + r"(?! (?:(?!and\b|as\b|in\b|at\b)\w+ )?" + _NOT_DEAD + r"\b)"
    r"|\b" + _TEN + r" (?:(?!" + _NOT_DEAD + r"\b)[a-z'-]+ ){0,4}?(?:killed|dead|die|died|slain|massacred|martyred|gunned down|shot dead|lose their lives)\b"
    r"|\bdeath toll\b(?: \w+){0,6}? (?:to|at|hits|reaches|passes) " + _SOME + _TEN)
_ATTACKED = ['attack*', 'ambush*', 'bomb*', 'bomber', 'blast*', 'explosion*', 'gunmen', 'gunman', 'gun down', 'gunned down', 'massacre*', 'militant*',
             'suicide', 'hijack*', 'siege', 'storm*', _KILLERS]
# "Security forces kill 20 in Bannu raid on militants": the army's own number. Civilians among the dead make it count.
_ARMY_RAID = re.compile(r"^(?!.*\b(?:civilians?|villagers|children|women|worshippers|mourners)\b).*?\b(?:forces|troops|soldiers|army|military|police|ctd|rangers|jets)\b"
                        r"(?: [\w'-]+){0,3}? (?:kill|kills|killed|gun down|eliminate[sd]?|neutrali[sz]e[sd]?) " + _SOME + _TEN + r"|\b(?:in|during) (?:\w+ ){0,3}(?:raids?|operations?|ibos?)\b(?!.*\battack)", re.S)
_TOTAL = re.compile(r"\b(?:this|last|past) (?:year|month|decade)\b|\bin (?:20\d\d|january|february|march|april|may|june|july|august|september|october|november|a (?:month|year)|(?:\w+|\d+) (?:weeks|months|years))\b|\bso far\b|\bsince\b")
_NOT_NOW = HISTORY + ['sistan*', _ARMY_RAID, _TOTAL]
PAKISTAN_VECTORS = {
    'afghanistan_border': [
        # "Pakistan invades Afghanistan" is L5 on this page's own ladder. Two outlets have to report it.
        _R('pakistan_ground', 5, [[_PAK_GROUND]], exclude=_NOT_AFG_TALIBAN + ['fact check', 'fact-check'], title=True),
        PROFILES['afghanistan']['pakistan_state'][1],
        PROFILES['afghanistan']['pakistan_state'][2],
        _R('mass_killing', 4, [KPK + NORTHWEST, _ATTACKED, [_MASS_TOLL]], exclude=_NOT_NOW, title=True, attack=True, victims=True),
        _R('militant_attack', 3, [KPK, MILITANT + ['funeral', 'mosque', 'checkpost', 'police', 'convoy', _KILLERS], VIOLENCE + [_KILLERS]], exclude=HISTORY, attack=True),
        PROFILES['afghanistan']['pakistan_state'][3],
    ],
    'balochistan': [
        # Ten or more people killed is L4 on the border line above. Here it waits: L4 on this line also lights China's.
        _R('baloch_attack', 3, [BALOCH + SOUTHWEST, DEEDS, MILITANT + ['separatist*', 'security forces', 'soldiers', 'mine', 'train', 'workers', 'police',
                                                                       'attackers', 'assailants', 'armed men', _KILLERS]],
           exclude=HISTORY + ['sistan*'] + ARMY_OPS, attack=True, told='fact'),
        # A group named as the attacker, beside a place or its target.
        _R('baloch_attack', 3, [GROUPS, DEEDS, BALOCH + ['pakistan*', 'soldiers', 'troops', 'militant*', 'fighters', 'police', 'train', 'convoy']],
           exclude=NOT_THE_GROUP, title=True, attack=True, told='fact'),
        # The group's own word. L3 at most, on two sources that are not its own channels (claim_sources), told as a claim.
        _R('baloch_claim', 3, [GROUPS + ['baloch'], DEEDS + ['responsibility'],
                               BALOCH + ['pakistan*', 'responsibility', 'soldiers', 'troops', 'attack*', 'ambush*', 'bomb*', 'hijack*']],
           exclude=NOT_THE_GROUP + [_ACCUSES], title=True, told='claim'),
        _R('baloch_unrest', 2, [BALOCH, ['protest*', 'insurgen*', 'separatist*', 'security forces', 'shutdown', 'missing persons']],
           exclude=HISTORY),
    ],
    'kashmir': INDIA_VECTORS['pakistan_loc'],
}


# ----------------------------------------------------------------------------
# ENTRY POINTS
# ----------------------------------------------------------------------------
# INDIA'S LINES, AND PAKISTAN'S KASHMIR LINE (Dec 30 2026). Both read the headline, because a news story's text can
# name a film or a report. An essay or an opinion piece is not an event; a story about a film or a book counts from L3 up.
_AN_ESSAY = re.compile(r"\b(?:editorial|opinion|op-ed|essay|explainer|explained|book review)\b", re.I)
_CULTURE = re.compile(r"\b(?:film|movie|bollywood|novel|poems?|poetry|memoir|documentary|podcast)\b", re.I)
# A US report on what China did last year is no event of this week, so it never lifts India above L1. What the
# Pentagon says about a new act is one source, however many papers carry it: L2 at most.
_US_REPORT = re.compile(r"\b(?:pentagon|china military power|us|u\.s\.|american)(?:'s)? (?:(?:defen[cs]e|war) (?:department|dept)(?:'s)? |military |congress\w* |annual )*report\b", re.I)
_US_SAYS = re.compile(r"\bpentagon\b|\b(?:us|u\.s\.|american) (?:defen[cs]e|war) (?:department|dept)\b", re.I)
_STORY_LINES = ('china_lac', 'pakistan_loc', 'us_pressure', 'kashmir')


def story_kind(a):
    """{'skip', 'min', 'max', 'source'}: how much one story can count for the lines above."""
    head = headline_of(a).strip()
    china = has_any(norm(head), CN)
    report, says = china and _US_REPORT.search(head), china and _US_SAYS.search(head)
    return {'skip': bool(_AN_ESSAY.search(head)), 'min': 3 if _CULTURE.search(head) else 1,
            'max': 1 if report else 2 if says else 5, 'source': 'us on china' if report or says else ''}


def _said_long_ago(a):
    """A leader's warning counts for the seven days of the scan, not for the extra day that recency_gate.py allows."""
    try:
        import recency_gate
        when = recency_gate.parse_published(a.get('publishedAt') or a.get('published'))
        return bool(when) and (_datetime.now(_timezone.utc) - when).total_seconds() > SCAN_WINDOW_DAYS * 86400
    except Exception:
        return False


_LINK_DAY = re.compile(r"/(20\d\d)[/-]?(0[1-9]|1[0-2])(?:[/-]?(0[1-9]|[12]\d|3[01]))?[/-]")


def _old_link(url, now):
    """The address of the story gives a day more than ten days ago, whatever date the feed gives (as in Europe's black_sea_ships.py)."""
    m = _LINK_DAY.search(url)
    try:
        return bool(m) and (now - _datetime(int(m[1]), int(m[2]), int(m[3] or 28), tzinfo=_timezone.utc)).days > 10
    except ValueError:
        return False


def _when(a):
    try:
        import recency_gate
        return recency_gate.parse_published(a.get('publishedAt') or a.get('published'))
    except Exception:
        return None


def _own_date(a):
    """The date comes from the outlet itself, not from Google News, which puts new dates on old stories."""
    return bool(a['own_date']) if 'own_date' in a else 'news.google.com' not in str(a.get('url') or a.get('link') or '') and a.get('feed_type') != 'google_news'


def _second_outlets(stories, memory=None):
    """"Pakistan warns India", with nobody named, is the second outlet of the one Pakistani leader who warned India on that day
    (Jan 1 2027: the Daily Times named the army spokesman, and HUM News told the same interview without him). It never makes a
    second leader. Google News puts new dates on old stories, so the same day is not enough. Either the story that names the
    leader carries its outlet's own date, or the two headlines tell the same warning. Returns [(leader, story), ...]."""
    named, unnamed, out = [], [], []
    try:
        now = _datetime.now(_timezone.utc)
        for a in stories:
            head, when = headline_of(a), _when(a)
            if when is None or _old_link(str(a.get('url') or a.get('link') or ''), now):
                continue
            who = _K.speaker(head)
            if who.startswith('pakistan '):
                named.append((when, who, head, _own_date(a)))
            elif _K.pakistan_warns(head) and not asking(a):
                known = memory.leader(head, outlet_of(a)) if memory else ''
                if known:
                    out.append((known, a))
                else:
                    unnamed.append((when, head, a))
        for when, head, a in unnamed:
            day = [n for n in named if abs((n[0] - when).total_seconds()) <= 86400]
            if len({n[1] for n in day}) != 1:
                continue                    # nobody, or two leaders on one day: it does not say whose warning this is
            if any(own_date or _K.same_warning(h, head) for _, _, h, own_date in day):
                out.append((day[0][1], a))
    except Exception:
        pass
    return out


def _leaders(per, carried):
    """One leader's warning is L2, however many outlets carry it. Two leaders make L3, and each needs two outlets:
    Google News put a Dec 29 2026 date on a warning that India's defense minister made in April, in one outlet.
    A warning that names no speaker is the named leader's warning again: _second_outlets() says when it also counts as an outlet."""
    if any(o.startswith('said by ') and o != 'said by ?' for o in per):
        per.pop('said by ?', None)
    for o in [o for o in per if o.startswith('said by ')]:
        if len(carried.get(o, ())) < 2:
            per[o] = min(per[o], 2)
    if len(carried.get('river', ())) < 2 and 'river' in per:
        per['river'] = 1                    # one outlet's story on a shared river moves nothing


LAST_STORIES = {}       # {line: ['L3 rule | outlet | headline', ...]} of the last scan, for the log and for nothing else


def _with_memory(articles, memory):
    """This scan's stories, and the kept warnings that it did not find. A story that is known keeps its first date."""
    out = []
    for a in articles:
        when, first = _when(a), None
        if when:
            first = memory.first_date(headline_of(a), outlet_of(a), when, _own_date(a))
        out.append(dict(a, publishedAt=first.isoformat(), published=first.isoformat()) if first and first < when else a)
    return out + memory.missing({(headline_of(a), outlet_of(a)) for a in articles})


def _scan(articles, ladders, memory=None):
    per = {k: {} for k in ladders}
    rule_at = {k: {} for k in ladders}
    examples = {k: [] for k in ladders}
    fired = {k: 0 for k in ladders}
    claims = {k: [] for k in ladders}
    counted = {k: [] for k in ladders}
    carried = {}                            # which outlets carry each leader's warning
    warned = {}                             # {line: [the stories of a leader's warning]}
    if memory and memory.kept:
        articles = _with_memory(articles, memory)
    for a in articles:
        nt = norm(_text(a))
        kind = story_kind(a) if any(k in _STORY_LINES for k in ladders) else {}
        own_outlet = outlet_of(a)
        for k, rules in ladders.items():
            outlet = own_outlet
            if kind and k in _STORY_LINES and kind['skip']:
                continue
            head = headline_of(a)
            lvl, rname, ev = fire_rules(nt, rules, norm(_K.without_paper(head) if k in _STORY_LINES else head))
            if not lvl:
                continue
            if kind and k in _STORY_LINES:
                if lvl < kind['min']:
                    continue
                if kind['source'] and k == 'china_lac':
                    # "Pentagon warns India about China" is a US opinion of the two, not tension between them.
                    outlet, lvl = kind['source'], min(lvl, 1 if rname == 'china_india_tension' else kind['max'])
                if kind['source'] and k != 'china_lac' and rname in ('india_pak_threat', 'india_pak_tension'):
                    continue                # what a US report says about China, Pakistan and India is no warning
                if rname == 'india_pak_threat':
                    warned.setdefault(k, []).append(a)      # also a story that is over: it says when its warning began
                    if _said_long_ago(a):
                        continue
                    outlet = 'said by ' + _K.speaker(headline_of(a))
                if rname == 'river_dispute':
                    outlet = 'river'
                    carried.setdefault(outlet, set()).add(own_outlet)
            if a.get('kept') and rname != 'india_pak_threat':
                continue                    # only a leader's warning is kept
            if lvl >= 3 and asking(a):
                lvl = 2                     # an article that asks a question isn't an event
            if lvl >= 3 and k == 'balochistan' and _OWN_CHANNEL.search(outlet):
                lvl = 2                     # the group's own channel confirms nothing
            if lvl >= 3 and rname == 'baloch_claim':
                claims[k].append(a)
                lvl = 2                     # a claim never confirms an attack: claim_sources() decides below
            if lvl >= 4 and any(d in nt and _past_event(d, nt) for d in _NAMED_DRILLS):
                lvl = 1                     # last year's named drill, retold, also when "blockade" is the word that fired
            fired[k] += 1
            counted[k].append((lvl, f'L{lvl} {rname} | {outlet} | {headline_of(a)[:110]}' + (' | kept from an earlier scan' if a.get('kept') else '')))
            if lvl > per[k].get(outlet, 0):
                per[k][outlet] = lvl
            rule_at[k].setdefault(lvl, rname)
            if lvl >= 2:
                src = a.get('source')
                examples[k].append({'level': lvl, 'rule': rname, 'evidence': ev,
                                    'title': str(a.get('title', ''))[:150], 'outlet': own_outlet,
                                    'url': a.get('url', ''),
                                    'source': src.get('name', '') if isinstance(src, dict) else str(src or ''),
                                    'publishedAt': a.get('publishedAt') or a.get('published') or ''})
    for k, stories in warned.items():
        second = _second_outlets(stories, memory)
        told = {}
        for who, a in [(_K.speaker(headline_of(a)), a) for a in stories] + second:
            told.setdefault('said by ' + who, []).append((_when(a), outlet_of(a), bool(a.get('kept'))))
        carried.update({who: _WM.outlets(rows) for who, rows in told.items()})
        counted[k] += [(9, 'second outlet | %s | %s -> %s' % (headline_of(a)[:80], outlet_of(a), who)) for who, a in second if not _said_long_ago(a)]
        if memory:
            src = lambda a: a['source'].get('name') if isinstance(a.get('source'), dict) else a.get('source')
            memory.keep([{'title': headline_of(a), 'outlet': outlet_of(a), 'url': a.get('url') or a.get('link') or '', 'source': str(src(a) or ''), 'when': _when(a),
                          'own_date': _own_date(a)} for a in stories if not a.get('kept')],
                        [(headline_of(a), outlet_of(a), who) for who, a in second])
    LAST_STORIES.update({k: [t for _, t in sorted(v, key=lambda x: -x[0])] for k, v in counted.items()})
    out = {}
    for k in ladders:
        _leaders(per[k], carried)
        L = corroborated_level(per[k])
        if L < 3 and claims[k] and claim_sources(claims[k]) >= 2:
            L = 3                           # two sources with one group's claim: L3 at most
            rule_at[k][3] = 'baloch_claim'
            for e in examples[k]:
                if e['rule'] == 'baloch_claim':
                    e['level'] = 3
        # v1.1.0: the strongest stories first, not the first five read. v1.2.0: at
        # the same level, a headline an English reader can read goes first.
        # Jan 1 2027: one story of each leader who warned goes before a second story of the same leader, so the page can name both.
        heard = set()
        for e in examples[k]:
            who = _K.speaker(headline_of(e)) if e['rule'] == 'india_pak_threat' else ''
            e['_again'] = bool(who) and (who == '?' or who in heard)
            heard.add(who)
        examples[k] = sorted(examples[k], key=lambda e: (-e['level'], e.pop('_again'), bool(_NONLATIN.search(e['title']))))[:5]
        peak = max(per[k].values()) if per[k] else 0
        out[k] = {'level': L, 'raw_peak': peak, 'outlets': len(per[k]), 'articles': fired[k], 'rule': rule_at[k].get(L) or '',
                  'held_back_for_corroboration': peak > L, 'examples': examples[k]}
    return out


_PLAIN = {
    'court_case': 'court case', 'fracture': 'split in Philippine politics',
    'beijing_words': 'statement from Beijing', 'mfa_words': 'foreign ministry statement',
    'pla_heavy': 'major military activity', 'attack_or_blockade': 'attack or blockade', 'trade_ships_stopped': 'trade ships stopped near Taiwan',
    'restricted_waters': "Chinese ships in Taiwan's restricted waters", 'closed_zone': 'closed sea or air zone near Taiwan', 'daily_count': 'daily count of aircraft and ships',
    'cuba_as_a_reason': 'Cuba used as a reason for force', 'declared_operation': 'declared operation at sea', 'pla_presence': 'military presence near Taiwan',
    'tao_statement': 'Taiwan Affairs Office statement', 'tao_threat': 'Taiwan Affairs Office threat',
    'xi_on_taiwan': 'Xi on Taiwan', 'xi_on_force': 'Xi on the use of force',
    'econ_measure': 'economic measure', 'econ_link': 'economic tie', 'econ_pressure': 'economic pressure',
    'econ_on_taiwan': 'economic pressure on Taiwan', 'us_arms_taiwan': 'US arms for Taiwan',
    'us_taiwan': 'US and Taiwan', 'us_vn': 'US and Vietnam', 'us_vn_security': 'US and Vietnam security ties',
    'us_india_trade': 'US and India trade', 'us_trade_coercion': 'US trade pressure',
    'taiwan_military': 'Taiwan military', 'japan_on_taiwan': 'Japan on Taiwan',
    'japan_china_friction': 'Japan and China at odds', 'pm_on_china_taiwan': 'prime minister on China and Taiwan',
    'vn_sovereignty': 'Vietnam sovereignty claim', 'vn_maritime_action': 'Vietnam action at sea',
    'loc_fire': 'fire across the Line of Control', 'lac_clash': 'clash on the China border',
    'lac_buildup': 'build-up on the China border', 'india_pak_tension': 'India and Pakistan tension',
    'india_pak_threat': 'India and Pakistan threats', 'india_pak_measure': 'India and Pakistan measures',
    'river_dispute': 'India and Pakistan river dispute', 'kashmir_unrest': 'unrest in Kashmir', 'border_drone': 'drone over the India-Pakistan line', 'air_combat': 'aircraft shot down', 'china_india_tension': 'China and India tension',
    'mdt_invoked': 'defense treaty invoked', 'process': 'talks', 'process_strain': 'talks under strain',
    'scs_presence': 'presence in the South China Sea', 'wps_presence': 'presence in the West Philippine Sea',
    'ttp_activity': 'Pakistani Taliban activity', 'ttp_attack': 'Pakistani Taliban attack',
}


def plain(rule):
    """A rule's name as the reader sees it on a tracker page."""
    return _PLAIN.get(rule) or str(rule or '').replace('_', ' ') or 'reported'


_ACTS_NEAR_TAIWAN = {'attack_or_blockade', 'trade_ships_stopped', 'declared_operation', 'pla_heavy'}


def apply_actor_cooccurrence(tracker, articles, actor_results, level_labels=None):
    """Raise actor levels in place. actor_results: {actor_id: {'level': int, ...}}.
    level_labels: the tracker's ESCALATION_LEVELS ({n: {'label','color'}}), used to keep labels in sync.
    Returns the `cooccurrence` report for the payload."""
    ladders = {k: v for k, v in PROFILES.get(tracker, {}).items() if k in actor_results}
    reads = _scan(articles, ladders)
    report = {'version': MATCHER_VERSION, 'tracker': tracker, 'actors': {}}
    for aid, r in reads.items():
        ar = actor_results[aid]
        before = int(ar.get('level') or 0)
        after = max(before, r['level'])
        if after > before:
            ar['level'] = after
            if level_labels and after in level_labels:
                ar['level_label'] = level_labels[after].get('label', ar.get('level_label'))
                ar['level_color'] = level_labels[after].get('color', ar.get('level_color'))
            mt = ar.setdefault('matched_triggers', [])
            if isinstance(mt, list):
                mt.insert(0, plain(r['rule'] or (r['examples'][0]['rule'] if r['examples'] else '')))
            ta = ar.setdefault('top_articles', [])
            if isinstance(ta, list):
                ta[:0] = [{'title': ex['title'], 'url': ex['url'], 'source': ex['source'],
                           'publishedAt': ex['publishedAt'], 'level': ex['level'],
                           'trigger': plain(ex['rule']), 'via': 'cooccurrence'}
                          for ex in r['examples'][:3]]
        if after and 'article_count' in ar:     # the card's count covers the headlines behind the level
            ar['article_count'] = max(int(ar.get('article_count') or 0), r['articles'])
        if r['level'] >= 4 and r['rule'] in _ACTS_NEAR_TAIWAN:
            # corroborated_level already asked for two outlets. The level gate reads this mark as one kind of
            # support, and still wants a second one above L3. Without it an attack on Taiwan would show L2.
            ar['evidence'] = 'corroborated'
        ar['cooc_level'] = r['level']
        ar['cooc_outlets'] = r['outlets']
        report['actors'][aid] = {'before': before, 'after': after, 'cooc_level': r['level'],
                                 'raw_peak': r['raw_peak'], 'outlets': r['outlets'],
                                 'held_back_for_corroboration': r['held_back_for_corroboration'],
                                 'examples': r['examples']}
    return report


def apply_levels_dict(tracker, articles, actor_levels):
    """Japan-style trackers keep {actor_id: level}. Raises in place; returns the report."""
    proxy = {k: {'level': v} for k, v in actor_levels.items()}
    report = apply_actor_cooccurrence(tracker, articles, proxy)
    for k, v in proxy.items():
        actor_levels[k] = v['level']
    return report


def read_actors(tracker, articles):
    """What the headlines say about each actor: {id: {'level', 'outlets', 'examples'}}."""
    return _scan(articles, PROFILES.get(tracker, {}))


def actors_named(tracker, article):
    """The actor ids whose co-occurrence rules this one article fires."""
    nt = norm(_text(article))
    return [k for k, rules in PROFILES.get(tracker, {}).items()
            if fire_rules(nt, rules, norm(headline_of(article)))[0]]


def vector_cooccurrence(tracker, articles, store=None):
    """-> (vector_levels {name: level}, report). 'india' and 'pakistan'.
    store: (get, set), the tracker's own Redis helpers, to remember which outlets carried a leader's warning."""
    ladders = {'india': INDIA_VECTORS, 'pakistan': PAKISTAN_VECTORS}.get(tracker, {})
    reads = _scan(articles, ladders, _WM.Memory(tracker, store) if store else None)
    levels = {k: r['level'] for k, r in reads.items()}
    return levels, {'version': MATCHER_VERSION, 'tracker': tracker, 'vectors': reads}
