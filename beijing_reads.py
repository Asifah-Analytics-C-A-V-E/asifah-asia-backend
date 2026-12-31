"""
beijing_reads.py -- Asifah Analytics -- Asia backend
v1.0.0 -- 31 December 2026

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
          r"punish\w*|sanction\w*|retaliat\w*|promis\w*|pledg\w*|issues?|issued|offers?|offered|announc\w*|hypes?|push\w*|insists?|reiterat\w*|stress\w*|uses?|claims?|claimed|will|takes?|puts?|places?|decr\w+|blasts?|hits? (?:out|back)|lash\w*|asks?|describ\w*|denounc\w*")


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
