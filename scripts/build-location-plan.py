"""Rebuild the approximate NZ-time position plan from the existing itinerary.

These times drive an illustration, not a record of actual movements. Run this
after changing trip dates, road legs or overnight stops.
"""
from copy import deepcopy
from datetime import date, timedelta
from math import cos, hypot, radians
from pathlib import Path
import json
import re

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "trips/2026-11-nz-rundtur.html"
source = PAGE.read_text()
document = html.fromstring(source)
match = re.search(r'(<script\b[^>]*\bid="rk-data"[^>]*>)(.*?)(</script>)', source, re.S)
data = json.loads(match[2])

coastal = {0, 6, 8, 9, 10, 12, 13, 17, 19, 20, 21, 23, 24}
for index, base in enumerate(data["bases"]):
    base["camp"] = index not in {11, 18}
    base["coastal"] = index in coastal

activities = {
    "s-airport": ("airport", 50), "s-cheviot-pies": ("food", 45),
    "s-mangamaunu": ("beach", 90), "s-kaikoura-whales": ("vista", 60),
    "s-sumner": ("beach", 90), "s-challenge-opawa": ("fuel", 20), "s-npd-brougham": ("fuel", 10),
    "s2": ("hike", 180), "s47": ("hike", 45),
    "s48": ("hike", 60), "s41": ("walk", 25), "s42": ("waterfall", 60),
    "s49": ("vista", 20), "s50": ("waterfall", 30), "s45": ("hike", 60),
    "s59": ("hike", 480), "s6": ("hike", 360), "s51": ("walk", 45),
    "s52": ("hike", 40), "s53": ("vista", 40), "s54": ("walk", 45),
    "s8": ("hike", 210), "s9": ("beach", 60), "s46": ("cave", 100),
    "s44": ("vista", 30), "s43": ("beach", 60), "s10": ("city", 90),
    "s58": ("hike", 210), "s55": ("hike", 330),
    "s12": ("city", 60), "s64": ("walk", 60), "s14": ("drive", 0),
    "s65": ("city", 30), "s66": ("drive", 0),
    "s68": ("vista", 25), "s15": ("hike", 480), "s16": ("waterfall", 120),
    "s17": ("walk", 45), "s18": ("waterfall", 45), "s20": ("swim", 45),
    "s21": ("hike", 150), "coromandel-cove": ("walk", 180),
    "coromandel-pinnacles": ("hike", 480), "coromandel-coastal": ("hike", 420),
    "spa-polynesian6": ("swim", 120), "te-puia6": ("walk", 90), "s22": ("city", 60), "s23": ("hike", 60),
    "s24": ("cave", 120), "s25": ("cave", 45), "s26": ("beach", 60),
    "s27": ("surf", 120), "s28": ("hike", 150), "s29": ("swim", 90),
    "s30": ("hike", 45), "s31": ("vista", 45), "s32": ("hike", 240),
    "s33": ("beach", 90), "s39": ("city", 45),
    "wlg-mtvic": ("vista", 30), "wlg-beehive": ("city", 30), "wlg-cablecar": ("vista", 60),
    "wlg-quiz": ("drink", 120), "wellington-parking": ("drive", 0), "waiinu-surf": ("surf", 90),
}
spots = {}
for spot in data["spots"]:
    anchors = re.findall(r'href="#([^\"]+)"', spot["html"])
    anchor = anchors[-1] if anchors else ""
    activity, duration = activities.get(anchor, ("hike", 90))
    spot["activity"] = activity
    spot["anchor"] = anchor
    spots[anchor] = dict(spot, duration=duration)

data["activityTargets"] = [
    {"name": "Manu Bay · muligt surfbesøg", "ll": [-37.822076, 174.817446], "activity": "surf"}
]
data["helenaFlight"] = {
    "home": [-27.4698, 153.0251], "from": [-27.3842, 153.1175], "to": [-43.48916, 172.53978],
    "departure": "2026-11-17T11:40:00+10:00", "arrival": "2026-11-17T18:10:00+13:00",
    "estimatedDeparture": True,
    "note": "Afgangen og flyets position er anslået ud fra 3½ timers direkte flyvning. Kun ankomsten kl. 18.10 er oplyst. Ikke flytracking."
}

