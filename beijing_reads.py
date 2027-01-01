"""
beijing_reads.py -- Asifah Analytics -- Asia backend
v1.3.0 -- 1 January 2027 (the Taiwan page reads threats the same way; ", foreign ministry says" is Beijing speaking)
v1.2.1 -- 1 January 2027 (a US report that China prepares an invasion is no threat by Beijing: the speaker has to say it or order it)
v1.2.0 -- 1 January 2027 (Xi on force is read in the headline: a call for "peaceful ties" and a speech on corruption had read as force)
v1.1.1 -- 31 December 2026 ("justification to attack Taiwan" is no attack: it put China at a false L4)
v1.1.0 -- 31 December 2026 (level rules for China and Taiwan: counts, restricted waters, closed zones, trade ships, an attack)

WHO SPEAKS, WHO BANS AND WHO DRILLS, READ IN THE HEADLINE.

asia_signal_matcher.py asks whether three kinds of words stand in one story. On the China and Taiwan
pages that was not enough. In the scan of Dec 31 2026:
  "Trump signs legislation to ban Chinese cars"                counted as China's economic pressure, L3
  "U.S. imports from Taiwan top China's"                       the same
  "Pentagon report warns China advancing military options"     counted as a warning from Beijing
  "Taiwan condemns China's maritime operations"                the same
  "Suspected Chinese-made underwater drone found"              counted as Chinese forces near Taiwan
and two stories on last year's drill with the word "blockade" would have read as a blockade, L4.

Each test gets a headline from asia_signal_matcher.norm(): lower case, straight quotes. Headlines in
Chinese and other scripts pass, because these word orders are English.
"""
import re
from datetime import datetime, timezone

_OTHER_SCRIPT = re.compile(r'[\u0600-\u06ff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]')
_BODIES = r"(?:ministry|minister|spokes\w+|embassy|ambassador|envoy|officials?|military|president|leader|diplomats?|consul(?:ate| general)?|state media|commander|army|navy|coast guard|government|regulators?|authorities|customs|court|police|(?:general|admiral)(?= (?:says?|warns?|vows?|threatens?|tells?)\b))"
_BEIJING = (r"(?:(?:china|beijing|prc|(?:chinese )?(?<!us )(?<!u\.s\. )(?<!american )(?<!european )mainland|xi jinping|xi|wang yi|taiwan affairs office|tao|pla|people's liberation army|mofcom|global times|china daily)(?:'s)?(?![\w-])"
            r"|(?:china's|chinese|beijing's) (?:[\w-]+ ){0,3}?" + _BODIES + r"\b)")
# A word between Beijing and the verb that gives the verb to somebody else: "China slams US ban", "China faces tariffs".
_SOMEBODY_ELSE = re.compile(r"\b(?:us|u\.s\.|trump|washington|pentagon|american|eu|europe\w*|japan\w*|taiwan\w*|india\w*|australia\w*|faces?|faced|facing|slams?|condemns?|protests?|urges?|decries|fears?|against|over|after|as|amid|hit|by)\b")
# The headline says what somebody claims about China: "Pentagon warns China threatens Taiwan".
_TOLD_BY = re.compile(r"\b(?:warns?|warned|warning|says?|said|fears?|believes?|claims?|accuses?|condemns?|slams?|tells?|urges?|asks?|to|on|against|with|from|for|and|between|of|over|at)\s+(?:that |the )?$")
_US_ON_CHINA = re.compile(r"\bpentagon\b|\b(?:us|u\.s\.|american) (?:(?:defen[cs]e|war|intelligence|military|annual|congress\w*) )+(?:report|department|officials?|agencies|assessment)\b|\breport to congress\b")


def _said(head, verbs, window=6, spare=()):
    """Beijing, then one of the verbs within a few words, with nobody else in between."""
    for m in re.finditer(_BEIJING, head):
        if _TOLD_BY.search(head[:m.start()]):
            continue
        rest = head[m.end():]
        v = re.match(r"((?:[\s,:'\"]+[\w'.-]+){0,%d}?)[\s,:'\"]+(?:%s)\b(?! by\b)" % (window, verbs), rest)
        if v:
            between = v.group(1)
            for w in spare:
                between = between.replace(w, ' ')
            if not _SOMEBODY_ELSE.search(between):
                return True
    return False


_SPEAK = (r"warn\w*|condemn\w*|protests?|protested|threat\w*|vows?|vowed|says?|said|slam\w*|summon\w*|demands?|demanded|accus\w*|rebuk\w*|lodg\w+|oppos\w+|reject\w*|urg\w+|tells?|told|calls?|called|"
          r"punish\w*|sanction\w*|retaliat\w*|promis\w*|pledg\w*|issues?|issued|offers?|offered|announc\w*|hypes?|push\w*|insists?|reiterat\w*|stress\w*|uses?|claims?|claimed|will|takes?|puts?|places?|decr\w+|blasts?|hits? (?:out|back)|lash\w*|asks?|describ\w*|denounc\w*|cit(?:es?|ed)|invok\w+|points? to|pointed to|liken\w*|compar\w+")


