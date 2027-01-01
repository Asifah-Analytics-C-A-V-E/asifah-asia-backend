"""Run: python tests/test_old_strikes.py   (no network, no Redis)

A headline that talks about Pakistan's strikes in Afghanistan is not always a new strike (old_strikes.py).
On Jan 1 2027 a year's total by VOA and an answer to India's criticism put Pakistan and Afghanistan at L4."""
import contextlib
import io
import os
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
import asia_signal_matcher as M
import l4_memory
import old_strikes as O
import war_floor as W

bad = 0


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def level(title, rules):
    n = M.norm(M.headline_of({'title': title}))
    return M.fire_rules(n, rules, n)[0]


# Real headlines of 2026 and Jan 1 2027, and others in their form.
NEW = """Pakistan carries out airstrikes in eastern Afghanistan, causing multiple casualties
Pakistan and the Taliban exchange airstrikes for second time this month
At least 12 killed as Pakistan launches deadly air raids on Afghanistan
Pakistan's airstrikes rock Afghanistan's Paktika, killing nearly dozen Fitna al Khawarij militants
Pakistani strikes kill civilians in Afghanistan's Paktika; Kabul retaliates
Afghan Taliban says 12 killed in fresh Pakistani airstrikes in Paktika province
Pakistani Airstrike in Afghanistan’s Paktika Kills at Least 12, Taliban Says; Islamabad Claims 19 Militants Dead
Pakistan claims to have killed at least 70 militants in strikes along Afghan border
Afghanistan promises ‘appropriate response’ after deadly Pakistani strikes
Pakistan launches airstrikes against Afghan-based ‘militants’ it blames for cross-border attacks
Afghanistan says six civilians killed in Pakistan strikes
Pakistan says cross-border strikes targeted terrorists, rejects Afghanistan’s allegations
Pakistan launches first airstrikes on Afghanistan of 2027, 9 killed
Pakistan launches fresh strikes in Afghanistan, rejects criticism
Pakistani airstrikes kill 14 in Khost in deadliest attack this year, Taliban say
Pakistan bombs Kabul for first time since October, killing 7
Pakistan carries out three airstrikes in Kabul since Friday night, killing 5
Pakistan strikes Kandahar, vows more strikes until Taliban act, 8 killed
Pakistan vows more strikes after air raid kills 12 in Kabul
Taliban vow revenge after Pakistani airstrikes kill 10 in Kunar
Pakistan warns Taliban after airstrikes hit Kabul
Pakistan conducts 7 airstrikes in Afghanistan, kills 30 militants
Pakistan strikes Afghanistan again, dismisses UN concerns
Pakistan strikes Kabul again as 160 strikes in 2026 failed to stop TTP
UN condemns Pakistani airstrikes that killed 12 in Afghanistan
Pakistan confirms Sunday airstrikes on 7 camps in Afghanistan
Pakistan air strikes hit Afghanistan on first day of new year""".split('\n')
OLD = {'total': """Pakistan says it carried out more than 160 strikes in Afghanistan in 2026
Pakistan says it carried out more than 160 strikes in Afghanistan in 2026 - VOA - Voice of America English News
Pakistan carried out over 160 airstrikes in Afghanistan last year: DG ISPR
DG ISPR: Pakistan conducted 163 strikes inside Afghanistan in 2026, hundreds of terrorists killed in airstrikes
Pakistani airstrikes killed 400 Afghan civilians in 2026, UN says
Year in review: Pakistan's airstrikes on Afghanistan
Dozens of Pakistani airstrikes hit Afghanistan since October""",
       'reply': """Pakistan rejects India's criticism of Afghanistan strikes
Pakistan dismisses India’s criticism of its Afghanistan strikes, urges it to stop backing militancy
Pakistan rebuts India on Afghan airstrikes
Pakistan’s military rejects UN report alleging hundreds of civilian deaths in airstrikes on Afghanistan
FO rejects India’s ‘absurd and unwarranted’ statement on Pakistan’s airstrikes in Afghanistan
Pakistan accuses India of selective outrage over Afghanistan airstrikes
Pakistan defends airstrikes in Afghanistan at UN Security Council
India's criticism of Afghanistan airstrikes rejected by Pakistan""",
       'plan': """Pakistan military vows to continue cross-border strikes against militants in Afghanistan - Arab News PK
Pakistan warns of more airstrikes in Afghanistan if TTP attacks continue
Pakistan says it will continue airstrikes in Afghanistan
Pakistan threatens further airstrikes on Afghanistan""",
       'verdict': """Taliban Spox: Pakistan’s Strikes on Afghanistan Failed to Ensure Security - thekabultribune.com"""}
PK, AF = M.PAKISTAN_VECTORS['afghanistan_border'], M.PROFILES['afghanistan']['pakistan_state']