stay_indexes = [0, 20, 19, 1, 2, 3, 4, 5, 5, 6, 7, 8, 8, 9, 22, 10, 21, 11, 12, 13, 14, 15, 16, 17, 17, 24, 23, 18]
leg_for_day = {0: 0, 1: 22, 2: 23, 4: 2, 5: 3, 6: 4, 7: 5, 9: 7, 10: 8, 11: 9, 13: 10,
               14: 24, 15: 11, 18: 14, 19: 15, 20: 16, 21: 18, 22: 19, 23: 20, 25: 21, 26: 29, 27: 30}
calendar = document.xpath('//*[@data-calendar-day]')
days = []

def stay(index):
    b = data["bases"][index]
    return {key: deepcopy(b[key]) for key in ("name", "ll", "camp", "coastal")}

def progress_at(points, target):
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + hypot((b[0] - a[0]), (b[1] - a[1]) * cos(radians(a[0]))))
    nearest = min(range(len(points)), key=lambda i: hypot(points[i][0] - target[0], (points[i][1] - target[1]) * cos(radians(target[0]))))
    return lengths[nearest] / (lengths[-1] or 1)

def drive_minutes(label):
    hours, minutes = map(int, re.match(r'(\d+) t (\d+)', label).groups())
    return hours * 60 + minutes

def road_day(index, leg_index, selected, start=540):
    leg = data["legs"][leg_index]
    driving = drive_minutes(leg["label"]) * 1.1
    selected = [(progress_at(leg["pts"], s["ll"]), s) for s in selected if s["activity"] != "drive"]
    selected.sort(key=lambda item: item[0])
    now, previous, segments = start, 0.0, []
    for progress, spot in selected:
        duration = max(3, round(driving * (progress - previous)))
        if progress > previous:
            segments.append({"from": now, "to": now + duration, "leg": leg_index,
                             "portion": [previous, progress], "name": "på vej mod " + spot["name"]})
            now += duration
        segments.append({"from": now, "to": now + spot["duration"], "point": spot["ll"],
                         "activity": spot["activity"], "name": spot["name"]})
        now += spot["duration"]
        previous = progress
    duration = max(3, round(driving * (1 - previous)))
    segments.append({"from": now, "to": now + duration, "leg": leg_index,
                     "portion": [previous, 1], "name": "på vej mod " + days[index]["stay"]["name"]})
    return segments

for index, link in enumerate(calendar):
    stamp = (date(2026, 11, 14) + timedelta(days=index)).isoformat()
    assert link.find("time").get("datetime") == stamp
    days.append({"date": stamp, "stay": stay(stay_indexes[index]), "segments": []})

for index, leg_index in leg_for_day.items():
    article = document.get_element_by_id(calendar[index].get("data-calendar-day"))
    selected = []
    for card in article.xpath('.//article[@class="spot"]'):
        anchor = card.get("id", "")
        if (index == 22 and anchor == "s25") or anchor not in spots or card.xpath('ancestor::details[@id="dag22"]'):
            continue
        if spots[anchor].get("st") in {"out", "maybe", "after", "idea"}:
            continue
        selected.append(spots[anchor])
    start = 270 if index == 25 else 465 if index == 22 else 360 if index == 26 else 480 if index == 27 else 420 if index in {0, 4, 20} else 780 if index == 11 else 510 if index == 13 else 600 if index == 1 else 540
    days[index]["segments"] = road_day(index, leg_index, selected, start)

