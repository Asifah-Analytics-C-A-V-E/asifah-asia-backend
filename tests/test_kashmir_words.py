"""Kashmir's words, read by the India page and the Pakistan page. Real headlines, mostly from 2026: what is an event, and
what is politics, weather, sport, an anniversary, a trial or a year-end count.
Run: python tests/test_kashmir_words.py. No network."""
import os
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import asia_signal_matcher as m
import kashmir_words as k
import level_reasons as lr

NOW = datetime.now(timezone.utc)

# The level of the rule that one headline fires. L3 and higher still needs a second source.
BUILT_FROM = [
    (4, 'Pakistan violates ceasefire in Uri, Kupwara, Tangdhar, and Karnah sectors'),
    (4, 'Pakistan Resorts to Unprovoked Firing in Kupwara After Infiltration Bid Foiled in Rajouri'),
    (4, 'Pakistan Violates Ceasefire Along LoC in Rajouri; Indian Army Responds Swiftly'),
    (4, 'Pakistani troops resort to unprovoked firing in 8 forward sectors along LoC in J&K'),
    (4, 'Pakistan Ceasefire Violation in Rajouri: Indian Army Foils Suspected Infiltration Attempt'),
    (4, '1st LoC Firing Since Operation Sindoor as Pakistan Targets Rajouri Posts'),
    (4, 'کشمیر میں لائن آف کنٹرول پر پاکستان اور بھارتی افواج کے درمیان فائرنگ کا تبادلہ'),
    (4, 'وادی نیلم میں لائن آف کنٹرول کے تین سیکٹرز پر بھارتی فوج کی بلا اشتعال فائرنگ'),
    (4, 'ایل او سی پر بھارت کی فائرنگ، پاک فوج کا منہ توڑ جواب'),
    (4, 'کشمیر میں لائن آف کنٹرول پر شدید گولہ باری اور جھڑپوں میں پانچ فوجی اور نو عام شہری شہید'),
    (3, 'Indian Forces Kill Three Suspected Rebels in Kashmir: Army'),
    (3, 'Policeman Killed in First Terrorist Attack in Kashmir Since Pahalgam'),
    (3, 'J&K: Army foils infiltration bid on LoC, terrorist killed'),
    (3, "Terrorist killed as Army foils infiltration bid on LoC in J&K's Uri"),
    (3, 'Four terrorists killed in landmine blast while trying to infiltrate along LoC'),
    (3, 'Intruder Killed as Army Foils Infiltration Bid Along LoC in Poonch'),
    (3, 'Two killed as Army foils infiltration bid on LoC in Keran sector'),
    (3, "Encounter Breaks Out In J-K's Kulgam; One Terrorist Killed"),
    (3, "Encounter breaks out between security forces and terrorists in J&K's Kulgam"),
    (3, "A major blow to terrorism in Udhampur's Zafar: One Jaish terrorist killed in encounter, operation continues"),
    (3, 'Kulgam encounter: Lashkar commander Lateef Bhat shot dead in Kashmir'),
    (3, 'Lateef Bhat, key Lashkar-e-Taiba commander, killed in Kashmir gunfight'),
    (3, 'Security Officer Slain in Anantnag Ambush as Terror Threats Shadow Amarnath Yatra'),
    (3, 'Militants kill 26 tourists in Pahalgam, Kashmir'),
    (3, 'BSF Foils Major Infiltration Bid in Samba: Two Blasts Heard, Jammu Border Put on High Alert'),
    (3, 'जम्मू-कश्मीर:कुपवाड़ा में घुसपैठ की कोशिश नाकाम, सुरक्षा बलों के साथ मुठभेड़ में दो आतंकी ढेर'),
    (3, 'जम्मू-कश्मीर में घुसपैठ की कोशिश नाकाम, पाकिस्तानी आतंकवादी ढेर'),
    (3, 'LOC पर घुसपैठ नाकाम, पाक आतंकी ढेर'),
    (3, 'LoC पर घुसपैठ की आशंका के बीच बड़ी कार्रवाई! कुपवाड़ा के केरन सेक्टर में मुठभेड़, 2 आतंकी ढेर'),
    (3, 'Asif warns of confrontation with India'),
    (3, 'Pakistan-India military confrontation risk could rise amid terrorism, Khawaja Asif warns'),
    (3, 'Defence Minister Khawaja Asif Warns of Possible Conflict with India Amid Rising Terrorism'),
    (3, 'پاکستان میں دہشتگردی؛ بھارت کیساتھ فوجی تصادم کا خدشہ بڑھ سکتا ہے، وزیر دفاع'),
    (3, 'ہمارے جنازوں پر حملے کر رہے ہیںحالات ایسے ہی چلتے رہے تو بھارت سے ٹکراؤ ہو سکتا ہے: وزیر دفاع'),
    (3, 'حالات ایسے ہی رہے تو بھارت سے ٹکراؤ ہو سکتا ہے، خواجہ آصف'),
    (3, 'خواجہ آصف کا انتباہ: دہشت گردی میں اضافہ بھارت سے تصادم کا سبب بن سکتا ہے'),
    (3, "Field Marshal Munir warns India of 'painful consequences' in any future conflict"),
    (3, "CDF Asim Munir warns India of 'far-reaching' consequences for any misadventure"),
    (3, 'Prepared to strike nation propagating terrorism, Rajnath Singh warns Pakistan'),
    (3, 'Rajnath Singh warns Pak against terrorism'),
    (3, 'Pakistan Terror Attacks Will Invite Befitting Response: DM Rajnath'),
    (3, 'Rajnath Singh warns Pakistan of stronger response to any future terror attack'),
    (3, "India's patience not weakness; any fresh terror act from Pakistan will invite bigger strike than last time: Rajnath Singh"),
    (2, 'BSF fires at suspected Pakistani intruder on IB in Samba, J&K'),
    (2, 'Pakistan and India summon diplomats over border incident'),
    (2, 'BSF kills Pakistani intruder along Punjab border'),
    (2, "India Lodges Strong Protest Against Pakistan's Gilgit-Baltistan Elections"),
    (2, "India Protests Pakistan's Plan To Hold Elections In Gilgit-Baltistan, Reasserts Territorial Claim"),
    (2, 'Chenab swells after India releases dam water'),
    (2, "PDMA blames India's unannounced water release for Chenab flooding"),
    (2, '14 killed in police firing in Rawalakot, eyewitnesses claim as PoJK protest march continues'),
    (2, 'PaJK Unrest Spreads to Muzaffarabad; 2 Killed in Fresh Clashes'),
    (2, 'Civilian Death Toll in PaJK Protests Rises Above 87 as Two More Killed'),
    (2, 'One dead, several injured as AJK protest spread from Rawalakot to Mirpur'),
    (2, 'Pakistan dispatch: deadly clashes in Azad Jammu and Kashmir escalate political crisis'),
    (2, 'Outlawed Azad Kashmir group says 31 protesters killed in crackdown as vote unrest deepens'),
    (0, 'Kashmir terrorism in 2026: No active local terrorists, 25 killed this year.'),
    (0, "Kashmir Ends 2026 With No Local Terrorist On Security Agencies' Active List, But Threat Remains"),
    (0, 'India: Western Border Vulnerabilities - Analysis'),
    (0, "Pakistan asks India to resume IWT's full implementation"),
    (0, 'Pakistan Presses India to Restore Indus Waters Treaty at UN Conference'),
    (0, "Pakistan's Indus Waters Treaty stance gains international backing"),
    (0, 'No Talks, No Trade, No Treaty: How India Maintained Pressure on Pakistan in 2026'),
    (0, 'PaJK Protests: Action Committee Defers March Amid Tensions'),
    (0, "'Appropriate time for statehood' never comes, says CM Omar Abdullah"),
    (0, 'Omar Questions Delimitation Intent, Flags Statehood Delay'),
    (0, "Pakistan rejects India's latest delimitation and legislative changes in Jammu and Kashmir"),
    (0, 'White Christmas In Kashmir! Fresh Snowfall Turns Valley Into Winter Wonderland, Disrupts Road, Rail & Air Connectivity'),
    (0, 'Snow shock paralyses Kashmir: highways shut, flights grounded, power, water supply hit'),
    (0, "Kashmir's Winter Revival: Tourism Rebounds After Tragedy"),
    (0, 'Kashmir snowfall wreaks havoc: 20 flights cancelled, seven dead in two tragedies'),
    (0, 'LeT chief Hafiz Saeed named as accused in NIA supplementary chargesheet in Pahalgam terror attack case'),
    (0, "'Pahalgam Attack Was Planned Four Years in Advance': NIA Chargesheet Reveals Details of Terror Conspiracy"),
    (0, 'NIA names Hafiz Saeed in Pahalgam attack chargesheet'),
    (0, 'Red Fort blast: Year-long anti-terror push results in 300 arrests, 73 deportations'),
    (0, "Kashmir SIA chargesheets 10 in 'white-collar' terror module case"),
    (0, 'Amarnath Yatra 2026: Multi-layer security shield in place ahead of pilgrimage'),
    (0, "Amarnath Yatra 2026: 'Maximum Alert' In Jammu Kashmir As 45 Foreign Terrorists Remain Active"),
    (0, "Amarnath Yatra: Kulgam Police Tightens Security Grid Amid Threat Of 'Shoot-and-Scoot' Attack"),
    (0, 'Following Pahalgam Attack, Over 1 Lakh Security Personnel Deployed for Amarnath Yatra 2026 Amid Terror Threat Concerns'),
    (0, 'Iqbal and Lotra centuries help J&K bat Karnataka out for historic maiden Ranji Trophy title'),
    (0, 'J-K-Eight Over Ground Workers Of Terrorists Arrested In Separate Operations'),
    (0, 'Jammu And Kashmir: 3 LeT Terrorist Associates Arrested In Connection With Srinagar Grenade Attack'),
    (0, 'NIA chargesheets 3 for Srinagar grenade attack'),
    (0, "Umera Ahmed dedicates 'Dar-e-Nijaat' finale to fans in India and Bangladesh"),
    (0, "Services chiefs stress modernising defence forces, 'institutionalising' lessons from Marka-i-Haq: ISPR"),
    (0, 'Gwadar District, Balochistan — Unidentified armed assailants reportedly opened fire on a Pakistan Coast Guards Marine Wing gunboat near Dimi Zar Gudi area of Gwadar, while approach'),
    (0, 'Icy weather conditions grip Kashmir; Govt. issues advisories on night flights, frozen lakes, slippery roads, offline cla'),
    (0, 'Options before Kashmiris: A Kashmiri point of view'),
    (0, "Abdullah Family Wants To Silence Kashmiri Pandits' Voice In Assembly: Tarun Chugh"),
    (0, 'سندھ طاس معاہدے پر یک طرفہ اقدام پاکستان کے حقوق بدل نہیں سکتا: فوج'),
    (0, 'Queering the India-Pakistan Border'),
    (0, 'India and Pakistan close 2026 with old rows, new accusations'),
    (0, 'Winter havoc leaves six dead, triggers low flood in Chenab'),
    (0, 'اب افغانستان کیساتھ مذاکرات ناممکن ہمیشہ کیلئے فیصلہ کرنا پڑے گا: خواجہ آصف'),
    (3, "Far-reaching and painful: Pakistan's Asim Munir issues fresh warning to India a year after Operation Sindoor"),
    (0, 'Wangchuk Leh March Marks Ladakh Protest Killings Anniversary'),
    (0, 'A year after Operation Sindoor: how the strikes killed terror camps in Pakistan'),
    (0, "Is Field Marshal Asim Munir Pakistan's New Napoleon?"),
    (0, "India's 2026 Foreign Policy: Trade Breakthrough, West Asia War And Diplomatic Balancing"),
    (3, 'Pakistan extends airspace ban on Indian flights'),
    (3, 'India suspends Indus Waters Treaty with Pakistan'),
    (5, 'India launches missile strikes on Pakistan, eight killed'),
]
# Found after the list was written. Eight of the first 34 and three of the last 15 read wrong at first, and the list was then corrected.
CHECKED_WITH = [
    (0, 'Pakistani Kashmir protest ends, but apparent calm masks lingering tensions'),
    (2, 'At least 11 killed in Pakistan-administered Kashmir clashes before rally'),
    (2, 'Protest in Pakistan’s Kashmir stalls after nine killed in clashes'),
    (2, 'Killing of Pakistani man by India border forces deepens diplomatic tensions'),
    (2, 'India and Pakistan summon diplomats over border gunfire incident'),
    (0, 'Terror-Related Fatalities In Jammu Kashmir Reach 24 In 2026 As 2 Terrorists Killed In October'),
    (0, 'Kashmir on edge: Undetected infiltration for last one year endangers security'),
    (0, '80-90 terrorists waiting for infiltration on LoC across Rajouri, Poonch districts'),
    (0, 'Police Commemoration Day observed with patriotic fervour across J&K, Ladakh'),
    (0, 'Jammu and Kashmir Reported This Shocking Data of LOC Infiltration in 2026'),
    (3, 'Modi warns Pakistan that India won’t tolerate ‘nuclear blackmail’'),
    (3, "Pakistan warns India of 'Debris and Destruction' After New Delhi's Tough Military Statements"),
    (3, 'Indian Army Chief Warns Pakistan: End State-Sponsored Terrorism or Face Severe Consequences'),
    (0, "PM Modi highlights India's achievements in 2026, says economy grows nearly 8%"),
    (0, 'Pakistan weekly weather outlook: Northern rain and snow through December 27, fog forecast until year-end'),
    (3, 'Jammu & Kashmir: Army soldier killed, 2 injured in gunfight with terrorists in Kishtwar'),
    (3, 'One Indian Army Soldier Killed in Kishtwar Encounter, At Least Seven Injured'),
    (3, 'Kashmir News : JCO Martyred in Kishtwar Encounter'),
    (3, 'Jammu and Kashmir: Encounter breaks out between security forces and terrorists in Udhampur, one soldier martyred'),
    (3, "Two army jawans martyred in gunfight with Pakistani infiltrators in J&K's Rajouri sector"),
    (0, 'Army personnel killed in accidental rifle firing at Doda, J&K'),
    (2, 'Pakistan and India in Diplomatic Spat Over Border Killing'),
    (0, 'India Pakistan tension: no confirmed attack plan, Pakistan drone reports on X unverified'),
    (0, 'Amritsar: Cross-border drone intrusions posed a stiff challenge in 2026'),
    (0, 'Militant attacks surged in Pakistan as drone use rose sharply'),
    (0, 'Sopore Police Book Youth for Staging Video to Incite Communal Tension'),
    (0, 'Police, Army carry out rescue operations amid extreme weather in Kashmir'),
    (0, 'Three Absconders Held in Baramulla, Three Held With Contraband Substances: Police'),
    (3, 'India planning false flag operation in maritime domain, warns DG ISPR'),
    (3, 'DG ISPR Warns India of False Flag Threat'),
    (0, "'Why the need for all this drama': DG ISPR lampoons Indian military's false-flag claims, presents 'neutralised terrorist' in press conference"),
    (0, "India hits back at Pakistan over Reko Diq allegations: 'Stop pointing fingers, look inward instead'"),
    (0, 'MEA calls Pakistan-occupied Kashmir elections a farce, urges global action over civilian killings'),
    (2, 'Suspected Pak drone spotted along LoC in Poonch, search operation underway'),
    (2, 'Suspected Pak drones seen hovering over areas along LoC, IB'),
    (2, 'Suspected Cross-Border Drones Trigger Searches in Samba, Kathua'),
    (2, 'Drone Recovered from Field Near IB in Kathua'),
    (2, 'BSF Recovers Suspected Pakistani Drone Near International Border In Samba'),
    (2, 'Indian Army Opens Fire as Pakistani Drone Crosses Line of Control in Poonch'),
    (0, 'مقبوضہ کشمیر میں برفانی تودہ گرنے سے 4 بھارتی فوجی ہلاک، 800 افراد پھنس گئے'),
    (0, 'مقبوضہ کشمیر کے ضلع رام بن میں بھارتی فوج کی گاڑی گہری کھائی میں گرنے سے 6 اہلکار زخمی'),
    (0, 'بھارت نے مقبوضہ جموں و کشمیر میں محاصرے اور تلاشی کی کارروائیاں تیز کر دیں'),
    (0, 'जम्मू:नए साल से पहले जम्मू-कश्मीर में आतंकी हमले का अलर्ट, लश्कर के आतंकियों की ओर से फिदायीन हमले की आशंका'),
    (0, 'जम्मू-कश्मीर में सर्दियों में घुसपैठ की बड़ी साजिश का अलर्ट, PoK में सैकड़ों आतंकी सक्रिय, सेना हाई अलर्ट पर'),
    (0, 'जम्मू-कश्मीर में आतंक पर बड़ा प्रहार, 2026 में 25 आतंकी ढेर; 210 मददगार गिरफ्तार'),
    (0, 'India-Pakistan में 2026 में छिड़ सकता है महायुद्ध; अमेरिकी थिंक टैंक ने दी आतंकियों की बड़ी चेतावनी'),
    (0, 'DGP reviews security, contingency plans for Udhampur-Srinagar-Baramulla Rail Link'),
    (0, "Man Arrested With Two Hand Grenades in Jammu and Kashmir's Baramulla"),
    (2, 'Pakistan shoots down Indian drone as Kashmir tensions rise'),
]


