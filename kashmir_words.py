"""The words for Kashmir and for India against Pakistan. One list, read by the India page, the Pakistan page
and the Asia matcher (Dec 30 2026).

Why one file: the India list and the Pakistan list had grown apart, and both missed plain headlines. "Army foils
infiltration bid, one terrorist killed" read as nothing when the headline named only Baramulla or Muzaffarabad,
and no Hindi or Urdu headline could read above L1. In the other direction, any story that named both countries and
a word such as "border" read as tension.

How to add a word: a * at the end finds every ending ("infiltrat*"). Names with another meaning stay out:
Mirpur (Dhaka), Nowshera (northwest Pakistan) and Samba (the dance) need the word "sector" or "border" beside them.
Words are plain text here. The levels are in asia_signal_matcher.py."""
import re

# ---------------------------------------------------------------- places
LINE = ['loc', 'line of control', 'ceasefire line', 'لائن آف کنٹرول', 'کنٹرول لائن', 'ایل او سی', 'नियंत्रण रेखा', 'एलओसी']
INDIAN_SIDE = ['jammu', 'j&k', 'j-k', 'srinagar', 'pahalgam', 'baisaran', 'poonch', 'kupwara', 'uri', 'rajouri', 'baramulla', 'sopore',
               'handwara', 'bandipora', 'ganderbal', 'budgam', 'anantnag', 'kulgam', 'pulwama', 'shopian', 'tral', 'kishtwar', 'doda',
               'ramban', 'reasi', 'udhampur', 'kathua', 'akhnoor', 'mendhar', 'sunderbani', 'nowshera sector', 'samba sector',
               'samba border', 'keran', 'machil', 'tangdhar', 'karnah', 'gurez', 'pir panjal', 'rs pura', 'arnia',
               'جموں', 'سری نگر', 'سرینگر', 'پہلگام', 'پونچھ', 'راجوری', 'کپواڑہ', 'بارہمولہ', 'پلوامہ', 'شوپیاں', 'کولگام', 'اننت ناگ',
               'जम्मू', 'श्रीनगर', 'पहलगाम', 'पुंछ', 'राजौरी', 'कुपवाड़ा', 'बारामूला', 'उरी सेक्टर', 'पुलवामा', 'शोपियां', 'कुलगाम',
               'अनंतनाग', 'किश्तवाड़', 'डोडा', 'उधमपुर', 'कठुआ']
PAKISTANI_SIDE = ['azad kashmir', 'azad jammu', 'ajk', 'pok', 'pojk', 'pajk', 'pakistan-occupied kashmir', 'pakistan-administered kashmir',
                  'pakistan-controlled kashmir', 'muzaffarabad', 'rawalakot', 'neelum', 'leepa', 'kotli', 'hajira',
                  'gilgit*', 'skardu', 'آزاد کشمیر', 'مظفرآباد', 'راولاکوٹ', 'وادی نیلم', 'نیلم ویلی', 'کوٹلی', 'گلگت',
                  'पीओके', 'पीओजेके', 'मुजफ्फराबाद', 'गिलगित']
PLACES = LINE + ['kashmir', 'kashmiri', 'kashmiris', 'کشمیر', 'مقبوضہ کشمیر', 'कश्मीर'] + INDIAN_SIDE + PAKISTANI_SIDE
RIVERS = ['chenab', 'jhelum', 'indus', 'ravi river', 'sutlej', 'neelum river', 'kishanganga', 'ratle', 'pakal dul', 'salal', 'baglihar',
          'tulbul', 'sawalkot', 'چناب', 'جہلم', 'سندھ طاس', 'चिनाब', 'सिंधु जल', 'झेलम']
TREATY = ['indus waters', 'indus water treaty', 'water treaty', 'iwt', 'سندھ طاس', 'सिंधु जल']

# ---------------------------------------------------------------- countries and the people who speak for them
INDIA = ['india', "india's", 'indian', 'indians', 'new delhi', 'delhi', 'modi', 'jaishankar', 'rajnath', 'indian army', 'iaf', 'bsf', 'بھارت', 'بھارتی',
         'انڈیا', 'مودی', 'भारत', 'भारतीय', 'बीएसएफ']