def beijing_speaks(head):
    """Beijing is the one that warns, condemns or threatens."""
    if _OTHER_SCRIPT.search(head):
        return True
    if _US_ON_CHINA.search(head) and not re.match(_BEIJING, head):
        return False
    # "..., says Beijing's Taiwan Affairs Office"
    return _said(head, _SPEAK) or bool(re.search(r"\b(?:says?|said|warns?|warned|vows?),? (?:the )?" + _BEIJING + r"(?:\s*$|[ ,.;:]*(?:after|on|as|in|amid|over|following|spokes\w+)\b)", head) and
                                       not re.search(r"\b(?:pentagon|taiwan|taipei|us|u\.s\.|trump|japan|tokyo|manila|lai|report|expert|analyst)\w*(?:'s)? (?:\w+ ){0,2}?(?:warns?|warned|says?|said) (?:the )?" + _BEIJING, head))


_BAN = (r"bans?|banned|banning|restricts?|restricted(?! (?:waters|areas?|zones?|sea|airspace))|halts?|halted|suspends?|suspended|curbs?|curbed|(?:re)?impos\w+|steps? up|blacklist\w*|sanctions?|sanctioned|tighten\w*|blocks?|blocked|slaps?|slapped|"
        r"adds?|added|cuts?|stops?|stopped|limits?|limited|boycott\w*|widens?|expands?|expanded|raises?|raised|threatens?|threatened|retaliat\w*|probes?|launches|launched|announces?|announced|orders?|ordered|weaponi\w+|squeez\w+|detains?|controls?")
_MEASURE = r"(?:bans?|curbs?|restrictions?|controls?|sanctions?|tariffs?|embargo\w*|boycotts?|blacklist|coercion|squeeze|probe)"


def beijing_bans(head):
    """The ban, tariff or export limit is China's own. "US bans Chinese cars" is not."""
    if _OTHER_SCRIPT.search(head):
        return True
    if _said(head, _BAN):
        return True
    own = re.search(r"\b(?:china's|chinese|beijing's) (?:[\w-]+ ){0,3}?" + _MEASURE + r"\b", head)
    if own and not re.search(r"\b(?:cars?|goods|imports|exports to|firms|companies|chips to)\b", own.group(0)):
        return True
    return bool(re.search(r"\b(?:ban(?:ned)?|sanction(?:ed|s)?|curb(?:ed|s)?|restrict(?:ed|ions?)|tariffs?|halted|suspended|blacklisted|imposed)\b[\w\s,'-]{0,25}\bby (?:china|beijing)\b", head))


_LOOKS_BACK = re.compile(r"\b(?:a|one|two|three) years? (?:after|ago|since|on from)\b|\banniversary\b|\blast year(?:'s)?\b|\bin review\b|\blook(?:s|ing)? back\b|\bdropped in\b|\brehearsed\b|\bsimulated\b")
_IDEA = re.compile(r"\b(?:could|would|might|may|scenarios?|wargam\w*|war-gam\w*|hypothetical|analysts?|experts?|study|think tank|explained|explainer)\b|\bgam(?:e|es|ed|ing) out\b|\bhow china\b|^(?:what|why|how|if)\b|\bfears? of\b")
_THING = re.compile(r"\b(?:chinese|china)-made\b|\bshowcas\w+|\bunveil\w*|\b(?:in|new|propaganda|promotional) (?:[\w-]+ ){0,4}video\b|\bvideo (?:shows|of)\b|\bexpo\b|\bmodel of\b|\bdebuts?\b")
_OTHERS_DRILL = re.compile(r"\b(?:taiwan|taiwan's|taiwanese|us|u\.s\.|american|japan|japan's|japanese|philippines?|allies|australia)(?:'s)? (?:(?:military|army|navy|air force|troops|forces|marines|coast guard|and|the|us|u\.s\.|japan|philippines?|allies|to) )*"
                           r"(?:holds?|held|practi[cs]es?|practi[cs]ed|simulates?|rehearses?|trains?|drills?|tests?|stages?|conducts?|prepares?|plans?|begins?|starts?|launch(?:es)?)\b")


def happening_now(head):
    """A Chinese move of this week. Not a report on last year, not an idea, not a new weapon on show, and not
    the drill of somebody else."""
    if _OTHER_SCRIPT.search(head):
        return True
    return not (_US_ON_CHINA.search(head) or _LOOKS_BACK.search(head) or _IDEA.search(head) or _THING.search(head) or _OTHERS_DRILL.search(head))


# ── Level rules (v1.1.0) ──
_ISLANDS = r"(?:kinmen|matsu|pratas|dongsha|penghu|taiping island|itu aba|wuqiu)"
_TAIWAN = r"(?:taiwan|taiwan strait|taipei|" + _ISLANDS + r")"


def a_count(head):
    """Aircraft in a headline that only repeats the morning count of Taiwan's defense ministry, or None."""
    import taiwan_watch
    got = taiwan_watch.read_count(head)
    return got[0] if got else None


