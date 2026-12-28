"""
afghanistan_l5.py -- Asifah Analytics -- Asia backend
v1.0.0 -- 28 December 2026

WHAT TAKES AFGHANISTAN TO L5

The site owner's rule (Dec 28 2026). L5 means that the event changes the region, not only that the war
is bad. Two or more outlets must report one of these as done:

  kabul    the Taliban lose Kabul, or their government falls
  land     Pakistani ground forces take a city or a province of Afghanistan
  split    Taliban factions fight each other in Kabul or Kandahar

It counts for 7 days after the newest such report, and it stops at once when two outlets report that it
is over (the city is retaken, the troops left). The shared level rule (level_gate.py) then asks for one
more sign, such as talk that has risen since last week or several active threads. Without it, the level
is L4.

STAYS L4: air strikes by both sides, a closed border, a mass-casualty attack in Kabul, a border post or
a district that falls, and a short ground raid.

NEVER COUNTS: a plan, a threat, a denial, a drill, an anniversary (Kabul fell to the Taliban in August
2021), and one side's claim. When the Taliban themselves admit that they lost ground, that is no claim.
"""

import re

import act_watch as W

__version__ = '1.0.0'


def _rx(p):
    return re.compile(p, re.I)


_PLACE = (r"(?:kabul|kandahar|jalalabad|herat|khost|ghazni|gardez|asadabad|lashkar ?gah|zaranj|farah|kunduz|mazar-?e?-?i?-?sharif|sharana|tarin ?kot|qalat|nangarhar|kunar|paktika|paktia|zabul|helmand|nimroz|nuristan|"
          r"logar|laghman|badakhshan|uruzgan|wakhan|badghis|baghlan|balkh|bamyan|bamiyan|parwan|wardak|takhar|faryab)")
_CITY = r"(?:(?:the |all of |whole of |much of |most of |eastern |southern |southeastern |north\w* |afghanistan's |afghan |key |main |second |third |another |border |strategic )*(?:(?:city|province|provincial capital|capital)(?: of)? )?" + _PLACE + \
        r"|(?:the |an? |two |three |key |another |eastern |southern |southeastern |border |major |strategic )*afghan(?:istan's)? (?:[\w-]+ ){0,2}?(?:city|cities|province|provinces|provincial capital))"
# The place itself must be the object: "seize Kandahar" and "seize Kandahar after ...", never "seize Kandahar
# airport" or "hold Kabul responsible".
_NOT_WHOLE = (r"(?=(?: (?:city|province))?(?:\W*$|[,;:.!)]| - | (?:after|as|in|from|with|amid|while|despite|following|under|during|again|overnight|today|on|by|before|since|leaving|killing|forcing|sending|and|"
              r"for (?:the )?(?:first|second|third|fourth|fifth|\d+|days|weeks|a (?:second|third|fourth|week))|to (?:the )?(?:nrf|resistance|rebels?|anti-taliban|opposition|isis|islamic state|pakistan\w*)|without a fight|without resistance|say|says|residents|witnesses|the un|un)\b))")
_TAKE = (r"(?:(?:have |has |had |now |fully |also )*(?:seiz(?:e|es|ed)(?: (?:full )?control of)?|captur(?:e|es|ed)|occup(?:y|ies|ied)|overr[ua]ns?|conquer(?:s|ed)?|tak(?:e|es|en) (?:full |complete )?(?:control of|over)|took (?:full |complete )?(?:control of|over)|"
         r"take|takes|took|hold|holds|held|controls?|controlled|gain(?:s|ed)? control of|win(?:s)? control of|in control of|are in control of))")
_LOST = r"(?:falls?|fell|has fallen|have fallen|(?:is |was |are |were |has been |have been )?(?:seized|captured|occupied|overrun|taken)|under (?:the )?control)"
_PAK = r"(?<!anti-)\bpakistan(?:i|'s)?(?!-)(?: (?:army|military|ground|special|armou?red|regular|paratroopers?))*(?: (?:troops|forces|soldiers|army|military|tanks|commandos|infantry|armou?r|units|columns?|paratroopers))?"
_LAND = [_rx(_PAK + r"(?: (?:backed by|and|with|in|near) [\w ]{3,25}?)? " + _TAKE + " " + _CITY + r"\b" + _NOT_WHOLE),
         _rx(r"\b" + _CITY + r"\b(?: city| province)?(?: \w+){0,2}? " + _LOST + r" (?:to|by|of|into the hands of) (?:the )?" + _PAK + r"\b")]