PAKISTAN = ['pakistan', "pakistan's", 'pakistani', 'pakistanis', 'pak', 'islamabad', 'rawalpindi', 'shehbaz', 'munir', 'ispr', 'pakistan army', 'paf',
            'khawaja asif', 'ishaq dar', 'bilawal', 'پاکستان', 'پاکستانی', 'پاک فوج', 'خواجہ آصف', 'عاصم منیر', 'وزیر دفاع', 'पाकिस्तान',
            'पाकिस्तानी', 'पाक']
ASIF = re.compile(r"^asif\b|\basif (?:warns|says|threatens)")      # the defense minister by his last name alone
_SPEAKERS = [
    ('pakistan', 'defence minister', r"khawaja asif|^asif\b|\basif warns|pakistan(?:'s|i)? defen[cs]e minister|خواجہ آصف|ख्वाजा आसिफ|وزیر دفاع"),
    ('pakistan', 'army chief', r"\bmunir\b|pakistan(?:'s|i)? army chief|\bcdf\b|\bcoas\b|عاصم منیر|मुनीर"),
    ('pakistan', 'army spokesman', r"\bispr\b|\bdg ispr\b|ahmed sharif|آئی ایس پی آر"),
    ('pakistan', 'prime minister', r"shehbaz|\bpm sharif\b|pakistan(?:'s|i)? (?:pm|prime minister)|شہباز|शहबाज"),
    ('pakistan', 'foreign minister', r"ishaq dar|\bdar (?:warns|says)|pakistan(?:'s|i)? foreign (?:minister|office)|اسحاق ڈار"),
    ('pakistan', 'party leader', r"bilawal|zardari|بلاول|بिलावल"),
    ('india', 'defence minister', r"rajnath|india(?:'s|n)? defen[cs]e minister|राजनाथ|راج ناتھ"),
    ('india', 'prime minister', r"\bmodi\b|india(?:'s|n)? (?:pm|prime minister)|मोदी|مودی"),
    ('india', 'home minister', r"amit shah|अमित शाह"),
    ('india', 'foreign minister', r"jaishankar|\bmea\b|जयशंकर|جے شنکر"),
    ('india', 'army chief', r"dwivedi|india(?:'s|n)? army chief|^army chief|\bcds\b|(?:air|navy|naval) chief|सेना प्रमुख|थलसेना"),
    ('india', 'security adviser', r"\bdoval\b|डोभाल"),
]
_SPEAKERS = [(side + ' ' + who, re.compile(rx, re.I)) for side, who, rx in _SPEAKERS]


# The name of a newspaper is not a place. On Dec 31 2026 "Driver accused in Bengal crash killed in encounter | Hindustan Times Jammu -
# newspaper" (a digital news stand) counted as a fight with militants in Kashmir, and India read L3.
_CITY = r"(?:jammu|srinagar|kashmir|j&k|jammu (?:and|&) kashmir|delhi|new delhi|mumbai|chandigarh|amritsar|lucknow|patna|ranchi|kolkata|pune|punjab|city|main|early)"
_PAPER = re.compile(r"\b(?:the )?(?:hindustan times|times of india|indian express|hindustan|dainik jagran|dainik bhaskar|amar ujala|punjab kesari|the hindu|the tribune|the statesman|"
                    r"the pioneer|daily excelsior|state times|early times|greater kashmir|rising kashmir|kashmir (?:observer|times|life|reader|monitor|images|news service|media service)|"
                    r"jammu links news)\b(?: " + _CITY + r"\b){0,2}(?:,? (?:edition|e-?paper))?(?: ?- ?newspaper)?", re.I)


def without_paper(head):
    """The headline without the name of a newspaper and its city edition."""
    return _PAPER.sub(' ', head)


def speaker(head):
    """Who the warning in a headline comes from: 'pakistan defence minister', or '?' when it names nobody."""
    hits = [(m.start(), key) for key, rx in _SPEAKERS for m in [rx.search(head)] if m]
    return min(hits)[1] if hits else '?'