def ordinary_count(head):
    """The morning count on a day like most others: L2. A day with 45 or more aircraft is L3 (taiwan_watch.py)."""
    import taiwan_watch
    n = a_count(head)
    return n is not None and n < taiwan_watch.BIG_DAY


def presence(head):
    return happening_now(head) and not ordinary_count(head)


_RESTRICTED = re.compile(r"\b(?:chinese|china's|china|ccg)\b.{0,50}\b(?:coast guard|ships?|vessels?|boats?)\b.{0,60}\b(?:restricted|prohibited|off-limits) (?:waters|zones?|areas?)\b.{0,40}|\b(?:drives?|drove|expels?|expelled|chases?|repels?)\b.{0,30}\bchinese (?:coast guard )?(?:ships?|vessels?)\b.{0,30}\b(?:from|off|out of|near)\b.{0,20}" + _ISLANDS)


def in_restricted_waters(head):
    """Chinese official ships inside the waters that Taiwan closes around its outer islands."""
    return happening_now(head) and bool(_RESTRICTED.search(head)) and bool(re.search(_TAIWAN, head))


_CLOSES = re.compile(r"\b(?:china|beijing|pla|chinese)\b.{0,70}\b(?:no-?fly zones?|no-?sail zones?|clos(?:es|ed|ing|ure of) (?:\w+ ){0,3}(?:airspace|waters|sea|strait|zones?|areas?)|exclusion zones?|danger zones?|seals? off)\b")


def closes_a_zone(head):
    """China closes sea or air near Taiwan. The Yellow Sea is 1,000 km away and does not count."""
    return (happening_now(head) and bool(_CLOSES.search(head)) and bool(re.search(r"\b(?:" + _TAIWAN + r"|fujian|pingtan)\b", head))
            and not re.search(r"\byellow sea\b|\bbohai\b|\bagreement\b|\bdeal\b|\btyphoon\b", head))


_STOPS_SHIPS = re.compile(r"\b(?:china|china's|chinese|pla|ccg)\b.{0,60}\b(?:stops?|stopped|boards?|boarded|boarding|detains?|detained|turns? back|turned back|seiz\w+|intercept\w*|inspects?|inspected|blocks?|blocked|diverts?|diverted)\b.{0,50}"
                          r"\b(?:cargo ships?|container ships?|merchant (?:ships?|vessels?)|commercial (?:ships?|vessels?)|trade ships?|freighters?|tankers?|lng carriers?|bulk carriers?|shipping (?:lanes?|routes?|traffic|to|around|off|near))\b")


def stops_trade_ships(head):
    """China stops or turns back trade ships near Taiwan. A radio check that lets the ship sail on is not this."""
    return happening_now(head) and bool(_STOPS_SHIPS.search(head)) and bool(re.search(_TAIWAN, head)) and not re.search(r"\bsmuggl\w*|\bradio\b|\bfishing\b", head)


_ATTACKS = re.compile(r"\b(?:china|china's (?:military|army|navy|forces)|chinese (?:forces|troops|military|missiles?|army|navy|marines|jets|warplanes|rockets?|bombs?|drones?|paratroopers|commandos|soldiers)|pla|people's liberation army)\b(?:(?!\b(?:drills?|exercises?|says?|warns?|threat\w*|plans?|preparing|prepares?|if|could|would|may|might|cyber\w*|hack\w*|verbal\w*|after|over|deal|practi[cs]\w*|rehears\w*|simulat\w*|train\w*|ready|poised|model\w*|vows?|aims?|never|not|won't|will|wants?|trade|tariffs?|to(?! war\b)|could|can|able|weighs?|whether|how|justif\w*|excuse|pretext|reason|chance|green light|online)\b).){0,40}?"
                      r"\b(?:invades?|invaded|invading|attacks?(?! on\b)|attacked|strikes?(?! on\b)|struck|bombs?|bombed|bombards?|shells?|shelled|fires? (?:\w+ ){0,2}?missiles?|storms?|stormed|seizes?|seized|captures?|captured|occup(?:y|ies|ied)|lands?(?: \w+)? troops|lands?|landed|(?:launch(?:es|ed)?|begins?|began|starts?|started|mounts?|carries out|carried out|unleash\w*)(?: [\w-]+){0,4}? (?:invasion|attacks?|assaults?|landings?|strikes?|bombardment|missiles)|blockades|blockaded|(?:declares?|declared|launch(?:es|ed)?|wages?|starts?|started|begins?|goes to|went to) war|(?<=missiles )hits?|(?<=rockets )hits?|(?<=bombs )hits?)\b"
                      r"(?: (?:on|at|into|against|across|of|with|in))?(?: (?:the|targets|bases|ports|airports|airfields|cities|parts|military|air|naval|main|outer|islands?))*(?: (?:in|on|of|off))?\s+"
                      + r"(?:taiwan's |taiwanese |taiwan-held |taiwan-controlled )?(?:outlying |outer |offshore )?" + _TAIWAN + r"(?:'s)?(?: (?:ports?|airports?|airfields?|capital|air bases?|military bases?|bases|beaches|shores|coast))?(?=\s*$|\s*[,.;:!]|\s+(?:islands?\b|in\b|with\b|from (?:the|all|its|several|two|three|air|sea|land|north|south|east|west|mainland|china)\b|as\b|by\b|after\b|at\b|and\b|overnight\b|today\b|tonight\b|begins\b|coast\b))")