def vector(line, *stories, days=1):
    tracker = 'india' if line == 'pakistan_loc' else 'pakistan'
    arts = [{'title': t, 'source': {'name': o}, 'url': 'https://x.example/%d' % i, 'publishedAt': (NOW - timedelta(days=days)).isoformat()}
            for i, (t, o) in enumerate(stories)]
    return m.vector_cooccurrence(tracker, arts)[1]['vectors'][line]


for name, rows in (('built from', BUILT_FROM), ('checked with', CHECKED_WITH)):
    for want, title in rows:
        for line in ('pakistan_loc', 'kashmir'):
            got = max([e['level'] for e in vector(line, (title, 'Dawn'))['examples']], default=0)
            assert got == want, (line, want, got, title)
    print('ok  %d headlines the list was %s, the same on both pages' % (len(rows), name))

# One leader is one source. Dec 26 2026, Pakistan's defense minister, in many outlets and two languages.
ASIF = [('Asif warns of confrontation with India', 'The Express Tribune'),
        ('Pakistan-India military confrontation risk could rise amid terrorism, Khawaja Asif warns', 'Daily Pakistan'),
        ('Pakistan warns of possible confrontation with India', 'Dawn'),
        (next(t for w, t in BUILT_FROM if t.endswith('\u062e\u0648\u0627\u062c\u06c1 \u0622\u0635\u0641')), 'AAJ')]
