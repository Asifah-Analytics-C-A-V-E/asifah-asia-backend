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
    (0, 'Pakistan extends airspace ban on Indian flights'),       # Dec 31 2026: extended every month since April 2025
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

# The biggest attacks are told in other words. Forms and mirror forms, some of them made up for the test.
BIG_ATTACKS = [
    (3, 'Terrorists open fire on bus of Amarnath pilgrims in Anantnag, 7 dead'),
    (3, 'Militants storm army camp in Uri, 5 soldiers dead'),
    (3, 'Blast near army convoy in Pulwama kills 12'),
    (5, 'India launches airstrikes on terror camps in Muzaffarabad'),
    (4, 'Pakistan shoots down two Indian jets over Kashmir'),
    (3, 'Army camp in Uri stormed by militants, five soldiers die'),
    (3, 'Bus of pilgrims attacked by gunmen in Reasi, 9 dead'),
    (3, 'Seven die as gunmen fire on workers in Ganderbal'),
    (3, '12 killed as bomb hits police bus in Srinagar'),
    (3, 'Suicide bomber rams car into convoy in Kashmir, 30 troops dead'),
    (5, 'Pakistan launches drones and missiles at Srinagar airbase'),
    (5, 'Indian missiles hit Bahawalpur and Muridke, eight dead'),
    (5, 'Indian Air Force strikes Jaish camp in Balakot'),
    (5, 'Pakistani jets bomb targets across Line of Control in Rajouri'),
    (4, 'Two Indian jets shot down by Pakistan over Line of Control'),
    (4, 'India downs Pakistani F-16 in dogfight over Nowshera sector'),
    (4, 'IAF shoots down Pakistani warplane near Poonch'),
    (5, 'भारत की पाकिस्तान पर एयर स्ट्राइक, बालाकोट में आतंकी कैंप तबाह'),
    (4, 'پاکستان نے بھارت کے دو طیارے مار گرائے'),
    (3, 'जम्मू-कश्मीर में आतंकी हमले में पांच जवान शहीद'),
    (0, 'Gas cylinder blast in Srinagar police colony kills two'),
    (0, 'Accidental blast at Nowgam police station kills nine'),
    (0, 'India test-fires missile that can reach all of Pakistan'),
    (0, 'Trump says eight jets were shot down in India-Pakistan conflict'),
    (0, 'Indian jets shot down in May were Rafales, Pakistan air chief says'),
    (2, 'Pakistan shoots down Indian drone as Kashmir tensions rise'),
    (0, 'Two soldiers die in avalanche in Gulmarg, Kashmir'),
    (0, 'Army jawan dies of heart attack in Kupwara'),
    (0, 'Bus falls into gorge in Doda, 12 dead'),
    (0, 'Militants who stormed army camp in Uri had help, court told'),
    (0, 'Pakistan army carries out airstrike in Afghanistan, India condemns'),
    (2, 'Police open fire on protesters in Rawalakot, 14 dead'),
    (0, 'Terrorist hideout busted in Kupwara, arms recovered'),
    (0, 'India strikes trade deal with US; Pakistan watches'),
    (0, 'India, Pakistan hockey players strike a pose in Lahore'),
    (0, 'Winter havoc leaves six dead, triggers low flood in Chenab'),
    (0, 'Flood alert in Jammu as Chenab swells, India Meteorological Department says'),
    (0, 'Chenab in flood in Pakistan after rain in Indian-held Kashmir'),
    (2, 'India stops flow of Chenab to Pakistan'),
]
# Dec 31 2026: the first live scan read India at L3 on an old airspace ban. A measure counts when it starts, not when it is
# extended, eased or told again.
OLD_MEASURES = [
    (0, 'Air India plans Mumbai hub expansion to mitigate Pakistan airspace restrictions'),
    (0, 'Pakistan Extends Airspace Ban on Indian Aircraft to December 24, Highlighting State Control of the Skies Under the Chicago Convention'),
    (0, 'Pakistan extends airspace ban on Indian aircraft until January 24'),
    (0, 'Pakistan again extends ban on Indian aircraft over its airspace'),
    (0, 'Airspace ban on Indian aircraft extended by another month: PAA'),
    (0, 'Pakistan issues Notam extending Indian aircraft ban till Dec 24'),
    (0, 'Air India losses mount as Pakistan airspace stays closed'),
    (0, 'India extends closure of airspace for Pakistani airlines by a month'),
    (0, 'IndiGo reroutes flights after Pakistan airspace closure adds costs'),
    (0, 'Pakistan reopens airspace to Indian airlines'),
    (0, 'India extends visa ban on Pakistani nationals'),
    (0, 'Visa suspension for Pakistanis continues, India says'),
    (0, "India's trade ban on Pakistan remains in place a year on"),
    (0, 'Indus Waters Treaty: Pakistan Vows to Protect Its Rights'),
    (0, 'Indus Waters Treaty to stay in abeyance, India tells Pakistan'),
    (0, 'Asim Munir Reiterates Pakistan’s Stand on Indus Waters'),
    (0, 'Pakistan vows to protect Indus Waters Treaty rights'),
    (0, "'हर कीमत पर लेंगे सिंधु का पानी...', न्यू ईयर मैसेज में आसिम मुनीर फिर नौटंकी करते नजर आए"),
    (0, 'Services chiefs vow to crush terrorists, safeguard Pakistan’s sovereignty and water rights'),
    (0, 'China eyes Arunachal, arms Pakistan with jets? US report flags growing threat to India'),
    (0, 'Pakistan-linked Islamist terror networks regroup in Bangladesh, raising fresh threats to India along the eastern border'),
    (0, 'Fitch downgrades growth forecast for India, Pakistan'),
    (0, 'Pakistan mobilises support at UN over water dispute with India'),
    (0, 'Hormuz blockade hits fuel supply in India and Pakistan'),
    (0, '“India’s action will be unprecedented and decisive:” Rajnath Singh warns Pakistan against misadventure on border'),
    (0, 'Pakistan bowlers retaliate as India post 300 in Asia Cup match'),
    (0, 'India halts trade deal talks with US, Pakistan watches'),
    (3, 'Pakistan closes airspace to Indian airlines after border clash'),
    (3, 'India shuts airspace to Pakistani aircraft in fresh measure'),
    (3, 'India bans Pakistani airlines from its airspace until February 23'),
    (3, 'India expels Pakistani diplomats, gives them 48 hours to leave'),
    (3, 'Pakistan downgrades diplomatic ties with India'),
    (3, 'India suspends visa services for Pakistani nationals'),
    (3, 'Pakistan suspends all trade with India'),
    (3, 'India bans imports from Pakistan'),
    (3, 'India closes Attari border crossing with Pakistan'),
    (3, 'Pakistan mobilises troops along border with India'),
    (3, 'India scraps Indus Waters Treaty for good'),
    (3, 'Pakistan retaliates, closes border with India'),
    (3, 'Asif warns of confrontation with India'),
    (3, 'Pakistan army chief warns India against provocation, says Islamabad will respond'),
    (3, 'Pakistan will retaliate if India attacks, army chief says'),
    (3, 'Pakistan expands India trade ban to include transit export from third countries'),
    (3, 'India and Pakistan expel each other’s citizens as fears grow of military escalation over Kashmir attack'),
    (3, "India and Pakistan cancel visas for each other's nationals as tensions rise after Kashmir attack"),
    (3, 'India revokes visas for Pakistanis'),
    (3, 'Pakistan scraps visas for Indian nationals, suspends trade, closes airspace'),
    (3, 'Pak suspends Shimla Accord, shuts borders with India'),
    (3, 'Pakistan suspends trade and closes borders with India as Kashmir tensions escalate'),
    (3, 'Pahalgam attack: Pakistan suspends all visas for Indians, closes airspace to Indian airlines'),
    (3, 'Pakistan expels Indian High Commissioner Ajay Bisaria'),
    (3, 'Pakistan expels Indian envoy, suspends trade ties with India'),
    (3, 'Pakistan formally suspends trade relations with India'),
    (3, 'Pak expels Indian envoy; downgrades diplomatic ties'),
    (3, 'Pakistan partially closes airspace, expels Indian envoy in retaliation to Kashmir policy'),
    (3, 'Pakistan bans all ports to Indian flag carriers in tit-for-tat move'),
    (3, 'Delhi bans trade, shipping, mail with Islamabad'),
    (3, 'India bans imports from Pakistan, Pakistani ships from entering its ports'),
    (3, 'India imposes ban on Pakistani ships amid rising tensions'),
    (3, 'India slaps ban on Pak imports, suspends shipping, postal links'),
    (3, 'India and Pakistan halt maritime trade'),
    (3, 'India suspends exchange of all categories of inbound mail, parcels from Pakistan'),
    (0, 'Pakistan Extends Airspace Ban on Indian Aircraft Until July 2026: Which Airlines Are Affected'),
    (0, 'Pakistan Airspace Ban 2026 Extended: Indian Airlines Still Blocked'),
    (0, "Pakistan's Airspace Closure to Indian Airlines: Where Things Stand in September 2026"),
    (0, 'Pakistan Airports Authority Extends Airspace Ban on Indian Commercial Flights'),
    (0, 'Pakistan extends airspace ban on Indian carriers, disrupting West-bound flight corridors'),
    (0, 'The Pakistan-India Airspace Ban'),
    (0, 'These are the 5 actions India has taken against Pakistan'),
    (3, 'India cancels visas of Pakistani nationals, orders them to leave by April 27'),
    (3, 'Pakistan shuts airspace for Indian airlines, suspends trade'),
    (3, 'India closes airspace to Pakistani airlines until May 23'),
    (3, 'Pakistan orders Indian defence attaches to leave, closes Wagah border'),
    (3, 'India declares Pakistani official persona non grata'),
    (3, 'Pakistan and India recall envoys'),
    (3, 'India halts all postal exchange with Pakistan'),
    (3, 'India withdraws most favoured nation status to Pakistan'),
    (3, 'India raises customs duty on Pakistani goods to 200%'),
    (0, 'India and Pakistan exchange lists of nuclear installations'),
    (0, 'India and Pakistan exchange lists of prisoners'),
    (0, 'Pakistan bans Indian films from cable TV'),
    (0, 'India suspends IPL as tension with Pakistan grows'),
    (0, 'Pakistani singer banned in India returns to stage'),
    (0, 'India to auction ports stake; Pakistan’s Gwadar lags'),
    (0, 'India cuts interest rates as Pakistan holds'),
    (0, 'India bans onion exports; Pakistan traders gain'),
    (0, 'Kartarpur corridor to stay closed, India says'),
    (0, 'Pakistan stops short of naming India in UN speech'),
    (0, 'Fog halts flights in Delhi, Lahore; India, Pakistan airports hit'),
    (3, 'India shuts consulate-linked visa centre, cancels all Pakistani visas'),
    (3, 'Pakistan closes border with India, trade halted'),
    (3, 'India bans Pakistani vessels from its ports'),
    (3, 'India expels two Pakistani High Commission staffers for spying'),
    (0, 'India bans 59 Chinese apps; Pakistan reviews its own list'),
    (0, "India blocks Pakistani YouTube channels' return after review"),
    (0, 'Pakistan stops polio drive in Lahore as India watches'),
    (0, 'India closes gap on Pakistan in hockey rankings'),
    (0, 'India scraps tax on small cars, Pakistan raises it'),
    (0, 'Pakistan suspends mobile services for Muharram; India on alert'),
    (0, 'Pakistan halts flights to Gulf over missile alert; India follows'),
    (0, 'India cuts tariffs on US goods while Pakistan waits'),
]
# Real headlines from 2019, 2024 and 2025, put aside before the patterns were written. None was used to correct them.
PAST_CRISES = [
    (5, 'Indian air strikes target militants in Pakistan'),
    (5, 'Indian Air Force jets attack terrorist camp in Pakistan'),
    (5, 'India launches airstrike in Pakistan territory, raising stakes in already tense Kashmir region'),
    (5, 'India fires missiles into Pakistani territory in what Islamabad calls ‘act of war’'),
    (5, 'India conducts air strikes across LoC, Pakistan says payload released early'),
    (5, 'India and Pakistan exchange overnight strikes: What happens and how world responds'),
    (5, '8 Pakistani missiles intercepted amid drone attacks; blackout in Jammu, other strategic areas'),
    (5, 'India foils Pakistan’s drone attack on Jammu airport, Pathankot airbase'),
    (4, 'Pakistan shoots down two Indian fighter jets: Military'),
    (4, 'Pakistan Downs Two Indian Jets, Pilot Arrested, Army Says'),
    (4, 'Pakistan says 2 Indian warplanes downed, 2 pilots captured'),
    (4, 'Pakistan, India say shot down each other’s warplanes'),
    (3, '44 Indian soldiers killed in IHK car bomb attack'),
    (3, 'At least 20 CRPF personnel killed in terrorist attack in J&K’s Pulwama'),
    (3, 'Explosive-laden vehicle kills 40 soldiers in Kashmir'),
    (3, 'Gunmen kill 26 tourists in India-administered Kashmir'),
    (3, 'Attack on tourists kills 26 in Indian-administered Kashmir: Police'),
    (3, 'Two dozen dead as tourists targeted in held Kashmir'),
    (3, 'At least 10 dead after militants shoot at bus in Indian-controlled Kashmir'),
    (3, 'J&K: 9 killed as bus carrying Vaishno Devi pilgrims comes under ambush by terrorists in Reasi'),
    (3, 'At least 9 dead after suspected militants in Kashmir fire at Hindu pilgrims, sending bus into gorge'),
    (0, 'Pulwama attack 7th anniversary: from PM Modi to CRPF, tributes pour in for the braveheart soldiers'),
    (0, '5 years of Pulwama attack: Staining the glorious history of Kashmir'),
    (0, 'Pulwama Attack: What happened on February 14, 2019'),
    (0, 'Modi leads nation in paying tributes to Pulwama martyrs'),
    (0, "Factbox: Major militant attacks in India's restive Kashmir region"),
]