# "Pakistan warns India of 'far-reaching consequences'" (HUM News, Jan 1 2027) told the army spokesman's interview of that day
# and did not name him. Pakistan has to be the one that warns: "India warns Pakistan" is the other direction.
_PAKISTAN_WARNS = re.compile(
    r"\b(?:pakistan(?:'s|i)?|islamabad|rawalpindi)(?: (?:army|military|armed forces|government|govt|again|also|formally|strongly|once)){0,2} (?:has |have )?"
    r"(?:warn(?:s|ed)?|threaten(?:s|ed)?|caution(?:s|ed)?|(?:issues?|issued|sends?|sent|gives?|gave) (?:[\w-]+ ){0,3}(?:warning|threat))\b.{0,70}\b(?:india|indian|new delhi|delhi)\b"
    r"|\bpakistan(?:'s|i)? (?:[\w-]+ ){0,2}(?:warning|threat) to (?:india|new delhi)\b"
    r"|\bindia(?:n army)? (?:is )?warned by (?:pakistan|islamabad)\b"
    r"|पाकिस्तान (?:ने|की).*भारत.*(?:चेतावनी|धमकी)|پاکستان (?:نے|کی|کا).*(?:بھارت|انڈیا).*(?:خبردار|دھمکی|انتباہ)", re.I)


def pakistan_warns(head):
    """True when the headline says that Pakistan warns India and names nobody."""
    return speaker(head) == '?' and bool(_PAKISTAN_WARNS.search(head.replace('\u2019', "'")))


_SMALL = frozenset("a after against an and another any are as at be by can case for from has have if in into is it its may no not of on or over says said that the this to will with would could might next future "
                   "dg chief army spokesman minister defence defense foreign prime general field marshal new news".split())
_SAME = {w: 'fight' for w in ('confrontation', 'escalation', 'conflict', 'war', 'clash')}
_SAME.update({w: 'provoke' for w in ('misadventure', 'adventurism', 'provocation', 'aggression')})
_SAME.update({w: 'reply' for w in ('response', 'respond', 'retaliation', 'retaliate')})


def same_warning(one, two):
    """Do two headlines tell the same warning? They share two words beside the countries, the speaker and "warns"."""
    def words(h):
        for _, rx in _SPEAKERS:
            h = rx.sub(' ', h)
        h = re.sub(r"pakistan(?:'s|i)? (?:army|military|armed forces|government|govt)", ' ', h, flags=re.I)
        got = {w for w in re.findall(r"[a-z]+(?:-[a-z]+)*", h.lower().replace('\u2019', "'")) if len(w) > 2}
        return {_SAME.get(w, w) for w in got if w not in _SMALL and not w.startswith(('pakistan', 'india', 'warn', 'threat', 'islamabad', 'delhi'))}
    return len(words(one) & words(two)) >= 2


# ---------------------------------------------------------------- acts
FIRE_ACROSS = ['ceasefire violation*', 'violates ceasefire', 'violate ceasefire', 'violated ceasefire', 'violates truce', 'cross-border firing',
               'cross-border fire', 'cross-loc firing', 'loc firing', 'exchange* fire', 'exchang* fire', 'exchange of fire', 'opened fire',
               'opens fire', 'shelling', 'shelled', 'shells', 'mortar*', 'artillery', 'firing along', 'firing across', 'unprovoked fir*',
               'resort* to firing', 'small arms fire']