# "Explosions in Taipei as China attacks", "Taiwan says China has attacked its outer islands"
_ATTACKS_TOO = re.compile(r"\b(?:explosions?|blasts|sirens|war|fighting|battles?) (?:\w+ ){0,2}?(?:in|on|over|across|for) (?:the )?" + _TAIWAN + r"\b.{0,20}\b(?:china|chinese (?:\w+ )?(?:forces|troops|military|missiles?|army|navy|marines|jets))(?: \w+)? (?:attacks?|attacked|strikes?|strike|invades?|lands?|landed|begins?)\b"
                          r"|\btaiwan (?:says|confirms|reports) (?:that )?(?:china|chinese (?:forces|troops|military|missiles?)) (?:has |have )?(?:attacked|invaded|struck|bombed|shelled|seized|landed on|blockaded) (?:its|the|our)\b.{0,25}\b(?:islands?|soil|territory|bases?|ports?|cities|capital|coast|beaches|island)\b")
# Odds, polls and debates speak of an attack that has not come.
_NOT_YET = re.compile(r"\b(?:if|until|till|unless|once|before|when|whenever|whether|how|day|moment|scenarios?|plans?|planning|game out|games out|lets?|letting|invites?|join|prepar\w+|will|would|could|might|may|can|should|must|deter\w*|prevent\w*|stop|avoid|justif\w*|excuse|pretext|reason|green light|to respond|would respond|odds|traders?|bets?|bettors|polymarket|kalshi|polls?|survey|expects?|chances?|likel\w+|risk|believes?|fears?|predicts?|forecasts?|warns?|warned|imagin\w*|at (?:the )?(?:un|united nations|g7|g20|summit|wto|who))\b|%")
# Taiwan stands first in the headline: "Taiwan under attack as China launches missile strikes".
_UNDER_ATTACK = re.compile(r"\b" + _TAIWAN + r"(?:'s)?(?: (?:islands?|ports?|airports?|bases?|cities|capital|is|are|comes?|came|now|has been|have been|was|were))* (?:under (?:chinese |full |heavy |military |missile |air )*(?:attack|invasion|fire|bombardment|assault)|(?:invaded|attacked|bombed|shelled|struck|seized|captured|occupied|hit)(?= by\b))")
_FORCE_OF_CHINA = re.compile(r"\b(?:china|chinese|pla|people's liberation army)\b(?:(?!\b(?:hack\w*|cyber\w*|typhoon|tourists?|tariffs?|bans?|disinformation|sanctions?)\b).){0,50}\b(?:missiles?|strikes?|air ?strikes?|rockets?|bombs?|troops|forces|soldiers|marines|warships|jets|military|army|navy|invades?|invasion|assault|landing|attacks?|lands?|drones?)\b")
_NO_WAR = re.compile(r"\b(?:cyber\w*|hack\w*|disinformation|online|critics?|criticism|verbal\w*|economic|tariffs?|typhoon|earthquake|opposition|lawmakers?|spy|espionage)\b")
_BLOCKADES = re.compile(r"\b(?:china|beijing|pla|china's (?:military|navy)|chinese (?:navy|military|forces))\b(?:(?!\b(?:drills?|exercises?|warns?|if|could|would|may|might|plans?|threat\w*)\b).){0,40}?\b(?:imposes?|imposed|declares?|declared|enforces?|begins?|started|starts|announces?|orders?)\b (?:an? |the |full |naval |air |sea |and )*(?:blockade|quarantine)\b(?! (?:drills?|exercises?|simulation))"
                        r"|\b(?:blockade|quarantine) (?:of|on|around) taiwan\b.{0,20}\b(?:in effect|in force|begins|takes effect|under way)\b")


def attack_or_blockade(head):
    """An attack on Taiwan or on its outer islands, or a blockade in force."""
    if any(int(y) < datetime.now(timezone.utc).year - 1 for y in re.findall(r"\b(?:in|of|since) (?:the )?((?:19|20)\d\d)\b", head)):
        return False                        # "Kinmen shelled by Chinese forces in 1958"
    if not happening_now(head) or re.search(r"\bdrills?\b|\bexercises?\b|\bwar games?\b", head):
        return False
    if re.search(r"\bsmuggl\w*|\b(?:film|movie|novel|video game|tv series|documentary)\b", head):
        return False
    first = _UNDER_ATTACK.search(head)
    if first and not _NOT_YET.search(head[:first.start()]) and _FORCE_OF_CHINA.search(head) and not _NO_WAR.search(head) and '?' not in head:
        return True
    found = _ATTACKS.search(head) or _ATTACKS_TOO.search(head) or ('taiwan' in head and _BLOCKADES.search(head))
    # "China attacks Taiwan, warns US to stay out" is an attack. "US warns China attacks Taiwan next" is not.
    return bool(found) and not _NOT_YET.search(head[:found.start()]) and '?' not in head and not re.search(r"\bat (?:the )?(?:un|united nations|g7|g20|summit|wto|who)\b", head)