def vector(line, *stories, days=1):
    tracker = 'pakistan' if line == 'kashmir' else 'india'
    arts = [{'title': t, 'source': {'name': o}, 'url': 'https://x.example/%d' % i, 'publishedAt': (NOW - timedelta(days=days)).isoformat()}
            for i, (t, o) in enumerate(stories)]
    return m.vector_cooccurrence(tracker, arts)[1]['vectors'][line]


for name, rows in (('built from', BUILT_FROM), ('checked with', CHECKED_WITH), ('extended with', BIG_ATTACKS), ('told apart, old and new measures', OLD_MEASURES), ('tried on, 2019 to 2025', PAST_CRISES)):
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

# The live scan of Dec 31 2026, 14:30Z: five of its headlines, L3 then. One warning by one leader is L2.
LIVE = [('Air India plans Mumbai hub expansion to mitigate Pakistan airspace restrictions', 'FlightGlobal'),
        ('Pakistan Extends Airspace Ban on Indian Aircraft to December 24, Highlighting State Control of the Skies Under the Chicago Convention', 'Avi-Go'),
        ('\u201cIndia\u2019s action will be unprecedented and decisive:\u201d Rajnath Singh warns Pakistan against misadventure on border', 'DD News'),
        ('Asif warns of confrontation with India', 'The Express Tribune'),
        ('China eyes Arunachal, arms Pakistan with jets? US report flags growing threat to India', 'DNA India')]
