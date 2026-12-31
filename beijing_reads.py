"""
beijing_reads.py -- Asifah Analytics -- Asia backend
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

_OTHER_SCRIPT = re.compile(r'[\u0600-\u06ff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]')
_BODIES = r"(?:ministry|minister|spokes\w+|embassy|ambassador|envoy|officials?|military|president|leader|diplomats?|consul(?:ate| general)?|state media|commander|army|navy|coast guard|government|regulators?|authorities|customs|court|police)"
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
_IDEA = re.compile(r"\b(?:could|would|might|may|scenarios?|wargam\w*|war-gam\w*|hypothetical|analysts?|experts?|study|think tank|explained|explainer)\b|^(?:what|why|how|if)\b|\bfears? of\b")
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


_ATTACKS = re.compile(r"\b(?:china|china's (?:military|army|navy|forces)|chinese (?:forces|troops|military|missiles?|army|navy|marines|jets)|pla|people's liberation army)\b(?:(?!\b(?:drills?|exercises?|says?|warns?|threat\w*|plans?|preparing|prepares?|if|could|would|may|might|cyber\w*|hack\w*|verbal\w*|after|over|deal)\b).){0,40}?"
                      r"\b(?:invades?|invaded|invading|attacks?|attacked|strikes?|struck|bombs?|bombed|bombards?|shells?|shelled|fires? (?:\w+ ){0,2}?missiles?|storms?|stormed|seizes?|seized|captures?|captured|occup(?:y|ies|ied)|lands?(?: \w+)? troops|lands?|landed|(?:invasion|attack|assault|landing))\b"
                      r"(?: (?:on|at|into|against|across|of))?(?: (?:the|targets|bases|ports|airports|airfields|cities|parts|military|air|naval|main|outer|islands?))*(?: (?:in|on|of|off))?\s+"
                      + _TAIWAN + r"(?:'s)?(?: (?:ports?|airports?|airfields?|capital|air bases?|military bases?|bases))?(?=\s*$|\s*[,.;:!]|\s+(?:islands?\b|in\b|with\b|from\b|as\b|by\b|after\b|at\b|and\b|overnight\b|today\b|tonight\b|begins\b|coast\b))")
_BLOCKADES = re.compile(r"\b(?:china|beijing|pla|china's (?:military|navy)|chinese (?:navy|military|forces))\b(?:(?!\b(?:drills?|exercises?|warns?|if|could|would|may|might|plans?|threat\w*)\b).){0,40}?\b(?:imposes?|imposed|declares?|declared|enforces?|begins?|started|starts|announces?|orders?)\b (?:an? |the |full |naval |air |sea |and )*(?:blockade|quarantine)\b(?! (?:drills?|exercises?|simulation))"
                        r"|\b(?:blockade|quarantine) (?:of|on|around) taiwan\b.{0,20}\b(?:in effect|in force|begins|takes effect|under way)\b")


def attack_or_blockade(head):
    """An attack on Taiwan or on its outer islands, or a blockade in force."""
    if not happening_now(head) or re.search(r"\bdrills?\b|\bexercises?\b|\bwar games?\b", head):
        return False
    return bool(_ATTACKS.search(head)) or (bool(_BLOCKADES.search(head)) and 'taiwan' in head)


_CUBA = re.compile(r"\b(?:cuba|cuban|havana)\b")
_AS_A_REASON = re.compile(r"\b(?:force|military|strikes?|justif\w*|right to|precedent|same|legitimate|legal|double standards?|hypocri\w*|lesson|sovereign\w*)\b")


def cuba_as_a_reason(head):
    """Beijing names the US strike on Cuba beside Taiwan, with the words of a case for force."""
    return bool(_CUBA.search(head) and re.search(r"\btaiwan\b", head) and _AS_A_REASON.search(head)) and '?' not in head and beijing_speaks(head)


_ENDED = re.compile(r"\b(?:concludes?|concluded|ends?|ended|wraps? up|wrapped up|completes?|completed|finish\w*)\b")


def operation_under_way(head):
    return happening_now(head) and not _ENDED.search(head)