_CUBA = re.compile(r"\b(?:cuba|cuban|havana)\b")
_AS_A_REASON = re.compile(r"\b(?:force|military|strikes?(?! (?:on |in |against )?(?:cuba|havana))|justif\w*|right to|precedent|same|legitimate|legal|double standards?|hypocri\w*|lesson|sovereign\w*)\b")


def cuba_as_a_reason(head):
    """Beijing names the US strike on Cuba beside Taiwan, with the words of a case for force."""
    return bool(_CUBA.search(head) and re.search(r"\btaiwan\b", head) and _AS_A_REASON.search(head)) and '?' not in head and beijing_speaks(head)


_ENDED = re.compile(r"\b(?:concludes?|concluded|ends?|ended|wraps? up|wrapped up|completes?|completed|finish\w*)\b")


def operation_under_way(head):
    return happening_now(head) and not _ENDED.search(head)


# ── Xi (v1.2.0) ──
# On Jan 1 2027 the China page showed L3 "Xi on the use of force" for these headlines on the New Year address:
# "China's Xi calls for peaceful Taiwan ties", "Xi urges Taiwanese to support 'reunification'". Xi asks for
# reunification every year, so the word alone is no threat of force.
_XI = r"(?:xi jinping|xi|central military commission|china's (?:president|leader)(?: xi(?: jinping)?)?|chinese (?:president|leader)(?: xi(?: jinping)?)?)(?:'s)?(?![\w-])"
_ON_TAIWAN = r"(?:taiwan\w*|taipei|the island|independence|separatis\w+|reunif\w+|unification|outside forces|external forces|foreign forces|interfer\w+)"
_TROOPS = r"(?:armed forces|army|military|troops|forces|pla|navy|air force|soldiers|commanders?|reserv\w+|people's liberation army)"
_TAKE = r"(?:attack|invade|seize|take|retake|capture|strike|blockade|occupy)"
# One list for Xi and for Beijing. Each entry is a threat, an order or a date by itself.
_THREAT = re.compile(
    r"\b(?:(?:use|using|use of|by|with|through) (?:the )?(?:military |armed )?(?:force|means)\b(?! for)|(?:use|using|send|sends|deploy) (?:the )?" + _TROOPS + r" against|military (?:force|action|options?)|force against"
    r"|threat\w*\b[^,;:]{0,40}?\b(?:war|force|invasion|attack|invade|seize|strike|blockade|military)"
    r"|warn\w*\b[^,;:]{0,60}?\b(?:of|means?|risks?|(?:leads?|lead) to|(?:could|will|may) (?:spark|trigger|cause|mean)) (?:\w+ )?(?:war|conflict|bloodshed|clash\w*)|(?:leads?|leading) to war|(?:prepar\w+|ready) for [^,;:]{0,20}landing|combat alert|bloodshed|(?:fac(?:e|ing)|threat\w*|warn\w* of) (?:\w+ ){0,2}?(?:military )?(?:strikes?|military response|retaliation by force)|strikes? back|hit back (?:hard|militarily)|force(?:ful|ful')?'? response|military response|military means|force (?:remains|is|stays) (?:an? |still an )?option|(?:go|going|goes) to war|means? war|war footing|(?:battle|combat) footing"
    r"|(?:ready|readiness|prepar\w+|train\w*|able|capable)\b[^,;:]{0,35}?\b(?:war|combat|battle|conflict|fight\w*|invasion|" + _TAKE + r" (?:taiwan|the island))|war (?:readiness|preparations?|preparedness)|(?:combat|battle|war)[- ](?:read\w+|preparedness|planning)|crushing'? defeat"
    r"|(?:will|vows? to|ready to|must|can) fight (?:for|over|to|any|all|every|whoever|anyone|outside|foreign|the us|japan|taiwan) |fight and win|win (?:a |local )?wars?"
    r"|(?:will|vows? to|orders?\b[^,;:]{0,30}\bto|tells?\b[^,;:]{0,30}\bto|plans? to) " + _TAKE + r" (?:taiwan|the island)|(?:attack|assault|invasion) (?:on|of) taiwan is (?:an option|possible|on the table)|orders? (?:an? |the )?(?:attack|invasion|blockade|strike|assault) "
    r"|(?:(?:high|full|higher|highest|maximum|combat|wartime) alert|raises? (?:the )?alert)|including force|mobili[sz]\w+ (?:of )?(?:the )?(?:\w+ )?" + _TROOPS + r"|mobili[sz]ation order|(?:orders?|authori[sz]es?|approves?|launch\w*|threat\w*) (?:an? |the )?(?:\w+ )?military operations?" +
    r"|ultimatum|war is coming|(?:deadline|timetable|timeline|date) (?:for|on|to) .{0,20}\b(?:taiwan|reunif\w+|unif\w+)|(?:taiwan|reunification) (?:deadline|timetable|timeline)|(?:reunif\w+|unif\w+|taken?)\b[^,;:]{0,25}\bby (?:the year )?20\d\d"
    r"|(?:all |every )?options? (?:is |are |remain )?on the table|(?:not|never) hesitate|decisive (?:measures|action|steps|blow)|at any cost|patience [^,;:]{0,25}(?:run|running|ran) out|sword hangs|face force|will '?strike'? if|(?:or|stop or) face force|sink (?:\w+ ){0,2}(?:carriers?|warships?|ships)|warns (?:of )?war over)\b")