FIRE_ACROSS_LOCAL = ['فائرنگ', 'گولہ باری', 'سیز فائر', 'गोलीबारी', 'फायरिंग', 'संघर्ष विराम', 'सीजफायर', 'गोलाबारी']
MILITANCY = ['infiltration bid*', 'infiltration attempt*', 'infiltrator*', 'tried to infiltrate', 'trying to infiltrate', 'attempting to infiltrate',
             'infiltrates', 'infiltrated', 'encounter', 'gunfight', 'gun battle', 'firefight', 'terror attack*', 'terrorist attack*', 'militant attack*',
             'militants attack*', 'terrorists attack*', 'terrorists strike', 'militants killed', 'terrorists killed', 'militant killed', 'terrorist killed',
             'intruder killed', 'rebels killed', 'suspected rebels', 'militants gunned down', 'terrorists gunned down', 'terrorist gunned down',
             'terrorists neutralised', 'terrorist neutralised', 'terrorists neutralized', 'terrorist neutralized', 'commander killed',
             'ambush*', 'grenade attack*', 'grenade blast', 'grenade hurled', 'ied blast', 'ied attack', 'landmine blast', 'suicide attack*',
             'suicide bomb*', 'fidayeen', 'car bomb*', 'tourists killed', 'kill* tourists', 'pilgrims killed', 'kill* pilgrims', 'soldier killed',
             'soldiers killed', 'jawan killed', 'jawans killed', 'soldier martyred', 'soldiers martyred', 'jawan martyred', 'policeman killed',
             'cop killed', 'security officer slain', 'officer killed',
             'مقابلہ', 'دراندازی', 'جھڑپ', 'دہشت گرد حملہ', 'نوجوان شہید', 'मुठभेड़', 'घुसपैठ', 'आतंकी ढेर', 'आतंकवादी ढेर', 'आतंकियों को किया ढेर',
             'आतंकी हमला', 'ग्रेनेड हमला', 'जवान शहीद']
# "Kulgam encounter: Lashkar commander shot dead": the order of the words changes, so these two are patterns.
MILITANCY += [re.compile(r"\b(?:terrorists?|militants?|rebels?|intruders?|commander|lashkar|jaish|hizbul|\btrf\b).{0,60}\b(?:killed|shot dead|gunned down|eliminated|neutrali[sz]ed|slain)\b"),
              re.compile(r"\b(?:kills?|killed|guns? down|eliminates?|neutrali[sz]es?)\b.{0,40}\b(?:terrorists?|militants?|rebels?|intruders?|soldiers?|jawans?|tourists?|pilgrims?|policem[ea]n|labou?rers?)\b")]
# The biggest attacks are told in other words: who did it ("gunmen open fire on a bus"), what was hit ("blast near army
# convoy kills 12"), or who died. Each pattern needs an attacker, or a target and deaths, so a gas blast is not in it.
_BY = r"(?:terrorists?|militants?|gunm[ae]n|rebels?|insurgents?|extremists?|fidayeen|attackers?|assailants?|suicide (?:bomber|attacker)s?)"
_DID = r"(?:open(?:s|ed)? fire|opening fire|fir(?:e|es|ed|ing) (?:on|at|upon)|storm(?:s|ed)?|attack(?:s|ed)?|ambush(?:es|ed)?|target(?:s|ed)?|strikes?|struck|raid(?:s|ed)?|barged?|shoots?|shot|guns? down|gunned down|hurl(?:s|ed)?|lob(?:s|bed)?|rams?|rammed|kill(?:s|ed)?|massacred?|spray(?:s|ed)?|blow(?:s)? up|blew up)"
_HIT = r"(?:army|soldiers?|troops|convoy|crpf|bsf|police(?!men? station)|cops?|jawans?|security forces|camp|patrol|paramilitar\w*|tourists?|pilgrims?|yatris?|bus|workers|labou?rers|villagers|civilians)"
_DEAD = r"(?:kill(?:s|ed)?|dead|dies?|died|deaths?|martyred|slain|massacred?)"
_BANG = r"(?:blasts?|explosions?|explosive\S*|bomb(?:s|ing)?|ied|grenades?|car bomb)"
MILITANCY += [re.compile(rf"\b{_BY}\b.{{0,50}}\b{_DID}\b"),
              re.compile(rf"\b(?:attacked|stormed|ambushed|killed|shot|fired (?:on|at|upon)|gunned down|targeted|ambush|attack|hit|raided)\b.{{0,25}}\bby (?:\w+ )?{_BY}\b"),
              re.compile(rf"^(?=.*\b{_BANG}(?!\w))(?=.*\b{_HIT}\b)(?=.*\b{_DEAD}\b).+"),
              re.compile(rf"^(?=.*\b(?:attack(?:ed)?|targeted|gunfire|shooting)\b)(?=.*\b{_HIT}\b)(?=.*\b{_DEAD}\b).+"),
              re.compile(r"आतंकी हमले में.*(?:शहीद|मौत|मारे)"), re.compile(r"دہشت ?گردوں? (?:کا|کے) حمل")]