days[10]["note"] = "Ankomst til Kerr Bay 24. november og booket nat 24.–25. er bekræftet af jer. Køretider og stop undervejs er fortsat anslået, ikke bekræftede besøg."
days[11]["note"] = "Booket The Barn 25.–27. november. Ankomst ca. kl. 15.00 er forventet; køretider og afgang er anslået."
days[13]["note"] = "Booket Wharariki 27.–28. november. Via ferrata er foreløbig planlagt kl. 09.30–13.30 inklusive udstyr, afhængigt af tørre forhold. Øvrige stop og tider er anslået."
days[14]["note"] = "Nelson City TOP 10 Holiday Park er booket 28.–29. november, én nat til to voksne og bil med tagtelt. Bekræftet af jer 28. november; pris og præcis pladstype er ikke oplyst. Køretider og stop er anslået."
days[15]["note"] = "Mistletoe Bay er booket 29.–30. november til to voksne, én nat, NZ$48. Check-in efter kl. 14 og check-out før kl. 10. Køretid og stop fra Nelson er anslået."
# The actual overnight is confirmed, while the earlier stops remain an estimate.
days[20]["segments"] = road_day(20, 16, [spots["s55"], spots["s65"]], 420)
days[20]["segments"] += road_day(20, 17, [], days[20]["segments"][-1]["to"])
days[20]["note"] = "Overnatningen på Mangahuia 4.–5. december er bekræftet af jer. Pouākai og kørslen via Forgotten World Highway er illustreret ud fra den tidligere plan, ikke efterbekræftede besøg. Whangamōmona udgår som overnatning. Den oprindelige Mangahuia-reservation var 5.–7. december; ændring eller refundering er ikke bekræftet."
days[21]["note"] = "Crossing er aflyst på grund af vinden. Taranaki Falls erstatter den den 5. december, derefter Rotorua og Lake Ōkareka. Campen er først til mølle, ingen reservation, NZ$36 for to med EFTPOS til værten eller DOC Campsite Pass. Dagens tider og stop er anslået."
days[22]["note"] = "Waimangu ved åbningstid 6. december, derefter Blue Spring og Waitomo. Aftensmad i Waitomo eller på campen: The Tomo er lukket søndag. Ingen aktivitetsbooking er bekræftet."
days[25]["note"] = "The Pinnacles er fast den 9. december. Afgang fra Raglan omkring kl. 04.30, cirka 2 t 48 til vandringen, 6–7½ timers gang plus pauser og cirka 2 t 24 videre til Otautu Bay Farm Camp. Regn med ankomst omkring kl. 18–19 med pauser. Lang dag; tilpas ved forsinkelse eller træthed. Campen har varme møntbade og offentliggjort pris NZ$40 for to; ikke booket, ledighed skal bekræftes."
days[26]["note"] = "Coastal Walkway er fast den 10. december: kør fra Otautu Bay omkring kl. 06.00 til Stony Bay-stistarten, cirka 1 t 04. Gå til Fletcher Bay og retur, cirka 20 km og 7 timer. Retur omkring kl. 14–15 med pauser, derefter cirka 2 t 39 til Hahei. Aftal sen indtjekning. Hahei har varme bade og viste NZ$69 for to den 10.–11. december ved opslag 5. december; ikke booket."
days[27]["note"] = "Cathedral Cove Walk er fast på sidste dag, 11. december: 5 km og cirka 1½ time fra stistarten plus adgang og strandtid. Start tidligt fra Hahei og fortsæt derefter cirka 2½ time til Auckland. Overnatning og bilaflevering er ikke aftalt."

def solo_day(index, start):
    base = days[index]["stay"]
    parts = [(start, 720, "work", base["ll"], "arbejder ved bilen"),
             (720, 780, "food", base["ll"], "spiser frokost"),
             (780, 900, "camp" if index == 1 else "walk", base["ll"],
              "slår tagteltet op og slapper af" if index == 1 else "går en tur"),
             (900, 1020, "work", base["ll"], "arbejder ved bilen"),
             (1080, 1140, "food", base["ll"], "spiser aftensmad"),
             (1140, 1320, "beer", base["ll"], "hygger i campingstolen")]
    days[index]["segments"] += [{"from": max(a, start), "to": b, "point": ll, "activity": activity,
                                 "name": base["name"].split(" · ")[0] + " · " + name}
                                for a, b, activity, ll, name in parts if b > max(a, start)
                                and not (index == 1 and b == 780)]
    days[index]["note"] = "Arbejde, mad og aftenhygge er illustreret efter et anslået dagsforløb, ikke live aktivitetsdata."

solo_day(0, max(555, days[0]["segments"][-1]["to"]))
solo_day(1, max(630, days[1]["segments"][-1]["to"]))
solo_day(2, max(840, days[2]["segments"][-1]["to"]))
days[1]["note"] = "Pies hos Harris Farms, derefter Mangamaunu og booket A1 Kaikoura. Surf kun ved gode bølger og andre surfere i vandet; kortet viser en anslået kystpause og bekræfter ikke, at Karsten surfer. Øvrige aktiviteter og tider er illustreret."
days[2]["note"] = "Et anslået forsøg på at spotte hvaler fra Point Kean før Godley Head. Hvalerne på kortet er illustrationer, ikke observationer. Ophold og tider er anslået."