_BLOW = re.compile(r"\b(?:crush\w*|smash\w*|shatter\w*|destroy\w*|destruction|annihilat\w*|wipe\w* out|(?:head-on|heavy) blow|(?:break|bash|crack)\w* (?:\w+ ){0,2}heads?|heads (?:\w+ )?(?:broken|bashed|bloodied)|bloodied|bloody|dead end)\b")
# Words that are a threat only when Beijing says them: others use them about China.
_PRICE = re.compile(r"\b(?:(?:pay (?:the|an?) (?:\w+ )?|(?:heavy|painful|steep|bitter|high)'? )'?price|pay '?(?:heavy|painful|steep)'? price|(?:grave|serious|severe) consequences|counter-?measures|pay dearly|play(?:s|ing)? with fire|(?:stern|strong) (?:warning|response)|fac(?:e|ing) (?:the )?consequences|bear (?:all |the )?consequences)\b")
_KEEPS_FORCE = re.compile(r"\b(?:never|not|won't|will not|refus\w+ to|doesn't|does not|declin\w+ to|no promise to) (?:\w+ )?(?:renounc\w*|rul(?:e|ing) out|give up|hesitate)\b")
_NO_FORCE = re.compile(r"(?:\b(?:rul(?:es?|ed|ing) out|renounc\w+|rejects?|oppos\w+|avoid\w*|without|no|not|never|against|den(?:y|ies|ied)|stops?|prevent\w*)\b|n't) (?:[\w']+ ){0,5}?(?:force|wars?|invasion|invad\w+|attack\w*|deadline|timetable|timeline|fight|ready|military (?:action|conflict))\b"
                       r"|\bwar\b[^,;:]{0,20}\b(?:in nobody's interest|must be avoided|is not an option)\b|\btrade war\b|\bwar ?mongering\b|\bwar on (?:graft|poverty|drugs|pollution)\b")
