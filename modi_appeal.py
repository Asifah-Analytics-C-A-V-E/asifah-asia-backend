"""
modi_appeal.py -- Asifah Analytics -- India tracker
v1.0.0 -- 27 December 2026

A LEADER WHO ASKS HIS OWN STATES TO TRADE MORE IS NOT MAKING A THREAT.

On Dec 27 2026 two newspapers wrote "PM Modi calls on States to tap into opportunities
from recent FTAs". The tracker reads "PM Modi calls on" as an L3 line, so India rose from
L1 to L2 on a friendly speech about free trade deals. The Hindi and Urdu lines "Modi
appealed" had the same fault.

THE RULE
An appeal counts at L3 only when one of these is true:
  * it is aimed at Pakistan or China, and it is not friendly ("deepen trade");
  * it is aimed at any other country or at the world, and it is about force, pressure or
    trade measures (terror, sanctions, tariffs, a ceasefire);
  * it is aimed at people at home, and it asks them to get ready for conflict, to boycott
    a country's goods, or to give up gold, fuel or travel (the May 2026 gold appeal).
"PM Modi calls on President Murmu" is a visit. It does not count.

It reads one headline or sentence at a time, so a word in the next sentence can't
decide. Direct threats ("Modi warns Pakistan") are other lines and do not come here.

PUBLIC API
  counts(phrase, text) -> bool   False only for a line in APPEALS with no threat in it.
"""

import re

__version__ = '1.0.0'

APPEALS = ('pm modi calls on', 'modi appeal to citizens', 'मोदी ने अपील', 'مودی نے اپیل')

_RIVAL = re.compile(r"\b(?:pakistan\w*|islamabad|rawalpindi|china|chinese|beijing)\b|पाकिस्तान|चीन|پاکستان|چین")
_ABROAD = re.compile(
    r"\b(?:bangladesh\w*|dhaka|nepal\w*|sri lanka\w*|myanmar|maldives|afghanistan|taliban|iran\w*|israel\w*|russia\w*"
    r"|ukrain\w*|canad\w+|turk\w+|united states|u\.?s\.?|washington|trump|putin|zelensky\w*|netanyahu|europe\w*|eu|un|u\.n\."
    r"|united nations|security council|g20|g7|brics|sco|quad|asean|world|global|international|nations|countries"
    r"|neighbou?rs?|both sides|all sides|all parties|west)\b|दुनिया|देशों|अमेरिका|دنیا|ممالک|امریکہ")
_PRESSURE = re.compile(
    r"\b(?:war|wars|ceasefire|truce|restraint|de-?escalat\w*|escalat\w*|hostilit\w*|attack\w*|strike|strikes|terror\w*|militan\w*"
    r"|infiltrat\w*|troops?|border|nuclear|missiles?|sanction\w*|tariffs?|dumping|curbs?|embargo\w*|blockade\w*|boycott\w*"
    r"|retaliat\w*|consequences|isolate|condemn\w*|withdraw\w*|aggression|proxy|trade ban|export ban|import ban)\b"
    r"|आतंक|युद्ध|हमल|सीमा|प्रतिबंध|دہشت|جنگ|حمل|سرحد|پابند")
# At home a tariff or a border fair is ordinary business: only conflict, a boycott or giving things up counts.
_READY = re.compile(
    r"\b(?:prepare\w* for war|war footing|ready for war|war with|war effort|civil defen[cs]e|mock drills?|black-?outs?"
    r"|air raid|shelters?|mobili[sz]e for|mobili[sz]ation|high alert|enemy|infiltrat\w*|cross-border|boycott\w*"
    r"|(?:stop|avoid|shun|give up|not) (?:to )?buy\w* (?:chinese|pakistani|turkish|foreign|gold)"
    r"|(?:avoid|shun|give up|reject) (?:chinese|pakistani|turkish|foreign) (?:goods|products|travel|trips)"
    r"|(?:avoid|stop|cut|suspend|postpone|defer|curb|reduce|limit|give up)\w* (?:\w+ ){0,3}?(?:gold|fuel|petrol|diesel|foreign travel"
    r"|foreign trips|foreign visits|imports|consumption|electricity))\b"
    r"|युद्ध की तैयारी|ब्लैकआउट|मॉक ड्रिल|बहिष्कार|सोना|سونا|بائیکاٹ|بلیک آؤٹ")
_FRIENDLY = re.compile(
    r"\b(?:deepen\w*|boost\w*|strengthen\w*|expand\w*|invest\w*|cooperat\w*|co-operat\w*|partner\w*|friend\w*|celebrat\w*"
    r"|congratulat\w*|greet\w*|yoga|tourism|culture|cultural)\b|सहयोग|تعاون")
_SPLIT = re.compile(r"[.!?।۔;\n|]+(?:\s|$)|\s-\s|\s—\s")


def _one(phrase, line):
    at = line.find(phrase)
    if at < 0:
        return None
    if phrase == 'मोदी ने अपील' or phrase == 'مودی نے اپیل':
        rest, target = line, line           # the one asked usually comes before the verb
    else:
        rest = line[at + len(phrase):]
        target = re.split(r"\bto\b|\bnot to\b|\bover\b|\bagainst\b|,", rest, maxsplit=1)[0]
        if phrase.endswith('calls on') and not re.search(r"\bto\b|\bfor\b|\bover\b", rest):
            return False                    # "calls on President Murmu": a visit
    if _RIVAL.search(target):
        return bool(_PRESSURE.search(rest)) or not _FRIENDLY.search(rest)
    if _ABROAD.search(target):
        return bool(_PRESSURE.search(rest))
    return bool(_READY.search(rest))


def counts(phrase, text):
    """Does this line count at its level? True for every line that is not an appeal."""
    if phrase not in APPEALS:
        return True
    try:
        return any(_one(phrase, line) for line in _SPLIT.split(str(text or '').lower()))
    except Exception:
        return True