# Sumner is a conditional surf/cafe day, not a confirmed surfing session.
sumner = spots["s-sumner"]["ll"]
cafe = [-43.5703, 172.7590]  # Approximate village point; no specific cafe chosen.
sumner_in = progress_at(data["legs"][23]["pts"], sumner)
kean_in = progress_at(data["legs"][23]["pts"], spots["s-kaikoura-whales"]["ll"])
days[2]["segments"] = [
    {"from": 540, "to": 550, "leg": 23, "portion": [0, kean_in], "name": "på vej til Point Kean"},
    {"from": 550, "to": 610, "point": spots["s-kaikoura-whales"]["ll"], "activity": "vista", "name": "Point Kean · spot hvaler fra kysten"},
    {"from": 610, "to": 810, "leg": 23, "portion": [kean_in, sumner_in], "name": "på vej til Sumner"},
    {"from": 810, "to": 900, "point": sumner, "activity": "beach", "name": "Sumner · tjek bølgerne, muligt surf"},
    {"from": 900, "to": 1020, "point": cafe, "activity": "cafe-work", "name": "Sumner · arbejde på en café"},
    {"from": 1020, "to": 1040, "leg": 23, "portion": [sumner_in, 1], "name": "på vej til Godley Head"},
    {"from": 1040, "to": 1080, "point": days[2]["stay"]["ll"], "activity": "camp", "name": "Godley Head · slår tagteltet op"},
    {"from": 1080, "to": 1140, "point": days[2]["stay"]["ll"], "activity": "food", "name": "Godley Head · aftensmad"},
    {"from": 1140, "to": 1320, "point": days[2]["stay"]["ll"], "activity": "beer", "name": "Godley Head · hygger i campingstolen"},
]
days[2]["note"] = "Point Kean og derefter Sumner til muligt surf ved gode bølger og caféarbejde, før booket Godley Head. Tider og caféplacering er anslået; ingen café er valgt. Kortet bekræfter ikke en surfsession. Hvalerne er illustrationer, ikke observationer."