_MADE_UP = re.compile(r"\b(?:video game|game|film|movie|novel|tv series|drama|documentary|typhoon|floods?|flooding|rain|earthquake|quake|rescue)\b")
_ELSEWHERE = re.compile(r"\b(?:ukrain\w*|russia\w*|iran\w*|israel\w*|gaza|cuba\w*|havana|venezuela\w*|korea\w*|middle east)\b")
# Somebody else tells us about it: "..., Trump says", "US intelligence: Xi ordered", "Lai says Xi threatens".
_OTHER = r"(?:trump|us|u\.s\.|american|washington|pentagon|cia|rubio|hegseth|lai|taiwan\w*|taipei|kmt|japan\w*|tokyo|manila|philippin\w+|india\w*|nato|eu|ex-\w+|former|admiral|general|intelligence|reports?|analysts?|experts?|officials?|study|think tank|source|sources|poll)"
_OTHER_SAYS = re.compile(r",\s*(?!\s|(?:xi|china|china's|chinese|beijing|pla)\b)[\w.' -]{2,35}\b(?:says?|said|warns?|warned|claims?|believes?|fears?)\s*$|^(?!(?:xi|china|china's|chinese|beijing|beijing's|pla|global times)\b)(?:[\w.'-]+ ){0,3}" + _OTHER + r"(?: [\w.'-]+){0,3}:\s")
_TELLS = re.compile(r"(?:[\s,:]+(?!could|would|might|may)[\w'-]+){0,3}?[\s,:]+(?:warns?|warned|tells?|told|threatens?|threatened|vows?|vowed|says?|said)\b")
# "China preparing for Taiwan invasion, warns US report": what somebody reports about China is no threat by China.
_SAYS_OR_ORDERS = re.compile(r"(?:\b(?:warn\w*|threat\w*|vow\w*|sa(?:y|ys|id)|tell\w*|told|order\w*|puts?|rais\w+|mobili\w+|refus\w+|giv\w+|gave|sets?|declar\w*|issu\w+|pledg\w+|insist\w*|call\w*|urg\w+|instruct\w*|sign\w*|authori\w+|approv\w*|promis\w*|announc\w*|will|must|won't|never|not|demand\w*|signal\w*|invok\w*|cit\w+|reserv\w+|boast\w*|speak\w*|ask\w*|want\w*|direct\w*|command\w*|launch\w*)\b|:)")
_REPORTED = re.compile(r"(?:\b(?:warns?|says?|said|warned|finds?|claims?|according to|per|by)|[:,–—-])\s+(?:an? |the |new )?(?:annual )?" + _OTHER + r"(?:'s)?(?: (?:reports?|pentagon|cia|intelligence|officials?|admiral|general|commander|minister|ministry|think tank|study|assessment|defen[cs]e|military|navy|senator|experts?|analysts?|warns?|says?|finds?|shows?|images?|to|congress)){0,4}\s*$")
_OTHER_ACTS = re.compile(r"\b(?:amid|as|after|despite|following)\b|\b" + _OTHER + r"(?:'s)? (?:" + _TROOPS + r" )?(?:" + _TROOPS + r"|puts?|says?|warns?|raises?|mobili[sz]es?|prepares?|orders?|faces?)\b|\b(?:taiwan|japan|us|u\.s\.|lai|washington|tokyo)'s\b(?! (?:outlying|outer))[^,;:]{0,40}$|^[\s,]*(?:faces?|faced|risks?)\b")
_COMPLAINS = re.compile(r"^(?:\s+\w+ly)?[\s,]+(?:condemn\w*|slam\w*|accus\w*|urg\w+|calls? (?:for|on) (?!(?:the |his |china's |chinese )?" + _TROOPS + r")|denounc\w*|oppos\w*|decr\w+|protest\w*|asks?)\b")
_THEN = re.compile(r"\b(?:vows?|warns?|threatens?|orders?|says? it will|promises?|tells?)\b")
_HOME = re.compile(r"\b(?:corrupt\w*|anti-?graft|graft|bribe\w*|party discipline|self-discipline|downfall of the party|econom\w*|growth|consumption|poverty|innovation|technolog\w*|climate|football|culture)\b|腐败|腐敗|反腐|廉政|经济|經濟")
_ABROAD = re.compile(r"\b(?:taiwan\w*|taipei|reunif\w+|pla|people's liberation army|military|armed forces|army|navy|troops?|generals?|commanders?|force|war|combat|japan\w*|philippin\w+|southchinasea)\b|台湾|台灣|统一|統一|解放军|解放軍|军|軍|武力")
_TO_SIMPLE = str.maketrans('稱說認為預測統一動戰備開訓鬥爭準軍絕軟頭慘價習國臺灣獨粉開諾棄擊賴發參機強調數隨時', '称说认为预测统一动战备开训斗争准军绝软头惨价习国台湾独粉开诺弃击赖发参机强调数随时')
_THREAT_ZH = re.compile(r"武统|武力|动武|军事行动|战备|备战|待战|能战|打仗|打赢|打胜|军事斗争准备|动员令|粉碎|意味着战争|就是战争|粉身碎骨|迎头痛击|头破血流|绝不手软|决不手软|挫败台独|死路一条|玩火|(?:惨重|沉重|巨大)代价|最后通牒")
_NOT_ZH = re.compile(r"^.{1,8}(?:称|说|指|警告|认为|预测)(?:习近平|中国|北京|中方|中共|解放军)|美.{0,4}军事行动|反对.{0,4}(?:使用)?武力|停止.{0,12}军事行动|(?:避免|不应|不得|不要|(?<!不承诺)放弃).{0,4}(?:动武|使用武力)|不会.{0,4}(?:动武|使用武力)|^(?:特朗普|川普|赖清德|卢比奥|美|日本|日媒|台媒|台国防|台湾|英|专家|学者)")
_ELSEWHERE_ZH = re.compile(r"乌克兰|俄|伊朗|以色列|加沙|古巴|委内瑞拉|朝鲜|中东")


# "China will use force if ..., foreign ministry says": no other country is named, so this is Beijing's own ministry.
# A bare "defence ministry says" can be Taiwan's, unless the sentence sets a condition.
_OWN_SAYS = re.compile(r"[,:]\s*(?:the |its )?(?:foreign (?:ministry|minister)(?: spokes\w+)?|(?:ministry )?spokes\w+|state media|xinhua|global times|people's daily|cctv|embassy|ambassador|mainland)(?: says?| said| warns?| warned)?\s*$")
_OWN_IF = re.compile(r"\b(?:if|should|unless)\b.*[,:]\s*(?:the |its )?(?:defen[cs]e (?:ministry|minister)|military|army)(?: spokes\w+)?(?: says?| said| warns?| warned)?\s*$")


def _own_words(head):
    return bool(re.match(_BEIJING, head) and (_OWN_SAYS.search(head) or _OWN_IF.search(head)))


