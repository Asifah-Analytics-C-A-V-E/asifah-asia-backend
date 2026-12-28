"""Run: python tests/test_pakistan_accidents.py   (no network, no Redis)

A mine blast, a crash or a fire in Pakistan is not an attack, also when soldiers or miners die. It is
an attack when a report names gunmen, a bomb or a claim. "Cause unknown" is not an attack, and a
later headline that names attackers counts on its own.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import asia_signal_matcher as m  # noqa: E402
import level_reasons as lr  # noqa: E402

FAILS = []
OUTLETS = ('Dawn', 'Reuters', 'Al Jazeera', 'AP')


def check(name, got, want):
    ok = got == want
    print('%s  %s  (got %r, want %r)' % ('PASS' if ok else 'FAIL', name[:120], got, want))
    if not ok:
        FAILS.append(name)


def arts(*titles, body=''):
    return [{'title': '%s - %s' % (t, o), 'source': {'name': o}, 'url': 'https://%s.example/%d' % (o.replace(' ', '').lower(), i),
             'description': body or t} for i, (t, o) in enumerate(zip(titles, OUTLETS))]


def level(vector, *titles, body=''):
    return m.vector_cooccurrence('pakistan', arts(*titles, body=body))[0][vector]


def reads(vector, title, body=''):
    """The level when two outlets carry the headline."""
    return level(vector, title, title, body=body)


# Balochistan, real headlines of 2020-2026 (the place added in brackets where the summary held it).
ACCIDENTS = [
    'Death toll rises to at least 34 after blast at coal mine near Quetta',
    'At least 15 killed in coal mine blast near Quetta',
    'Pakistan coal mine explosion kills at least 32 miners [Balochistan]',
    '12 killed, 8 rescued after coal mine collapses in Harnai district [Balochistan]',
    '12 miners killed in Harnai coal pit blast [Balochistan]',
    'Twelve workers killed in Pakistan coal mine explosion [Balochistan]',
    'Two killed in fresh mishap in Harnai; 11 bodies recovered from Sanjdi mine [Balochistan]',
    'Seven navy personnel martyred, 31 injured in Balochistan bus accident',
    'Balochistan accidents leave 22 dead',
    'At least 28 killed after bus falls into ravine in Pakistan’s Balochistan',
    'At least 40 killed in passenger bus crash in southwest Pakistan [Balochistan police]',
    'Forty killed as bus falls into ditch in Pakistan\'s Balochistan, police say',
    'Five dead, five injured as passenger bus catches fire in southwestern Pakistan [Balochistan police]',
    # Written for the test.
    'Coal mine collapse kills 20 in Balochistan',
    'Six soldiers killed in road accident in Balochistan',
    'Six soldiers killed as army truck plunges into gorge in Balochistan',
    'Train derails in Balochistan, four dead',
    'Methane blast in Balochistan mine kills nine workers',
    'Mine explosion traps workers in Balochistan, five dead',
    'Gas cylinder blast kills three workers in Quetta',
    'Police van overturns near Quetta, three dead',
    'Fire at Quetta market kills six workers',
    'Fire kills five workers at Gwadar port',
    'Flash flood kills nine workers in Balochistan',
    'Train fire in Balochistan kills four, cause unknown',
    'Blast on train in Balochistan kills four, cause not yet known',
    'Bus fire kills 11 workers in Balochistan, no sign of attack',
    'Police rule out terrorism after coal mine blast in Balochistan kills six',
]
ATTACKS = [
    'Pakistan: Five dead as Baloch separatist gunmen attack coal mine',
    'Gunmen kill 20 miners in an attack in southwest Pakistan ahead of an Asian security summit [Balochistan]',
    'At least 20 killed in armed attack on miners in Balochistan’s Duki: police',
    'Balochistan militants deny responsibility in attack on mine workers',
    'Dozens killed in blast targeting train in Pakistan [Balochistan]',
    # Written for the test.
    'Gunmen set fire to trucks in Balochistan, five workers dead',
    'Coal mine blast in Balochistan kills 20, BLA claims responsibility',
    'Jaffar Express train derails after explosion in Balochistan, four dead',
    'Bomb derails train in Balochistan, four soldiers killed',
    'Train derails after blast targets track in Balochistan, police say; four dead',
    'Roadside bomb hits coal mine workers\' truck in Balochistan, 11 killed',
    'Bus fire in Balochistan was an attack, police say; 11 dead',
    'Separatists torch trucks, set mine on fire in Balochistan; three dead',
    'Landmine blast kills three soldiers in Balochistan',
    'Bus crashes after gunmen open fire in Balochistan, six dead',
    'Soldiers killed as militants storm camp in Balochistan, fire breaks out',
]
ATTACKS_KILL = [
    'Gunmen kill 11 coal miners in southwestern Pakistan [Balochistan]',
    'Gunmen kill seven bus passengers in southwest Pakistan [Balochistan]',
    'Militants Kill 37 People In Pakistan\'s Restive Balochistan Province',
    'Gunmen kill dozens of people taken from vehicles in Pakistan\'s restive Balochistan province',
]
for t in ACCIDENTS:
    check('accident: ' + t, reads('balochistan', t) >= 3, False)
for t in ATTACKS:
    check('attack: ' + t, reads('balochistan', t), 3)
# "Gunmen kill 11" is not an accident either. tests/test_pakistan_gunmen.py has more of these.
for t in ATTACKS_KILL:
    check('not an accident: ' + t, m.an_accident(m.norm(t)), False)
    check('attack, summary with "killed": ' + t, reads('balochistan', t, 'Workers were killed in Balochistan, police said.'), 3)

# A strike with a fire or a collapse after it is not an accident.
STRIKES = """Pakistani jets hit building in Paktika, collapse kills six
Pakistan strikes militant camp in Khost, fire breaks out
Pakistan jets pound depot in Balochistan, fire kills five
Iran strikes Baloch village in Balochistan, house collapse kills four
Iranian drones hit Panjgur in Balochistan, homes on fire
Fire at depot in Quetta after Iranian strike
Building collapse in Peshawar after Afghan strike kills six
Afghan forces hit police post in Kurram, fire kills three
Taliban strike hits checkpost in Bajaur, fire breaks out
Afghan drone hits mosque in Bannu, roof collapses, 5 killed
Pakistan army targets hideout in Waziristan, fire kills nine
Pakistan army strikes compound in Bannu, wall collapse kills three police
Quetta depot hit by Iranian missiles, blaze kills four workers
Indian jets strike Balochistan, fire at Gwadar port kills workers
House collapses in Balochistan after army artillery hits village, 4 dead
Drone hits truck in Waziristan, vehicle on fire, two police killed
Pakistan air force hits village in Tirah, house collapse kills 12
Fire at Gwadar port after strike by Indian warplanes kills 3 workers""".split('\n')
MORE_ACCIDENTS = """Lightning strikes kill six workers in Balochistan, fire breaks out
Lightning strike on house in Balochistan kills five police
Army truck hits bus in Balochistan, crash kills nine soldiers
Truck strikes police van in Quetta, three dead in accident
Miners' strike after coal mine collapse in Balochistan kills nine
Pakistan strikes deal on mine safety after Balochistan coal mine blast kills 20
Earthquake hits Balochistan, wall collapse kills workers
Train hits workers in Balochistan accident, three dead
Pakistan army helicopter hits power line in Balochistan, crash kills six soldiers
Storm hits Quetta, roof collapse kills four workers
Fire hits army depot in Quetta, two soldiers killed
Pakistan army hit by road accident in Balochistan, four soldiers killed
Trade strike in Quetta after bus crash kills 9 workers""".split('\n')
for t in STRIKES:
    check('strike: ' + t, m.an_accident(m.norm(t)), False)
for t in MORE_ACCIDENTS:
    check('accident: ' + t, m.an_accident(m.norm(t)), True)
check('Iranian strike in Balochistan', reads('balochistan', 'Iranian drones attack Panjgur in Balochistan, homes on fire, soldiers killed'), 3)

# Khyber Pakhtunkhwa, on the line to Afghanistan.
for t in ('Five police killed as van falls into gorge in Khyber Pakhtunkhwa', 'Gas cylinder blast at Peshawar mosque kills four',
          'Convoy vehicle accident kills three police in Waziristan', 'Roof collapse at mosque in Swat leaves nine dead',
          'Fire at police station in Peshawar kills two'):
    check('accident: ' + t, reads('afghanistan_border', t) >= 3, False)
for t in ('Suicide bombing at funeral in Khyber Pakhtunkhwa kills 14', 'Militants attack police convoy in Bannu, five killed',
          'Blast at Peshawar mosque kills 59', 'Police van catches fire in militant attack in Bannu, four killed'):
    # Ten or more people killed is L4 on this line (tests/test_army_toll.py).
    check('attack: ' + t, reads('afghanistan_border', t), 4 if 'kills 14' in t or 'kills 59' in t else 3)

# The summary can settle it: what the event was, or who claims it.
T = 'Death toll rises to 40 in Balochistan'
check('the summary says bus crash', reads('balochistan', T, 'Forty people, among them soldiers, were killed when a bus crashed. Police opened an inquiry.') >= 3, False)
check('the summary says gunmen', reads('balochistan', T, 'Gunmen shot workers on a bus. Soldiers were killed too.'), 3)
F = 'Bus fire kills 11 workers in Balochistan'
check('a claim in the summary', reads('balochistan', F, 'Eleven workers were killed in Balochistan. The BLA claimed responsibility.'), 3)
check('no claim in the summary', reads('balochistan', F, 'Eleven workers were killed in Balochistan. No group claimed responsibility.') >= 3, False)

# A later report that names attackers brings it back, on two outlets as before.
check('three outlets on an accident', level('balochistan', F, F, 'Bus fire kills 11 workers in Balochistan, cause unknown') >= 3, False)
check('one outlet names attackers', level('balochistan', F, F, 'Gunmen set bus on fire in Balochistan, 11 workers killed') >= 3, False)
check('two outlets name attackers', level('balochistan', F, F, 'Gunmen set bus on fire in Balochistan, 11 workers killed',
                                          'Balochistan bus fire was an attack, police say; 11 dead'), 3)

# Today's level (Dec 28 2026) rests on Pakistan's airstrikes in Afghanistan. It does not move.
STRIKES = ('Pakistani air strikes kill several in Afghanistan as cross-border fighting escalates',
           'Pakistan and the Taliban exchange airstrikes for second time this month')
check('the airstrikes in Afghanistan stay L4', level('afghanistan_border', STRIKES[0], 'Pakistan airstrikes hit Kabul, Afghanistan says'), 4)

# The page's reason sentence reads the same rules, so an accident gives no "attack" sentence.
nt = m.norm(ACCIDENTS[13])
check('no reason from an accident', m.fire_rules(nt, lr._SETS['pakistan']['balochistan'], nt)[1], None)

print()
print('ALL PASS' if not FAILS else '%d FAILED: %s' % (len(FAILS), '\n  '.join(FAILS)))
sys.exit(1 if FAILS else 0)