_NOT_LAND = _rx(r"\bpakistani? taliban\b|\bttp\b|\btehree?k\b|\bpakistani (?:nationals?|militants?|passports?|smugglers?|traders?|goods|rupees?|cricket\w*)\b|\bstage\b|\bpart in\b|\bembassy\b|\bconsulate\b|\btrade\b|\btalks\b|\bdelegation\b|\bpart of\b")

_FOES = (r"(?:(?:the )?(?:nrf|aff|national resistance front|afghanistan freedom front|resistance|anti-taliban|northern alliance|rebels?|opposition|isis(?:-k| khorasan)?|islamic state|is-k|iskp|haqqani|pakistani?|insurgents?)\b[\w' -]{0,30}?)")
_KABUL = [_rx(r"^\W*(?:breaking: )?kabul (?:falls|has fallen)\W*$"), _rx(r"\btaliban\b(?: (?:government|regime|forces|fighters|leaders?|rulers))?(?: \w+)? (?:lose|loses|lost|flee|flees|fled|abandon|abandons|abandoned|driven (?:out of|from)|ousted from|pushed out of|expelled from|withdraw from|withdrew from) "
              r"(?:control of )?(?:the capital,? ?)?kabul\b" + _NOT_WHOLE),
          _rx(r"\bkabul (?:city )?" + _LOST + r" (?:to|by|of|into the hands of) " + _FOES + r"(?:\W*$|[,;:]| (?:after|as|in|from|with|amid|forces|fighters|troops|army|and|following)\b)"),
          _rx(r"\b" + _FOES + r" ?" + _TAKE + r" (?:the )?(?:afghan )?(?:capital,? )?(?:of )?kabul\b" + _NOT_WHOLE),
          _rx(r"\b" + _FOES + r" ?" + _TAKE + r" (?:the )?afghan capital\b"),
          _rx(r"\btaliban (?:government|regime|rule|emirate)(?: in (?:kabul|afghanistan))? (?:has |have |is |was |been )*(?:(?:falls?|fell|fallen)(?=\W*$| (?:after|as|in|to|amid|following|under)\b)|collaps(?:e|es|ed)|toppled|overthrown|ousted|driven from power)\b"),
          _rx(r"\b(?:end of|fall of|collapse of) (?:the )?taliban (?:government|regime|rule)\b")]
_NOT_KABUL = _rx(r"\b(?:falls?|fell|fallen|taken|captured|seized|control)\b.{0,12}\b(?:to|by|of) (?:the )?taliban\b|\btaliban (?:seize|capture|take|took|enter)\w*\b|\bschool\b|\brank\w*|\bsupport\b|\bpopularity\b|\bcricket\w*|\bmatch\b|\bseries\b")

_FACTION = r"(?:(?:rival |opposing |two |warring |competing )+taliban (?:factions?|forces|units|groups|commanders|fighters)|(?:rival |opposing |warring )?factions (?:of|in|within|inside) the taliban|taliban factions?|(?:haqqani|kandahari) (?:network |faction |forces |fighters |loyalists )*(?:and|,) (?:the )?(?:haqqani|kandahari|akhundzada)[\w ]{0,20}|taliban (?:infighting|civil war))"
_FIGHT = (r"(?:exchang(?:e|es|ed|ing) (?:of )?(?:heavy |gun)?fire|trad(?:e|es|ed) fire|gun ?battles?|gunfights?|firefights?|shoot-?outs?|street (?:battles?|fighting)|armed clashes|heavy fighting|fighting (?:erupts|breaks out|spreads|rages|kills|in|between)|"
          r"fight (?:each other|one another|for control|in|street)|fought|clash(?:es|ed)? (?:in|erupt|leave|left|kill|between|with|near|at|break|broke|continue|for control)|clash$|battl(?:e|es|ed) (?:each other|one another|for|in)|open(?:s|ed)? fire|kill(?:s|ed)?|killed)")