def _threatens(head, who):
    """`who` threatens force, gives an order to get ready, or sets a date, and the headline says so as a fact."""
    if '?' in head or '\uff1f' in head or _MADE_UP.search(head) or (_OTHER_SAYS.search(head) and not _own_words(head)) or _REPORTED.search(head):
        return False
    idea = _IDEA.search(re.sub(r"\b(?:could|would|might|may)\b", ' ', head))
    if _US_ON_CHINA.search(head) or _LOOKS_BACK.search(head) or idea or not _ABROAD.search(head):
        return False
    if _ELSEWHERE.search(head) and not re.search(_TAIWAN, head):
        return False                        # words about a war somewhere else
    if _NO_FORCE.search(head) and not _KEEPS_FORCE.search(head):
        return False
    # The threat first, the speaker last: "Japan will suffer 'crushing defeat' if it intervenes, China military says".
    last = re.match(r"(.{12,}?)['\"]?\s*[,:]\s*(?:the )?" + who + r"(?: " + _BODIES + r")*(?:\s*$|\s+(?:says?|said|warns?|warned|vows?|tells?)\b)", head)
    if last:
        quote = last.group(1)
        if (_THREAT.search(quote) or _PRICE.search(quote) or _BLOW.search(quote)) and not _OTHER_SAYS.search(quote) and not _REPORTED.search(quote) and not re.match(r"\W*" + _BEIJING, quote):
            return True
    for m in re.finditer(r"(?<![\w-])" + who, head):
        if _TOLD_BY.search(head[:m.start()]):
            continue
        rest = head[m.end():]
        f = _THREAT.search(rest) or (_KEEPS_FORCE.search(rest) if re.search(r"\bforce\b", rest) else None) or (_BLOW.search(rest) if re.search(r"\b" + _ON_TAIWAN + r"\b", rest) else None)
        if not f:
            continue
        if 'alert' in f.group(0) and not re.search(r"\b" + _TROOPS + r"\b", head):
            continue                        # "warns citizens in Japan to be on high alert"
        before = rest[:f.start()]
        if not _SAYS_OR_ORDERS.search(rest[:f.end()]) and not _own_words(head):
            continue
        if re.search(r"\b(?:could|would|might|may)\b", before) and not _TELLS.match(rest):
            continue                        # "Xi could order an attack" is an idea; "Xi warns it could mean war" is a threat
        if _OTHER_ACTS.search(before) or (_COMPLAINS.search(rest) and not _THEN.search(before) and not re.search(r"read\w+|prepared\w*|planning", f.group(0))):
            continue
        return True
    return False


def _threatens_zh(head):
    h = head.translate(_TO_SIMPLE)
    return bool(_THREAT_ZH.search(h)) and not _NOT_ZH.search(h) and (not _ELSEWHERE_ZH.search(h) or '台' in h)


def xi_on_force(head):
    """Xi threatens force, sets a date, or tells the troops to get ready. Said in the headline, and said by Xi."""
    if _HOME.search(head) and not re.search(_TAIWAN, head):
        return False
    if _OTHER_SCRIPT.search(head):
        return bool(re.match(r'(?:(?!称|说|指|警告|认为|预测).){0,12}习近平', head.translate(_TO_SIMPLE))) and _threatens_zh(head)
    return _threatens(head, _XI) or bool(_PRICE.search(head) and '?' not in head and re.search(_TAIWAN, head) and not _IDEA.search(head) and not _OTHER_SAYS.search(head) and _said(head, _SPEAK) and re.search(r"(?<![\w-])" + _XI, head))


def xi_on_coercion(head):
    """False for a speech at home: corruption in the party, the economy. Those words say nothing on Taiwan."""
    return not _HOME.search(head) or bool(_ABROAD.search(head))


_TRADE = re.compile(r"\b(?:tariffs?|trade|chips?|semiconductors?|cars?|vehicles?|exports?|imports?|supply chains?|entity list|port fees|tech\w*|tiktok|visas?)\b")
_HARD = re.compile(r"\b(?:arms|weapons|military|force|independence|separatis\w*|troops|warships?|blockade|war)\b(?! on (?:trade|tariffs)\b)")


def threat_in_headline(head):
    """Beijing threatens, and the headline holds the threat. The body of almost every story on Taiwan says that China
    "has not ruled out the use of force", which is background and no news. Countermeasures over chips or cars are trade, not force."""
    if _TRADE.search(head) and not _HARD.search(head):
        return False
    if _OTHER_SCRIPT.search(head):
        return _threatens_zh(head)
    if _threatens(head, _BEIJING):
        return True
    return bool(_PRICE.search(head)) and '?' not in head and not _OTHER_SAYS.search(head) and xi_on_coercion(head) and beijing_speaks(head)


def threat_on_taiwan(head):
    """The Taiwan page: a threat by Xi or by Beijing, read the same way as on China's page."""
    return threat_in_headline(head) or xi_on_force(head)


def said_in_headlines(phrase, articles):
    """The stories whose headline holds the phrase. In the body it is background."""
    import asia_signal_matcher as M
    return [a for a in articles if M.phrase_in(phrase, M.norm(M.headline_of(a)))]


# Sentences, not acts. Words lift a country to L3 at most (the level rule: L4 needs an act).
WORDS_ONLY = ('independence means war', 'taiwan independence means war', 'reunification by force', 'shoot fish in a barrel')