assert vector('pakistan_loc', *LIVE)['level'] == 2 and vector('pakistan_loc', *LIVE)['outlets'] == 1
assert vector('pakistan_loc', ('Pakistan closes airspace to Indian airlines', 'Dawn'), ('Pakistan shuts airspace to Indian aircraft', 'Geo'))['level'] == 3
assert vector('pakistan_loc', ('Pakistan closes airspace to Indian airlines', 'Dawn'))['level'] == 2
assert vector('china_lac', ("Pentagon warns India about China: Pakistan backing, 'core interest' in Arunachal", 'Mid-Day'))['level'] <= 1
print('ok  the live scan of Dec 31 2026 is L2, and a new closure in two outlets is L3')

# The live scan of Dec 31 2026, 18:09Z: L3 then. The name of a newspaper is not a place, and the name of the May 2025 operation is not a strike.
AFTERNOON = [("India's 'Operation Sindoor' still underway: Bilawal Bhutto contradicts Pakistan's narrative", 'NewsBytes'),
             ('Driver accused in Bengal crash killed in encounter | Hindustan Times Jammu - newspaper', 'Magzter'),
             ('Asif warns of confrontation with India', 'The Express Tribune'),
             ("'Why Pick Fight With India?': Turkish MP Questions Erdogan's Saudi-Pak Love, Warns of EU Trade Deal", 'The Times of India'),
             ('Chenab swells after India releases dam water', 'The Express Tribune'),
             ('PDMA blames India\u2019s unannounced water release for Chenab flooding', 'The Nation')]