RAJNATH = [('Rajnath Singh warns Pakistan of stronger response to any future terror attack', 'Mint'),
           ('Prepared to strike nation propagating terrorism, Rajnath Singh warns Pakistan', 'The Hindu')]
assert vector('pakistan_loc', *ASIF)['level'] == 2 and vector('kashmir', *ASIF)['level'] == 2
assert vector('pakistan_loc', *ASIF[:1])['level'] == 2
assert vector('pakistan_loc', *ASIF, *RAJNATH[:1])['level'] == 2      # one outlet only: Google News re-dates old warnings
assert vector('pakistan_loc', *ASIF, *RAJNATH)['level'] == 3
assert vector('pakistan_loc', *ASIF, days=6.9)['level'] == 2 and vector('pakistan_loc', *ASIF, days=7.1)['level'] == 0
print('ok  one leader is L2 in any number of outlets and ends after seven days; two leaders, in two outlets each, are L3')

# Acts still need two outlets for L3 and higher.
FIRE = ('Pakistan Violates Ceasefire Along LoC in Rajouri; Indian Army Responds Swiftly', 'The Pioneer')
assert vector('pakistan_loc', FIRE)['level'] == 2
assert vector('pakistan_loc', FIRE, ('Pakistani troops resort to unprovoked firing along LoC', 'NDTV'))['level'] == 4
print('ok  fire across the line is L4 in two outlets')

# The sentence under the level names the leader and the source.
raw = {'cooccurrence': {'vectors': {'pakistan_loc': {'examples': [{'title': t, 'source': o, 'level': 3} for t, o in ASIF]}}},
       'actors': {'adversary_crossreads': {'level': 2}}}
got = lr.build('india', raw, 2, 'India')
assert got['reason'].startswith('Pakistan\u2019s defense minister warned India') and got['pressure_type'] == 'diplomatic', got
print('ok  ' + got['text'])

# Every rule on this line has a sentence, a plain name and a type.
for r in m.INDIA_VECTORS['pakistan_loc']:
    assert r['name'] in lr._SAY and r['name'] in lr._TYPES['india']['rules'], r['name']
# The words sit in one place: no page keeps a list of its own for the line that divides Kashmir.
src = open(os.path.join(ROOT, 'rhetoric_tracker_india.py'), encoding='utf-8').read() + open(os.path.join(ROOT, 'rhetoric_tracker_pakistan.py'), encoding='utf-8').read()
assert src.count('_KW.PLACES') >= 2 and 'kashmir strike' not in src.replace('"kashmir strike" (a', '')
assert all(w == w.lower() for w in k.PLACES if isinstance(w, str))
print('ok  both pages read the shared list')
