"""
old_strikes.py -- Asifah Analytics -- Asia backend
v1.0.0 -- 1 January 2027

A HEADLINE THAT TALKS ABOUT PAKISTAN'S STRIKES IN AFGHANISTAN IS NOT ALWAYS A NEW STRIKE.

On Jan 1 2027 Pakistan and Afghanistan read L4 on "Pakistan says it carried out more than 160 strikes in
Afghanistan in 2026" (VOA) and "Pakistan rejects India's criticism of Afghanistan strikes" (Pakistan Today).
The newest strike in the news was nine days old. Four kinds of headline tell of no new strike:

  TOTAL   how many strikes there were in a year, in some months, or since a date
  REPLY   Pakistan answers criticism of its strikes, or defends them
  PLAN    Pakistan vows, threatens or plans strikes
  VERDICT what earlier strikes did not achieve

A headline that also tells of a new strike still counts: "first strike of 2027", "fresh strikes", "kills 12".
The patterns read text from asia_signal_matcher.norm(): small letters and straight apostrophes. They stand in
the `exclude` list of the two strike rules, so the 48-hour memory of a confirmed L4 (l4_memory.py) sees that
the rule changed, and drops what the old rule saved.
"""

import re

__version__ = '1.0.0'

_STRIKES = r"(?:(?:air|drone|missile|cross-border) ?)?(?:strikes?|airstrikes?|air-strikes?|raids?|bombings?|attacks?|operations?)"
_COUNT = (r"(?:\d[\d,]*\+?|dozens(?: of)?|scores(?: of)?|hundreds(?: of)?|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|"
          r"(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[- ]\w+)?)")
_MONTH = r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
# A whole year, or a look back at one.
_YEAR = (r"(?:\b(?:in|during|throughout|over|across|for) (?:all of |the whole of |the year )?20\d\d\b|\b(?:in|during|over|throughout) the (?:past|last|whole) year\b|\blast year\b(?!'s)|\bso far\b|"
         r"\byear[- ]end\b|\b(?:annual|yearly)\b|\byear in review\b|\b20\d\d in review\b)")
# A shorter time. It makes a total only beside a number of strikes.
_TIME = (_YEAR[:-1] + r"|\bthis year\b|\b(?:in|during|over|within) (?:the )?(?:past |last )?(?:\w+ )?(?:months|years)\b|\bin " + _MONTH + r"\b|"
         r"\bsince (?!(?:last night|yesterday|midnight|dawn|(?:early |late )?(?:this )?(?:morning|evening|mon|tues|wednes|thurs|fri|satur|sun)))\w)")
# Words that tell of a new strike, also beside a total.
_NEW = (r"(?!.*\b(?:first(?! (?:official|full|public))|second|third|fourth|fifth|sixth|\d+(?:st|nd|rd|th)|latest(?! (?:count|figure|figures|tally|total|data|report))|new(?! (?:year|count|figures|report|data))|fresh|"
        r"deadliest|biggest|largest|worst|heaviest|again|overnight|today|tonight|on (?:mon|tues|wednes|thurs|fri|satur|sun)day)\b)")
TOTAL = re.compile(r"^" + _NEW + r"(?=.*\bpakistan)(?:(?=.*" + _YEAR + r")(?=.*\b" + _STRIKES + r"\b)|"
                   r"(?=.*\b" + _COUNT + r" (?:[\w'-]+ ){0,3}?" + _STRIKES + r"\b)(?=.*" + _TIME + r")).+", re.S)     # has_any() needs a match that is not empty

_PAK = r"\b(?:pakistan(?:i|'s)?|islamabad(?:'s)?|foreign office|fo|ispr)\b"
# Up to four words between Pakistan and what it says, none of them an act.
_WHO = r"(?: (?!(?:launch|carr|conduct|bomb|str[iu]|air|hit|pound|target|kill|raid|shell)\w*)[\w'.-]+){0,4}? "
_ANSWERS = (r"(?:rejects?|rejected|dismiss(?:es|ed)?|rebuffs?|rebuffed|rebuts?|rebutted|rebukes?|rebuked|slams?|slammed|hits? back|fires? back|lash(?:es|ed) out|responds?|responded|reacts?|reacted|"
            r"denounces?|denounced|condemns?|condemned|refutes?|refuted|accuses?|accused|brush(?:es|ed) (?:off|aside)|shrugs? off|trash(?:es|ed))")
_CRITIC = r"(?:critici\w+|condemnations?|censure|remarks?|comments?|statements?|concerns?|objections?|outrage|hypocrisy|double standards?)"
_OTHERS = r"(?:india|new delhi|delhi|un|u\.n\.|unama|united nations|hrw|human rights watch|amnesty)"
REPLY = re.compile(_PAK + _WHO + _ANSWERS + r"\b.{0,70}?\b" + _CRITIC + r"\b"
                   r"|" + _PAK + _WHO + _ANSWERS + r" (?:to |at )?" + _OTHERS + r"(?:'s)? (?:(?:\w+ )?reports?\b|(?:on|over)\b)"
                   r"|" + _PAK + _WHO + r"(?:defends?|defended|justif(?:y|ies|ied))\b.{0,50}?\b" + _STRIKES + r"\b"
                   r"|\b" + _CRITIC + r"\b.{0,70}?\b(?:rejected|dismissed|rebuffed|slammed) by " + _PAK, re.S)

# "Pakistan vows more strikes after raid kills 12 in Kabul" tells of a strike too, so a number of dead keeps it.
PLAN = re.compile(r"^(?!.*\bkill\w*\b(?: [\w'-]+){0,3}? (?:\d|dozens|scores|hundreds|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)).*?" + _PAK + _WHO +
                  r"(?:vow(?:s|ed)?|pledge[sd]?|promise[sd]?|threaten(?:s|ed)?|warn(?:s|ed)?|plan(?:s|ned|ning)?|consider(?:s|ing)?|weigh(?:s|ing)?|mull(?:s|ing)?|ready|prepar(?:es|ed|ing)|"
                  r"will|could|may|might|would|reserves? the right|set to|signals?|hints?) (?:(?!after|following|amid|as|while|since)[\w'-]+ ){0,5}?" + _STRIKES + r"\b", re.S)
VERDICT = re.compile(r"^" + _NEW + r".*?\b" + _STRIKES + r"\b.{0,40}?\b(?:fail(?:s|ed)?|did not|didn't|do not|don't|have not|haven't|will not|won't|cannot|can't) (?:to )?"
                     r"(?:ensure|stop|end|bring|curb|solve|deter|improve|provide|guarantee|work|help|achieve|deliver|restore)\b", re.S)

NOT_NEW = [TOTAL, REPLY, PLAN, VERDICT]


def old_strike(ntext):
    """The name of the kind, or ''. ntext: a headline as asia_signal_matcher.norm() gives it."""
    return next((k for k, rx in (('total', TOTAL), ('reply', REPLY), ('plan', PLAN), ('verdict', VERDICT)) if rx.search(ntext or '')), '')