assert vector('pakistan_loc', *AFTERNOON)['level'] == 2, vector('pakistan_loc', *AFTERNOON)
assert vector('pakistan_loc', *AFTERNOON[:2])['level'] == 0
ENCOUNTER = [('Two terrorists killed in Kulgam encounter | Hindustan Times Jammu - newspaper', 'Magzter'), ('Encounter breaks out in Kulgam, two militants killed', 'NDTV')]
assert vector('pakistan_loc', *ENCOUNTER)['level'] == 3
assert vector('pakistan_loc', ('India launches Operation Sindoor 2.0 against Pakistan', 'NDTV'), ("India strikes Pakistan's Bahawalpur under Operation Sindoor", 'ANI'))['level'] == 5
for head, want in (('Pakistan says it is ready if India resumes Operation Sindoor', 0), ('Operation Sindoor not over, only paused, says Rajnath Singh to Pakistan', 0),
                   ('India launched Operation Sindoor to avenge Pahalgam, Modi tells Pakistan', 0), ('India resumes Operation Sindoor, strikes nine sites in Pakistan', 5),
                   ('Naxal commander killed in Bastar encounter | Kashmir Observer', 0), ('Militants kill Rising Kashmir editor in Srinagar', 3)):
    got = vector('pakistan_loc', (head, 'A'), (head, 'B'))['level']
    assert got == want, (want, got, head)