print('1. A new strike is L4 on both pages')
for t in NEW:
    check(t[:90], level(t, PK) == level(t, AF) == 4, (level(t, PK), level(t, AF), M.old_strike(t)))
print('2. A total, a reply, a plan and a verdict are not')
for kind, titles in OLD.items():
    for t in titles.split('\n'):
        check('%s: %s' % (kind, t[:80]), M.old_strike(t) == kind and level(t, PK) < 4 and level(t, AF) < 4, (M.old_strike(t), level(t, PK), level(t, AF)))

print('3. The scan of Jan 1 2027, 22:03 UTC')
TODAY = [('Pakistan says it carried out more than 160 strikes in Afghanistan in 2026 - VOA - Voice of America English News', 'Google News'), ('Pakistan says it carried out more than 160 strikes in Afghanistan in 2026', 'voanews.com'),
         ("Pakistan rejects India's criticism of Afghanistan strikes", 'pakistantoday.com.pk'), ('Pakistan military vows to continue cross-border strikes against militants in Afghanistan - Arab News PK', 'Google News'),
         ('Taliban Spox: Pakistan’s Strikes on Afghanistan Failed to Ensure Security - thekabultribune.com', 'Google News')]
STRIKE = [('Pakistani airstrikes kill 9 in Khost, Taliban say - Reuters', 'Google News'), ('Pakistan launches airstrikes in eastern Afghanistan - AP News', 'Google News')]
NOW = datetime.now(timezone.utc)


def rows(pairs, now=NOW):
    return [{'title': t, 'source': s, 'url': 'https://example.org/%d' % i, 'published': (now - timedelta(hours=3)).isoformat()} for i, (t, s) in enumerate(pairs)]


def reads(pairs):
    return M.vector_cooccurrence('pakistan', rows(pairs))[1]['vectors']['afghanistan_border'], M.read_actors('afghanistan', rows(pairs))['pakistan_state']


p, a = reads(TODAY)
check('neither page reads L4 from it', p['level'] < 4 and a['level'] < 4, (p['level'], a['level']))
p, a = reads(TODAY + STRIKE)
check('a new strike on two outlets beside it is L4 on both', p['level'] == a['level'] == 4, (p['level'], a['level']))
check('and the page names the new strike', all('2026' not in e['title'] for e in p['examples'] if e['level'] == 4), p['examples'])

print('4. The 48-hour memory lets the wrong L4 go, and keeps a real one')


class Store(dict):
    def set_(self, k, v, ttl=None):
        self[k] = v
        return True


def before(rules):
    """The same rules without old_strikes.py, as they stood on Jan 1."""
    strip = lambda r: dict(r, exclude=[x for x in r['exclude'] if x not in O.NOT_NEW])
    return {k: [strip(r) for r in v] for k, v in rules.items()}


def page(n):
    return {'theatre_level': n, 'level_gate': {'raw_level': n}, 'level_explainer': {'sentence': '', 'headline': 'Top', 'outlet': 'X'}}


def hold(st, k, n, pairs, now, rule, own=None):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        r = W.hold(page(n), k, rows(pairs, now), st.get, st.set_, now=now, own=own, rule=rule, level_keys=('theatre_level',))
    return r['theatre_level'], out.getvalue()


def own(pairs):
    return {'title': pairs[0][0], 'url': 'https://example.org/0', 'outlets': ['a', 'b'], 'titles': [t for t, _ in pairs]}


LATER, QUIET = NOW + timedelta(hours=12), [('School year starts in Pakistan - BBC', 'Google News')]
for k, new in (('pakistan', M.PAKISTAN_VECTORS), ('afghanistan', M.PROFILES['afghanistan'])):
    old = before(new)
    check('%s: the rule has a new fingerprint' % k, l4_memory.fingerprint((old, M.pakistan_ground)) != l4_memory.fingerprint((new, M.pakistan_ground)))
    st = Store()
    hold(st, k, 4, TODAY, NOW, (old, M.pakistan_ground), own(TODAY))
    check('%s: the old code had saved the wrong L4' % k, 'four' in (st.get('%s:truce_state' % k) or {}))
    same = hold(Store(st), k, 3, QUIET, LATER, (old, M.pakistan_ground))[0]
    check('%s: the old code keeps it at the next scan' % k, same == 4, same)
    n, said = hold(st, k, 3, QUIET, LATER, (new, M.pakistan_ground))
    check('%s: the new code reads L3 at the next scan' % k, n == 3 and 'ended (rule)' in said and 'four' not in st['%s:truce_state' % k], (n, said))
    st = Store()
    hold(st, k, 4, STRIKE, NOW, (new, M.pakistan_ground), own(STRIKE))
    n = hold(st, k, 3, QUIET, LATER, (new, M.pakistan_ground))[0]
    check('%s: a real strike still holds L4 twelve hours later' % k, n == 4, n)

print('FAILED: %d' % bad if bad else 'all passed')
sys.exit(1 if bad else 0)