_TWO = r"\b(?:kabul|kandahar)\b"
_SPLIT = [_rx(_FACTION + r".{0,40}?\b" + _FIGHT + r".{0,60}?" + _TWO), _rx(r"\b" + _FIGHT + r".{0,30}?" + _FACTION + r".{0,60}?" + _TWO), _rx(_TWO + r".{0,60}?" + _FACTION + r".{0,40}?\b" + _FIGHT), _rx(_TWO + r".{0,40}?\b" + _FIGHT + r".{0,30}?" + _FACTION)]
_NOT_SPLIT = _rx(r"\b(?:clash\w*|fight\w*|battl\w*) over (?!control|the capital|kabul|kandahar)|\bwords?\b|\bverbal\w*|\brift\b|\bpower struggle\b|\bfeud\b|\bpolitical\b|\brhetoric\b|\bpakistani? (?:forces|troops|army|jets|strikes?)\b|\bislamic state\b|\bisis\b|\biskp\b|\bnrf\b|\bresistance\b")

_ADMITS = _rx(r"\btaliban\b(?: \w+){0,2}? (?:admits?|admitted|confirms?|confirmed|acknowledges?|acknowledged|concedes?|conceded)\b")
_DATELINE = r"afghanistan|pakistan|kabul|kandahar|breaking"


def _trust(title):
    """The Taliban's own word counts only when they admit a loss."""
    return r"\btaliban\b" if _ADMITS.search(title) else None


def _where(m):
    """The place in the match, for the page."""
    p = re.search(r"\b" + _PLACE + r"\b", m.group(0), re.I)
    return p.group(0).title() if p else 'an Afghan city or province'


def land(title):
    m = W.done(title, _LAND, trust=_trust(title), dateline=_DATELINE, bar=_NOT_LAND)
    return 'land' if m else ''


def kabul(title):
    return 'kabul' if W.done(title, _KABUL, trust=_trust(title), dateline=_DATELINE, bar=_NOT_KABUL) else ''


def split(title):
    title = re.sub(r"(?i)\b(taliban (?:infighting|civil war|factions?)):", r"\1", W.flat(title))      # a topic, not a speaker
    return 'split' if W.done(title, _SPLIT, trust=_trust(title), dateline=_DATELINE, bar=_NOT_SPLIT) else ''


_OVER_LAND = [_rx(r"\btaliban\b.{0,40}\b(?:retake|retakes|retook|recapture|recaptures|recaptured|regain|regains|regained)\b.{0,40}\b" + _PLACE + r"\b"), _rx(_PAK + r".{0,30}\b(?:withdraw|withdraws|withdrew|withdrawn|pull out|pulls out|pulled out|leave|left)\b.{0,40}\b(?:" + _PLACE + r"|afghanistan|afghan)\b")]
_OVER_KABUL = [_rx(r"\btaliban\b.{0,40}\b(?:retake|retakes|retook|recapture|recaptures|recaptured|regain|regains|regained)\b.{0,40}\bkabul\b")]
_OVER_SPLIT = [_rx(r"\btaliban (?:factions?|rivals|leaders)\b.{0,40}\b(?:truce|ceasefire|reconcile|reconciled|end (?:the )?fighting)\b")]


def _ends(rx):
    return lambda title: bool(W.done(title, rx, trust=r"\btaliban\b|\bpakistan\w*", dateline=_DATELINE))


RULES = [{'id': 'kabul', 'says': kabul, 'over': _ends(_OVER_KABUL)}, {'id': 'land', 'says': land, 'over': _ends(_OVER_LAND)}, {'id': 'split', 'says': split, 'over': _ends(_OVER_SPLIT)}]
SAYS = {'kabul': 'The Taliban lost Kabul.', 'land': 'Pakistani ground forces took a city or a province of Afghanistan.', 'split': 'Taliban factions fight each other in one of their two main cities.'}
WHY = {'kabul': 'Nobody governs the country, people flee to Iran and Pakistan, and Islamic State\u2019s local branch gets room to plan attacks abroad.',
       'land': 'A nuclear state now holds land of its neighbor, and the borders with China and Iran are open to the war.',
       'split': 'Nobody clearly governs the country, and people flee to Iran and Pakistan.'}
RULE = ('L5 needs one of these, reported as done by two or more outlets: Pakistani ground forces take a city or a province, the Taliban lose Kabul, or Taliban factions fight each other in Kabul or Kandahar. '
        'It also needs a second sign, such as talk that has risen since last week. Air strikes, a closed border, a mass-casualty attack or a short ground raid stay at L4.')


def read(articles, redis_get, redis_set, now=None):
    """The event that takes Afghanistan to L5 now, or None: act_watch.watch() with these rules."""
    return next((e for e in W.watch('afghanistan', RULES, articles, redis_get, redis_set, now) if e['on']), None)