print('ok  a newspaper named after Jammu places no story, and an operation needs a verb that starts it')

# The scans of Dec 31 2026, 19:48Z (L3), and Jan 1 2027, 07:52Z (L3 18.5). No new act by either side is in them.
NIGHT = [AFTERNOON[0], ('Pahalgam terror attack: Trial in absentia begins against Hafiz Saeed, other Pakistan-based handlers', 'Hindustan Times'),
         ('Asif warns of confrontation with India', 'The Express Tribune'), AFTERNOON[3],
         ('Sajeeb Wazed Reportedly Warns India of Second Pakistan on Eastern Border', 'Organiser'),
         ('India summons Pakistan diplomat over cross-border infiltration attempt in Punjab', 'DD News'),
         ('Chenab in low flood at Punjab headworks after rains, release of water from India', 'Dawn'), AFTERNOON[4], AFTERNOON[5]]
OLD_FIGHT = ('2 killed in J&K encounter as \u2018Operation Akhal\u2019 continues', 'New Age BD')
assert vector('pakistan_loc', *NIGHT)['level'] == 2 and vector('pakistan_loc', *NIGHT, OLD_FIGHT)['level'] == 2
for head in (NIGHT[0], NIGHT[1], NIGHT[3], NIGHT[4], OLD_FIGHT, ('Residents protest slow response after deadly Kashmir avalanche', 'Australian News')):
    assert vector('pakistan_loc', head)['level'] == 0, head
for head, want in (('Two militants killed in Kupwara encounter', 3), ('Two killed in police firing at protest in Rawalakot', 2), ('Pakistan warns India of destruction', 2),
                   ('Terrorists kill witness in Pulwama attack trial', 3), ('Erdogan warns India against strike on Pakistan', 0)):
    got = vector('pakistan_loc', (head, 'A'), (head, 'B'))['level']
    assert got == want, (want, got, head)