# Not an attack, although a blast, a target and deaths are in the headline.
MISHAP = ['accidental*', 'accidentally', 'cylinder', 'gas leak', 'boiler', 'transformer', 'heart attack', 'cardiac', 'suicide by', 'dies by suicide', 'fratricid*', 'court told']

# ---------------------------------------------------------------- one army against the other
# A town across the line is enough: "airstrikes on terror camps in Muzaffarabad" does not name Pakistan.
PAKISTANI_TARGETS = PAKISTANI_SIDE + ['balakot', 'bahawalpur', 'muridke', 'sialkot', 'lahore', 'sargodha', 'nur khan', 'chakwal', 'rahim yar khan',
                                      'terror camp*', 'बालाकोट', 'मुरीदके', 'बहावलपुर', 'بالاکوٹ']
INDIAN_TARGETS = INDIAN_SIDE + ['pathankot', 'amritsar', 'adampur', 'bhuj', 'udhampur', 'ladakh']
STRIKE = ['airstrike*', 'air strike*', 'air raid*', 'missile strike*', 'missile attack*', 'drone strike*', 'drone attack*', 'precision strike*', 'surgical strike*',
          'overnight strikes',
          # The name of the May 2025 operation is not a new strike. On Dec 31 2026 "India's 'Operation Sindoor' still underway: Bilawal
          # Bhutto contradicts Pakistan's narrative" counted as India and Pakistan at war. A verb has to say that it starts or strikes now.
          re.compile(r"^(?!.*\b(?:plan\w*|will|would|could|may|might|if|next|possible|ready|how|why)\b).*\b(?:launches|begins|starts|resum(?:es|ed)|restart(?:s|ed)|strikes|hits(?! (?:out|back))|bombs|pounds)\b.{0,60}\boperation sindoor\b"),
          re.compile(r"^(?!.*\b(?:plan\w*|will|would|could|may|might|if|next|possible)\b).*\boperation sindoor 2"),
          re.compile(r"\b(?:fir(?:es|ed|ing)|launch(?:es|ed|ing)?|rain(?:s|ed)?|lobs?)\b.{0,30}\b(?:missiles?|drones? and missiles?|missiles? and drones?)\b"),
          re.compile(r"\bmissiles?\b.{0,20}\b(?:hit|hits|strike|strikes|struck|intercepted|slam|pound)\b"),
          re.compile(r"\b(?:jets?|warplanes?|air force|iaf|paf|fighters?)\b.{0,20}\b(?:strikes?|struck|bombs?|bombed|attacks?|attacked|hits?|pounds?|pounded|targets?)\b"),
          'एयर स्ट्राइक', 'हवाई हमला', 'मिसाइल हमला', 'فضائی حملہ', 'فضائی حملے', 'میزائل حملہ', 'میزائل حملے']
JETS = ['jet', 'jets', 'warplane*', 'fighter plane*', 'aircraft', 'mig', 'mig-21', 'rafale*', 'f-16*', 'jf-17*', 'sukhoi', 'su-30', 'helicopter*', 'طیارہ', 'طیارے', 'विमान']
SHOT_DOWN = [re.compile(r"\b(?:shoots?|shot|shooting|brings?|brought)\b.{0,30}\bdown\b|\bdown(?:s|ed)\b|\bdogfight\b|\bshootdown\b"), 'مار گرا', 'मार गिरा*']
# The same words about May 2025, retold: "Trump says eight jets were shot down".
RETOLD_JETS = ['trump', 'last year', 'conflict', 'in may', 'may 2025', 'rafale debate', re.compile(r"\b(?:were|was|had been) (?:shot down|downed)\b"), re.compile(r"\bshot down (?:in|during|last)\b")]
NOT_A_STRIKE = ['test-fire*', 'test fire*', 'test-launch*', 'tests', 'tested', 'can reach', 'range', 'drill*', 'exercise*', 'factbox', 'what happened', 'timeline', 'condemns']
WARNING = ['warn*', 'threat', 'threats', 'threaten*', 'confrontation', 'military conflict', 'possible conflict', 'war with', 'risk of war', 'ready for war', 'misadventure',
           'painful consequences', 'far-reaching', 'befitting', 'crushing response', 'decisive response', 'stronger response', 'strong response',
           'prepared to strike', 'bigger strike', 'was just a trailer', 'will not spare', re.compile(r"\bteach\w* .{0,25}lesson"),
           'ٹکراؤ', 'تصادم', 'خبردار', 'دھمکی', 'انتباہ', 'منہ توڑ جواب', 'चेतावनी', 'धमकी', 'करारा जवाब', 'मुंहतोड़']