# The arrival evening and ferry have their own known/assumed time windows.
airport = spots["s-airport"]["ll"]
airport_progress = progress_at(data["legs"][1]["pts"], airport)
sumner_out = progress_at(data["legs"][1]["pts"], sumner)
opawa_progress = progress_at(data["legs"][1]["pts"], spots["s-challenge-opawa"]["ll"])
npd_progress = progress_at(data["legs"][1]["pts"], spots["s-npd-brougham"]["ll"])
assert sumner_out < opawa_progress < npd_progress < airport_progress
days[3]["segments"] = [
    {"from": 480, "to": 540, "point": data["bases"][19]["ll"], "activity": "food", "name": "Godley Head · morgenmad"},
    {"from": 540, "to": 585, "point": data["bases"][19]["ll"], "activity": "packing", "name": "Godley Head · pakker sammen før check-out kl. 10"},
    {"from": 585, "to": 610, "leg": 1, "portion": [0, sumner_out], "name": "på vej til Sumner"},
    {"from": 610, "to": 700, "point": sumner, "activity": "beach", "name": "Sumner · tjek bølgerne, muligt surf"},
    {"from": 700, "to": 945, "point": cafe, "activity": "cafe-work", "name": "Sumner · arbejde på en café"},
    {"from": 945, "to": 970, "leg": 1, "portion": [sumner_out, opawa_progress], "name": "på vej til Challenge Opawa"},
    {"from": 970, "to": 990, "point": spots["s-challenge-opawa"]["ll"], "activity": "fuel", "name": "Challenge Opawa · fylder gas og tjekker dæk"},
    {"from": 990, "to": 995, "leg": 1, "portion": [opawa_progress, npd_progress], "name": "på vej til NPD Brougham St"},
    {"from": 995, "to": 1005, "point": spots["s-npd-brougham"]["ll"], "activity": "fuel", "name": "NPD Brougham St · tanker bilen"},
    {"from": 1005, "to": 1035, "leg": 1, "portion": [npd_progress, airport_progress], "name": "på vej til Christchurch lufthavn"},
    {"from": 1035, "to": 1140, "point": airport, "activity": "airport", "name": "Henter Helena i Christchurch kl. 18.10"},
    {"from": 1140, "to": 1290, "leg": 1, "portion": [airport_progress, 1], "name": "på vej til Route79"},
]
days[3]["note"] = "Sumner om dagen: caféarbejde og surf kun ved gode bølger. Café og tider er anslået. Afgang fra Sumner cirka kl. 15.45 med gas og luft ved Challenge Opawa og tank ved NPD Brougham St; Helena lander kl. 18.10. Booket nat på Route79."
days[8]["segments"] = [
    {"from": 480, "to": 495, "leg": 6, "portion": [0, .5], "name": "på vej til Alex Knob"},
    {"from": 495, "to": 975, "point": spots["s59"]["ll"], "activity": "hike", "name": "Alex Knob"},
    {"from": 975, "to": 990, "leg": 6, "portion": [.5, 1], "name": "tilbage til Otto/MacDonalds"},
]
days[17]["segments"] = [
    {"from": 330, "to": 350, "leg": 12, "name": "Waikawa Bay → Bluebridge i Picton"},
    {"from": 350, "to": 405, "point": data["legs"][12]["pts"][-1], "activity": "walk", "name": "Bluebridge · check-in senest kl. 06.45"},
    {"from": 405, "to": 465, "point": data["legs"][12]["pts"][-1], "activity": "walk", "name": "Bluebridge · venter på ombordkørsel"},
    {"from": 465, "to": 675, "ferry": 0, "activity": "ferry", "name": "Picton → Wellington"},
    {"from": 690, "to": 700, "leg": 13, "name": "på vej til Wellington"},
    {"from": 780, "to": 960, "point": spots["s10"]["ll"], "activity": "city", "name": "Wellington"},
]
days[17]["note"] = "Bluebridge er ombooket og bekræftet til tir 1 dec kl. 07.45, Picton → Wellington. Planlagt afgang fra den bookede Waikawa Bay Holiday Park kl. 05.30; ca. 10 minutters kørsel til 1 Lagoon Road, med ekstra tid i illustrationen. Check-in lukker kl. 06.45 efter operatørens aktuelle regel. Turen fra campen til terminalen går uden om de varslede lukninger på Port Underwood Road og Queen Charlotte Drive ved Bythells Bay. Aftal den praktiske tidlige udkørsel med campen. Sejltid og ankomst er anslået. Airbnb i Vic Central er booket 1.–2. december; check-in efter kl. 14 og check-out før kl. 11. Parkering er separat."
# Mount Stokes is fixed; the road closure can require waiting until 17:00.
days[16]["segments"] = [
    {"from": 360, "to": 460, "leg": 25, "name": "til Mount Stokes-parkeringen før vejlukningen"},
    {"from": 460, "to": 760, "point": spots["s57"]["ll"], "activity": "hike", "name": "Mount Stokes · top og retur"},
    {"from": 760, "to": 1020, "point": data["legs"][25]["pts"][-1], "activity": "food", "name": "frokost og mulig ventetid på vejadgang"},
    {"from": 1020, "to": 1200, "leg": 26, "name": "til booket Waikawa Bay efter genåbning"},
]
days[16]["note"] = "Mount Stokes er fast planlagt 30. november efter check-out fra Mistletoe Bay. Natten i Waikawa Bay Holiday Park er booket, NZ$46,13 inklusive kortgebyr. Tidlig afgang og hjemkørsel efter mulig ventetid til kl. 17 er anslået; passage er ikke aftalt. Sen ankomst til campen og tidlig udkørsel til færgen skal aftales. Illustrationens venteposition er ved parkeringen, ikke live GPS."
manu = data["activityTargets"][0]
days[24]["segments"] = [{"from": 600, "to": 810, "point": manu["ll"], "activity": "surf", "name": "Muligt surfbesøg · Manu Bay"}]
# 6 December has one fixed booking at noon. Other durations are planning estimates.
wai_progress = progress_at(data["legs"][19]["pts"], spots["s21"]["ll"])
spa_progress = progress_at(data["legs"][19]["pts"], spots["spa-polynesian6"]["ll"])
puia_progress = progress_at(data["legs"][19]["pts"], spots["te-puia6"]["ll"])
waitomo_village = [-38.2614, 175.1080]  # Approximate public village centre, not a chosen restaurant.
village_progress = progress_at(data["legs"][27]["pts"], waitomo_village)
days[22]["segments"] = [
    {"from": 450, "to": 510, "leg": 19, "portion": [0, wai_progress], "name": "til Waimangu ved åbningstid"},
    {"from": 510, "to": 630, "point": spots["s21"]["ll"], "activity": "hike", "name": "Waimangu · planlagt kl. 08.30–10.30"},
    {"from": 630, "to": 700, "leg": 19, "portion": [wai_progress, spa_progress], "name": "til booket Polynesian Spa i Rotorua"},
    {"from": 700, "to": 720, "point": spots["spa-polynesian6"]["ll"], "activity": "walk", "name": "fremmøde før spa kl. 12"},
    {"from": 720, "to": 840, "point": spots["spa-polynesian6"]["ll"], "activity": "swim", "name": "Polynesian Spa · booket start kl. 12, varighed anslået"},
    {"from": 840, "to": 855, "leg": 19, "portion": [spa_progress, puia_progress], "name": "til Te Puia efter spa"},
    {"from": 855, "to": 885, "point": spots["te-puia6"]["ll"], "activity": "food", "name": "pause før planlagt Te Puia-besøg"},
    {"from": 885, "to": 900, "point": spots["te-puia6"]["ll"], "activity": "walk", "name": "Te Puia · fremmøde til planlagt tur"},
    {"from": 900, "to": 990, "point": spots["te-puia6"]["ll"], "activity": "walk", "name": "Te Puia · Te Rā kl. 15, planlagt og ikke booket"},
    {"from": 990, "to": 1140, "leg": 19, "portion": [puia_progress, 1], "name": "direkte til Waitomo efter Te Puia"},
    {"from": 1140, "to": 1150, "point": data["bases"][16]["ll"], "activity": "camp", "name": "Check-in på Waitomo TOP 10 før middag"},
    {"from": 1150, "to": 1160, "leg": 27, "portion": [0, village_progress], "name": "fra campen til aftensmad i Waitomo by"},
    {"from": 1160, "to": 1170, "point": waitomo_village, "activity": "walk", "name": "fremme i Waitomo by før aftensmad"},
    {"from": 1170, "to": 1230, "point": waitomo_village, "activity": "food", "name": "Aftensmad ude i Waitomo by"},
    {"from": 1235, "to": 1270, "leg": 27, "portion": [village_progress, 1], "name": "fra Waitomo by til Mangapohue efter aftensmad"},
    {"from": 1275, "to": 1320, "point": spots["s25"]["ll"], "activity": "walk", "name": "Gratis glowworms · Mangapohue"},
    {"from": 1320, "to": 1355, "leg": 28, "name": "retur til Waitomo TOP 10 efter glowworms"},
    {"from": 1355, "to": 1380, "point": data["bases"][16]["ll"], "activity": "camp", "name": "slår tagteltet op efter glowworms"},
]
days[22]["note"] = "Polynesian Spa er booket søndag 6. december med start kl. 12. Område, pris og faktisk varighed er ikke oplyst; kl. 12–14 er kun et planlægningsskøn. Waimangu kl. 08.30–10.30 og Te Puia kl. 15–16.30 er planlagt, ikke booket. Te Puia kræver fremmøde kl. 14.45 og særskilt booking; offentliggjort pris NZ$210 for to. Blue Spring er kun et tilvalg og er ikke med i dagens kørselsrute. Aftal sen check-in i Waitomo efter kl. 18 og retur omkring kl. 22.30–23. Check ind på campen omkring kl. 18.45–19, kør ud og spis i Waitomo by kl. 19.30–20.30, fortsæt til glowworms og slå først tagteltet op efter retur. Restaurant og køkkenets åbningstid skal bekræftes; The Tomos websider er uenige om søndag. Byens punkt og korte kørsel dertil er omtrentlige, ikke en valgt restaurant. Ingen andre aktivitetsbookinger er bekræftet."
days[24]["note"] = "Surfbesøget er en mulighed i planen. Scenen viser et skøn og bekræfter ikke, at de faktisk surfer."

data["locationPlan"] = {
    "timeZone": "Pacific/Auckland", "version": 1,
    "start": {"name": "South New Brighton", "ll": [-43.53016, 172.73651], "camp": False, "coastal": True},
    "days": days,
    "assumptions": "Dagstider, pauser og aktiviteternes varighed er anslået. Seneste faste sted bruges ved åbne valg."
}
source = source[:match.start(2)] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + source[match.end(2):]
PAGE.write_text(source)
print(f"Built {len(days)} approximate NZ-time days and Helena's estimated Brisbane flight.")