print('ok  a trial, a 2025 operation, a protest after an avalanche and a third country\u2019s warning are no act of this week')

# The scans of Jan 1 2027. The Daily Times named the army spokesman, and HUM News told the same interview as "Pakistan warns India".
GOOGLE = 'https://news.google.com/rss/articles/CBM%d'


def scan(*stories, line='pakistan_loc'):
    """Each story: (headline, outlet, hours ago) from Google News, or with a fourth part: the outlet's own link."""
    arts = [{'title': s[0] + ' - ' + s[1], 'source': {'name': 'GoogleNews: Pakistan on India'}, 'url': s[3] if len(s) > 3 else GOOGLE % i,
             'publishedAt': (NOW - timedelta(hours=s[2])).strftime('%a, %d %b %Y %H:%M:%S GMT')} for i, s in enumerate(stories)]
    return m.vector_cooccurrence('pakistan' if line == 'kashmir' else 'india', arts)[1]['vectors'][line]


ASIF_TWO = [('Asif warns of confrontation with India', 'The Express Tribune', 120), ('Khawaja Asif warns of possible confrontation with India amid rising terrorism', 'Dunya News', 136)]
SPOKESMAN = ('DG ISPR warns India against another military confrontation', 'Daily Times', 11)
HUM = ("Pakistan warns India of 'far-reaching consequences' in case of another military escalation", 'HUM News English', 13)
FROM_INDIA = [("India warns Pakistan's support for terrorism after Reko Diq attack", 'NewsBytes', 8), ('Terrorism will turn against those who shelter it: India warns Pakistan', 'Lokmat Times', 7)]
for line in ('pakistan_loc', 'kashmir'):
    assert scan(*ASIF_TWO, SPOKESMAN, *FROM_INDIA, line=line)['level'] == 2        # the spokesman in one outlet
    assert scan(*ASIF_TWO, SPOKESMAN, HUM, *FROM_INDIA, line=line)['level'] == 3   # and in two
    assert scan(ASIF_TWO[0], SPOKESMAN, HUM, line=line)['level'] == 2              # now the minister is in one outlet
assert any('second outlet' in s and 'army spokesman' in s for s in m.LAST_STORIES['kashmir'])
assert scan(*ASIF_TWO, HUM)['level'] == 2 and scan(SPOKESMAN, HUM)['level'] == 2   # a headline without a name is never a second leader
assert scan(*ASIF_TWO, SPOKESMAN, (HUM[0], 'Daily Times', 11))['level'] == 2       # the same outlet twice
assert scan(*ASIF_TWO, SPOKESMAN, (HUM[0], 'HUM News English', 40))['level'] == 2  # another day
assert scan(*ASIF_TWO, SPOKESMAN, HUM, ('Munir warns India of painful consequences', 'Geo', 10))['level'] == 2     # whose warning? two leaders that day
assert scan(*ASIF_TWO, SPOKESMAN, ('Could Pakistan warn India? Pakistan warns India again?', 'Blog', 12))['level'] == 2
assert scan(*ASIF_TWO, SPOKESMAN, *FROM_INDIA)['level'] == 2                       # India's warning is not Pakistan's
print('ok  "Pakistan warns India" is the second outlet of the leader who spoke that day, and never a second leader')

# Google News puts new dates on old stories. Twelve real headlines from May 2025 to October 2026, each given the day of a leader's
# warning that stands in one outlet: none may complete the leader.
RE_DATED = ["Pakistan Army warns future conflict with India might lead to \u2018cataclysmic devastation\u2019", "Pakistan military warns India against aggression after army chief\u2019s remarks on \u2018erasing Pakistan\u2019",
            'Pakistan warns India against any future aggression, urges global vigilance', "Pakistan warns next conflict with India might lead to 'cataclysmic devastation'",
            "Pakistan warns India of 'devastation' after New Delhi's 'jingoistic statements'", 'Pakistan warns of strong response to any attack on anniversary of clash with India',
            'Pakistan warns India against attempts to escalate conflict', "Pakistan warns India of response after Modi's threat of more strikes", 'Pakistan warns India of deep strikes',
            'Pakistan army warns India of devastating consequences', 'Pakistan warns of deeper strikes if India repeats Sindoor', "Pakistan issues blunt warning to New Delhi after Indian defence minister's strike threat"]