WARNING += [re.compile(r"\b(?:will|would|vows? to|ready to|threatens to) retaliate\b")]
# A noun is not a warning: "raising fresh threats to India", "US report flags growing threat to India".
NOT_A_WARNING = [re.compile(r"\b(?:rais(?:e|es|ing)|pos(?:e|es|ed|ing)|fac(?:e|es|ing)|flags|flagged|growing|rising|emerging|bigg(?:er|est)|major|terror) (?:\w+ ){0,2}threats?\b(?! (?:to|of) (?:attack|strike|war)\b)")]
# A MEASURE IS NEW ON THE DAY THAT IT STARTS. On Dec 31 2026 India read L3 on "Pakistan extends airspace ban" (extended every
# month since April 2025) and on an airline's plans around it. So a verb has to say that one side starts it now.
_STARTS = (r"(?:closes|closed|shuts|bans|banned|bars|barred|blocks|suspends|revokes|cancels|scraps|halts|stops|cuts|"
           r"and (?:pakistan|india) (?:close|shut|ban|bar|suspend|revoke|cancel|scrap|halt|stop|cut))")
MEASURE = [re.compile(rf"\b{_STARTS}\b.{{0,45}}\bairspace\b|\bairspace (?:closed|shut)\b"),
           re.compile(rf"\b{_STARTS}\b.{{0,20}}\b(?:visas?|borders?|attari|wagah|crossings?|ports?|ships?|vessels?|shipping|accord|agreement)\b"),
           re.compile(rf"\b{_STARTS}\b.{{0,20}}\b(?:imports?|exports?|flights?)\b.{{0,12}}\b(?:from|to|with|between) (?:pakistan|india)\b"),
           re.compile(rf"\b{_STARTS}\b.{{0,60}}\b(?:mails?|parcels?|postal)\b"), re.compile(r"\b(?:imposes|slaps|orders|announces)\b.{0,25}\bban\b"),
           re.compile(r"\b(?:expands|widens)\b.{0,20}\b(?:trade|airspace|visa|travel|shipping) ban\b"),
           re.compile(rf"\b{_STARTS}\b.{{0,12}}\btrade\b(?! (?:deal|talks|pact))"),
           re.compile(r"\bexpel(?:s|led|ling)?\b.{0,40}\b(?:citizens|high commissioner|diplomats?|envoys?|officials?|staff(?:ers?)?|high commission\w*|attach[eé]s?|ambassador|nationals)\b"),
           re.compile(r"\bdowngrad(?:es|ed|ing)\b.{0,30}\b(?:ties|relations|missions?)\b"),
           re.compile(r"\bmobili[sz](?:es|ed|ing)\b.{0,30}\b(?:troops|army|forces|reserves|tanks|reservists)\b|\b(?:troops|army|forces) mobili[sz]ed\b"),
           re.compile(r"^(?!.*\b(?:warn\w*|will|would|could|vows?|if|threat\w*)\b).*\bretaliat(?:es|ed|ory|ion)\b"),
           re.compile(r"\brecalls? (?:its |their )?(?:envoys?|high commissioners?|ambassadors?)\b"), 'naval blockade', 'persona non grata',
           re.compile(r"\b(?:withdraws|revokes|ends|scraps)\b.{0,20}\bmost[- ]favou?red"), re.compile(r"\b(?:raises|imposes|slaps)\b.{0,20}\b(?:dut(?:y|ies)|tariffs?)\b.{0,8}\bon (?:pakistani|indian|all)\b"),
           re.compile(r"(?:فضائی حدود|سرحد).{0,20}بند"), re.compile(r"(?:हवाई क्षेत्र|एयरस्पेस|सीमा).{0,20}बंद")]