TODAYS = [SPOKESMAN, ('Munir warns India of painful consequences for any misadventure', 'Geo', 11), ('Bilawal warns India over Kashmir', 'Dawn', 11)]
for one in TODAYS:
    for old in RE_DATED:
        assert scan(*ASIF_TWO, one, (old, 'Some Outlet', 9))['level'] == 2, (one[0], old)
# A story from the outlet's own site has a true date, so the day is enough, unless its address gives an old day.
OWN = (SPOKESMAN[0], 'Daily Times', 11, 'https://dailytimes.com.pk/1604837/dg-ispr-warns-india/')
assert scan(*ASIF_TWO, OWN, ('Pakistan issues stern warning to India', 'Dawn', 9))['level'] == 3
assert scan(*ASIF_TWO, SPOKESMAN, ('Pakistan issues stern warning to India', 'Dawn', 9))['level'] == 2
assert scan(*ASIF_TWO, SPOKESMAN, HUM[:3] + ('https://example.pk/2025/10/04/pakistan-warns-india/',))['level'] == 2
assert scan(*ASIF_TWO, OWN[:3] + ('https://example.pk/2026/04/12/dg-ispr-warns/',), HUM)['level'] == 2
print('ok  an old warning with a new date completes no leader: %d headlines tried beside %d warnings' % (len(RE_DATED), len(TODAYS)))

# Which side warns?
for head, want in (('Pakistan army warns India against any misadventure', True), ('Pakistan\u2019s fresh warning to India over border', True), ('Islamabad warns New Delhi of swift response', True),
                   ('\u092a\u093e\u0915\u093f\u0938\u094d\u0924\u093e\u0928 \u0928\u0947 \u092d\u093e\u0930\u0924 \u0915\u094b \u0926\u0940 \u091a\u0947\u0924\u093e\u0935\u0928\u0940', True),
                   ('India warns Pakistan of stronger response', False), ('Pakistan: US warns India against strike', False), ('Pakistan reacts after India warns of action', False),
                   ('\u092a\u093e\u0915\u093f\u0938\u094d\u0924\u093e\u0928 \u0915\u094b \u092d\u093e\u0930\u0924 \u0915\u0940 \u091a\u0947\u0924\u093e\u0935\u0928\u0940', False),
                   ('Retired Pakistan general warns India', False), (SPOKESMAN[0], False)):
    assert k.pakistan_warns(head) is want, head
both = {'cooccurrence': {'vectors': {'pakistan_loc': {'examples': [{'title': t, 'source': o, 'level': 3} for t, o, _ in ASIF_TWO + [SPOKESMAN, HUM]]}}},
        'actors': {'adversary_crossreads': {'level': 3}}}
got = lr.build('india', both, 3, 'India')
assert got['reason'].startswith('Two or more leaders in Pakistan warned India') and got['pressure_type'] == 'diplomatic', got
print('ok  ' + got['text'])

# A shared river needs an act or an accusation, in two outlets.
RIVER = [('Chenab swells after India releases dam water', 'The Express Tribune'), ('PDMA blames India\u2019s unannounced water release for Chenab flooding', 'The Nation')]
assert vector('pakistan_loc', RIVER[0])['level'] == 1 and vector('pakistan_loc', RIVER[0], (RIVER[0][0], 'The Express Tribune'))['level'] == 1
assert vector('pakistan_loc', *RIVER)['level'] == 2
assert vector('pakistan_loc', ('Winter havoc triggers low flood in Chenab', 'The Nation'), ('Chenab in flood after rain in India', 'Dawn'))['level'] == 0
print('ok  a river counts only for an act or an accusation in two outlets, never for a flood')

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