TREATY_ACT = ['suspends', 'scraps', 'scrapped', 'revokes', 'halts', 'stops', 'blocks', 'cuts off', 'withdraws', 'tears up', 'freezes']
# A measure that goes on, ends or is told again, and what it costs an airline. None of it is a new act of this week.
STANDING = ['extend*', 'extension*', 'renew*', 'prolong*', 'another month', 'one more month', 'further month', 'continu*', 'remain*', 'still', 'stay', 'stays', 'in place', 'abeyance',
            'reopen*', 're-open*', 'lift', 'lifts', 'lifted', 'eases', 'easing', 'resum*', 'restor*', 'allows', 'losses', 'cost', 'costs', 'costing', 'revenue', 'profit*', 'mitigat*',
            'rerout*', 're-rout*', 'longer route*', 'reiterat*', 'reaffirm*', 'months after', 'months since', 'cannot', "can't", 'last year', 'in 2025', 'april 2025', 'may 2025',
            'hormuz', 'red sea', 'houthi*', 'توسیع', 'बढ़ाया', 'बढ़ाई', 'जारी']
# Somebody from a third country speaks: a Turkish member of parliament, the son of Bangladesh's former prime minister. It is no warning by India or Pakistan.
THIRD_PARTY = [re.compile(r"^(?!.*\b(?:pakistan\w*|munir|asif|shehbaz|rajnath|modi|indian?)\b.{0,30}\bwarn).*\b(?:turkish|türkiye|turkiye|turkey|erdogan|bangladesh\w*|dhaka|wazed|hasina|yunus)\b.{0,60}\bwarn")]
# Google News dates this April 2026 warning by India's defense minister Dec 29 2026.
RETOLD_WARNING = [re.compile(r"^(?=.*rajnath)(?=.*unprecedented and decisive).+")]
# What a river story has to say to be an event between the two countries. "Asks India to restore the treaty" is a standing position.
# It is an act (water let go or held back) or an accusation. A river in flood is weather, and one outlet is not enough (_scan).
WATER_ACT = ['releases', 'released', 'release', 'releasing', 'blame*', 'accus*', 'stops flow', 'stopped flow', 'halts flow', 'without notice', 'unannounced',
             re.compile(r"\b(?:stops?|stopped|halts?|halted|cuts?|blocks?|blocked|holds? back)\b.{0,20}\b(?:flow|water|river|chenab|jhelum)\b"),
             'پانی چھوڑ', 'पानी छोड़']
TENSION = ['tension*', 'summon*', 'intruder*', 'infiltrat*', 'intrusion*', 'demarche', 'lodges protest', 'lodges strong protest', 'protests pakistan*',
           'protests india*', 'strong protest', 'strongly protests', 'کشیدگی', 'तनाव']
DRONE = ['drone*', 'quadcopter*', 'uav', 'uavs', 'ڈرون', 'ड्रोन']
CROSS_BORDER = ['cross-border', 'international border', 'ib'] + LINE
# Deaths, clashes or a lockdown in protests on either side of the line. Peaceful politics is not in it.
UNREST = [re.compile(r"\b(?:protest\w*|unrest|march|rally|shutdown|strike)\b.{0,70}\b(?:killed|kill|dead|deadly|deaths?|death toll|firing|clash\w*|crackdown|curfew)\b"),
          re.compile(r"\b(?:killed|kill|dead|deadly|deaths?|death toll|firing|clash\w*|crackdown|curfew)\b.{0,70}\b(?:protest\w*|unrest|march|rally|shutdown)\b"), 'deadly clash*']

# "Residents protest slow response after deadly Kashmir avalanche" (Dec 31 2026): the avalanche was deadly, not the protest.
DISASTER = ['avalanche*', 'landslide*', 'mudslide*', 'cloudburst*', 'earthquake*', 'flood*', 'snow*', 'blizzard*', 'rescue*', 'accident*', 'bus plunge*', 'fire tragedy']

# ---------------------------------------------------------------- what is not an event of this week
OLD_NEWS = ['anniversary', 'years after', 'years since', 'year after', 'years ago', 'a year of', 'year-long', 'memorial', 'remembers', 'remembering',
            'tribute*', 'chargesheet*', 'charge sheet*', 'charge-sheet*', 'nia names', 'nia files', 'verdict', 'convict*', 'sentenced', 'acquit*',
            'in connection with', 'probe widens', 'survivor*', 'year ender', 'year-ender', 'so far this year', 'killed this year', 'this year:',
            'no local terrorist', 'zero local', 'no active', 'terror-free', 'mock drill', 'برسی', 'बरसी',
            'factbox', 'what happened', 'timeline', 'looking back', 'martyrs', re.compile(r"\b\d+(?:st|nd|rd|th)? years? (?:of|on|since|after)\b"),
            re.compile(r"\bends 20\d\d\b"), re.compile(r"\bin 20\d\d[:,]"), re.compile(r"^(?!.*\b(?:militants?|terrorists?|gunm[ae]n|rebels?) (?:kills?|attacks?|storms?|shoots?|ambush)\b).*\b(?:court|tribunal)\b"),
            # Jan 1 2027: "Pahalgam terror attack: Trial in absentia begins against Hafiz Saeed" (Hindustan Times) read as a fight with militants.
            re.compile(r"^(?!.*\b(?:militants?|terrorists?|gunm[ae]n|rebels?) (?:kills?|attacks?|storms?|shoots?|ambush)\b).*(?:\b(?:on|in|face|faces|stand|stands|murder|terror|attack|case)\b.{0,12}\btrial\b|\btrial:|\btrial (?:in|begins|starts|opens|of|against|for|over|resumes|set)\b|\bin absentia\b)"),
            # Army operations of July and August 2025, which Google News gives new dates.
            re.compile(r"\boperation (?:akhal|mahadev|shiv ?shakti)\b"),
            re.compile(r"\b(?:19|20)\d\d (?:attack|massacre|war|clash)")]
PAST_OPERATION = [re.compile(r"\b(?:since|after|during|like|of|following|was just a trailer.*|anniversary of) (?:operation|op) sindoor"), re.compile(r"\bmarka-?i-?haq|marka-?e-?haq|معرکہ حق")]
NOT_CONFLICT = ['film', 'movie', 'book', 'documentary', 'drama', 'finale', 'award', 'awards', 'news wrap', 'cricket', 'hockey', 'football', 'asia cup',
                'world cup', 'ranji', 'trophy', 'wicket*', 'centuries', 'ipl', 'psl', 'match', 'olympic*', 'tourism', 'tourist rush', 'winter wonderland', 'skiing',
                'snow', 'snowfall', 'snowstorm', 'avalanche*', 'landslide*', 'weather', 'heatwave', 'smog', 'chilla*', 'icy', 'cold wave',
                'earthquake*', 'accident', 'plunge*', 'gorge', 'fact check', 'fact-check', 'recipe', 'security grid', 'security shield',
                'multi-layer security', 'security arrangement*', 'over ground worker*', 'overground worker*', 'برفباری', 'بارش', 'बर्फबारी', 'क्रिकेट']
# An alert is not an attack, a year's total is not a new fight, and nobody has checked a rumor.
NOT_YET = ['unverified', 'no confirmed', 'rumour*', 'rumor*', 'think tank*', 'थिंक टैंक',
           re.compile(r"\b(?:possible|likely|potential|feared|fears of|apprehension of|inputs? (?:on|of|about))\b.{0,30}\b(?:infiltrat|attack|terror)"),
           re.compile(r"^(?!.*ढेर).*(?:अलर्?ट|आशंका)"), re.compile(r"20\d\d में \d+ आतंकी"), re.compile(r"\b(?:fatalities|deaths|killings|incidents)\b.{0,60}\bin 20\d\d\b"), re.compile(r"\bin 20\d\d$|\b20\d\d (?:saw|ends|review)\b")]
AFGHAN = ['afghan', 'afghans', 'afghanistan', 'taliban', 'kabul', 'nangarhar', 'kunar', 'khost', 'paktika']

NOT_KASHMIR = OLD_NEWS + NOT_CONFLICT + NOT_YET + AFGHAN
