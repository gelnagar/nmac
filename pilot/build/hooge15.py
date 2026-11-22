"""Pilot 2 (P26, P27): the Hooge pair, BOH 1915 vol II pp. 102-109.

hooge15-0730-b41  German flame attack on the 41st Brigade (novel, flame)
hooge15-0809-d06  6th Division's deliberate attack to retake it (control)

Passages trimmed from tools/find_passages.py drafts. Run once from nmac/;
it refuses to overwrite.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOW = "2026-11-18T12:00:00Z"


def w(rel, s):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        raise SystemExit(f"{rel} exists")
    p.write_text(s.strip() + "\n", encoding="utf-8")


def meta(cid, d):
    w(f"data/meta/{cid}.json", json.dumps(d, indent=2))


def g(v, q, c=0.95):
    return {"value": v, "quote": q, "source_id": "timeline", "confidence": c,
            "coder": {"kind": "human", "name": "pilot-timeline"}, "coded_at": NOW}


NAMES_COMMON = """
PLACE: Hooge | Hooge chateau | Hooge village
PLACE: Ypres-Menin road | Menin road
PLACE: Ypres
PLACE: Sanctuary Wood | Sanctuary
PLACE: Zouave Wood | Zouave
PLACE: Railway Wood
PLACE: Vlamertinghe
PLACE: St. Jean
PLACE: Hill 60
PLACE: Pilckem ridge
PLACE: Boesinghe
ARMY: Second Army
CORPS: VI. Corps
CORPS: XXXVI. Corps
BRIGADE: 41st Brigade
BRIGADE: 42nd Brigade
BRIGADE: 43rd Brigade
BRIGADE: 8th Brigade
BRIGADE: 9th Brigade
BRIGADE: 16th Brigade
BRIGADE: 18th Brigade
DIVISION: 14th Division
DIVISION: 46th Division
DIVISION: 6th Division
DIVISION: 3rd Division
DIVISION: 17th Division
DIVISION: 28th Division
DIVISION: 49th Division
UNIT: 126th Regiment
UNIT: 132nd Regiment
UNIT: No. 2 Group H.A.R.
""".strip() + "\n"

# --- Hooge 30 July 1915: German flame attack (novel, P27) -------------------
w("sources/hooge15-0730/names.txt", NAMES_COMMON + """
UNIT: 8/Rifle Brigade | 7/Rifle Brigade | Rifle Brigade
UNIT: 7/K.R.R.C. | 8/K.R.R.C. | 9/K.R.R.C.
UNIT: 1/8th Sherwood Foresters
PERSON: Nugent
PERSON: Couper
PERSON: Maclachlan
PERSON: Rennie
""")
w("sources/hooge15-0730/pre/01-situation.md", """
source_id: boh-ii-p103-104
Rumours of German retaliation, by an attack along the Menin road, were current on the 26th, but it did not take place until the morning of the 30th, and then against the Hooge sector, held by the 41st Brigade (Br.-General O. S. W. Nugent) of the 14th Division (Major-General V. Couper), which had taken over the sector a week before. [...] The sector had an evil reputation for being subject to incessant sniping and bombing, besides trench-mortaring and shell-fire ; but on the night of the 29th/30th, when the two battalions took over from the very tired and worn 7/Rifle Brigade and 8/K.R.R.C., there was ominous silence. No notice was taken by the enemy of the noise inseparable from a relief, and even a few bombs thrown by the new comers into the German trenches -- in places only fifteen feet away -- provoked no reply. Half an hour before dawn the trench garrison stood to arms and there was still complete quiet. Then at 3.15 a.m., with dramatic suddenness came the carefully planned German stroke. The site of the stables of the chateau was blown up, whilst a sudden hissing sound was heard by the two companies of the 8/Rifle Brigade on either side of the crater, and a bright crimson glare over the crater turned the whole scene red. Jets of flame as if from a line of powerful fire-hoses, spraying fire instead of water, shot across the front trenches of the Rifle Brigade and a thick black cloud formed. It was the first attack on the British with liquid fire.

[Footnote:] The "medium" liquid fire projectors (Flammenwerfer) used on this occasion -- later there was a "small" and a "large" pattern -- were cylinders containing an inflammatory mixture under pressure, with flexible tube nozzles, carried, like a portable fire extinguisher, strapped to the back of a man. The mixture was ignited at the nozzle, and produced a spurt of flame and then opaque black smoke, the incendiary effect not extending more than twenty-five or thirty yards.
""")
w("sources/hooge15-0730-b41/pre/01.md", """
source_id: boh-ii-p104-105
This row is a defending formation's sector: the 41st Brigade.

The 8/Rifle Brigade (Lieut.-Colonel R. C. Maclachlan) held the front at the Hooge crater, with the 7/K.R.R.C. (Lieut.-Colonel G. A. P. Rennie) on its right. The crater itself was untenable, owing to constant trench-mortaring and "strafing", and the trenches, dry but dilapidated beyond measure, ran up to the lip on either side, with no definite connexion round the crater.

[Divisional reserve:] The third brigade of the 14th Division, then in rest billets west of Vlamertinghe [...].
""")
w("sources/hooge15-0730-b41/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): No Man's Land was some seventy to one hundred and fifty yards wide; the German trenches were in places only fifteen feet away. Three hundred yards of open ground lay between the front and support lines in Sanctuary and Zouave Woods.
""")
w("sources/hooge15-0730-b41/outcome/01.md", """
source_id: boh-ii-p104-105
At the same time fire of every other kind was opened: trench-mortar bombs and hand-grenades deluged the front trenches, machine-gun and shrapnel bullets swept the two communication trenches and the three hundred yards of open ground between the front and support lines in Sanctuary and Zouave Woods [...].

The surprise was complete and would probably have led to an entry even at the strongest part of the line. Most of the 8/Rifle Brigade in the front trenches were overwhelmed, the rest fell back gradually over the fire-swept open ground to the support line. The enemy did not follow : he at once set about consolidating the trenches he had secured, and trying to increase his gain by attacking the 7/K.R.R.C. in front, flank and rear. There was desperate trench fighting, in which parties again brought up Flammenwerfer, but rapid fire was turned on to them at twenty yards' range, and the attempt to use them broke down. In the end, however, after several counter-attacks, all but a small sector of the K.R.R.C. trenches were lost.

The 42nd Brigade, on the left of the 41st, was not affected, and the 1/8th Sherwood Foresters (the left of the 46th Division) on the right, though attacked, managed to maintain its position. With the help of brigade reinforcements, the new line on the edge of the woods was held [...]. [A British counter-attack at 2.45 p.m.:] The attack northwards of the 41st Brigade [...] failed, not a man getting within 150 yards of the Germans ; but the attack eastwards by the 9/K.R.R.C. of the 42nd Brigade succeeded in regaining part of the lost trenches. [...] A new line was consolidated fifty yards inside the northern edge of Sanctuary Wood, and the north-east edge of Zouave Wood.
""")
w("sources/hooge15-0730-b41/outcome/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): three hundred yards of open ground lay between the British front and support lines in Sanctuary and Zouave Woods. The front lost on this day and retaken on 9 August was 700 yards.
""")
meta("hooge15-0730-b41", {"name": "Hooge 30 July, 41st Brigade", "date": "1915-07-30",
                          "campaign_id": "hooge-1915", "series_id": "flame-1915",
                          "attack_id": "hooge15-0730", "sector": "b41", "kind": "novel",
                          "row_basis": "defender", "fame": 1})

# --- Hooge 9 August 1915: British deliberate attack (control, P26) ----------
w("sources/hooge15-0809/names.txt", NAMES_COMMON + """
UNIT: 2/Durham L.I.
UNIT: 2/Sherwood Foresters
UNIT: 1/East Yorkshire
UNIT: 1/16th London | Queen's Westminster Rifles
UNIT: 1/West Yorkshire
UNIT: 1/King's Shropshire L.I.
UNIT: 2/York and Lancaster
UNIT: 1/Buffs
UNIT: 1/Leicestershire
UNIT: 12th and 1/1st London Field Companies R.E.
PERSON: Congreve
""")
w("sources/hooge15-0809/pre/01-plan.md", """
source_id: boh-ii-p106-107
It was clear that nothing but a regular attack, thoroughly prepared -- as distinguished from a hasty counter-attack -- would dislodge the enemy, and the 6th Division (Major-General W. N. Congreve) of the VI. Corps [...] was selected to make it. The 6th Division was relieved [...] and in its turn, quietly and unnoticed, took the place of the 14th [...].

[...] various demonstrations were made along the front of the Second Army to deceive the enemy as regards the intended point of attack. [...] the 49th Division [...] feigned the beginning of operations against Pilckem ridge ; the 46th Division [...] engaged Hill 60 [...] ; the 17th Division [...] dug jumping-off trenches in front of its parapets and assembly trenches in rear, with the result that the enemy concentrated fire on its front and communication trenches ; the 28th Division [...] also simulated the preparation of an assault [...].

To mislead the enemy as to the time of attack, each morning [...] his trenches were subjected to heavy shelling at an early hour, varied from day to day [...]. So, when the final and real bombardment was carried out the Germans assumed it was only the normal "hate", to which they had become accustomed, and retired to their dug-outs.
""")
w("sources/hooge15-0809/pre/02-forces.md", """
source_id: boh-ii-p107-108
The preparations of the 6th Division, the organization of its artillery support, in which two French "groupes" lent by the XXXVI. Corps and No. 2 Group H.A.R. took part [...] were particularly thorough and complete. [...] No limit was set to the expenditure of ammunition [...].

The actual assault, a concentric one, was carried out [...] by the 18th Brigade [...] and the 16th Brigade [...] of the 6th Division, with the 12th and 1/1st London Field Companies R.E. and two trench mortar batteries attached. The bombardment of the enemy's position was short and sharp, [half an hour].

In the 18th Brigade the 2/Durham L.I. led, followed by the 2/Sherwood Foresters, with the 1/East Yorkshire in support and the 1/16th London (Queen's Westminster Rifles) and 1/West Yorkshire in reserve. On the left, in the 16th Brigade, 1/King's Shropshire L.I. and 2/York and Lancaster charged side by side, with the 1/Buffs in support and the 1/Leicestershire in reserve.

[Defenders, the 126th and 132nd Regiments:] Four companies of each of these regiments were in front line when the attack began.
""")
w("sources/hooge15-0809-d06/pre/01.md", """
source_id: boh-ii-p108
This row is an attacking division's sector: the 6th Division (18th and 16th Brigades).

[...] both brigades with their battalions arranged in considerable depth advanced towards Hooge, the 18th northwards and the 16th north-eastwards, aiming to connect at the crater [...].
""")
w("sources/hooge15-0809-d06/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the distance between the front trenches varied from 500 yards on the right to 75 on the left. The front to be recovered was 700 yards.
""")
w("sources/hooge15-0809-d06/outcome/01.md", """
source_id: boh-ii-p108-109
The two assaults went right through, the leading officers and men being in the enemy front trench immediately -- some even before -- the barrage lifted ; practically the only opposition came from a few bombers. The two brigades joined hands at the crater, where there was a melee of hand-to-hand fighting, and recovered the whole front of 700 yards that had been lost. Three officers and 130 men of the 126th and 132nd Regiments and 11 machine guns were taken, and a large number of dead were found [...].

The position was immediately consolidated [...]. Some attempts at counter-attack were made by the enemy, but were at once broken up by the British artillery [...].

Subsequently a very heavy enemy bombardment compelled the evacuation, during the night, of part of the trenches east of Hooge, so that the front ran from west to east north of the Menin road and included Hooge village, the crater and the stables of the chateau ; thence it turned south to Zouave Wood, and east to the old line in Sanctuary Wood. The enemy was unable to occupy the ground vacated.
""")
w("sources/hooge15-0809-d06/outcome/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the distance between the front trenches varied from 500 yards on the right to 75 on the left. Three hundred yards of open ground lay between the old British front and support lines in Sanctuary and Zouave Woods.
""")
meta("hooge15-0809-d06", {"name": "Hooge 9 August, 6th Division", "date": "1915-08-09",
                          "campaign_id": "hooge-1915", "series_id": None,
                          "attack_id": "hooge15-0809", "sector": "d06", "kind": "control",
                          "matched_to": "hooge15-0730-b41", "row_basis": "attacker", "fame": 1})

# --- gold clock fields (P1) -------------------------------------------------
w("data/gold/hooge15-0730.json", json.dumps({"pre": {
    "months_since_first_use": g(5.1, "First German flame-projector attack, on the French at "
                                "Malancourt 26 Feb 1915; this attack 30 Jul: 5.1 months. "
                                "From general history, not the passages: CHECK.", 0.6),
    "series_position": g(1, "First German flame attack on the British (BOH ii p104).")}}))
w("data/gold/hooge15-0809.json", json.dumps({"pre": {
    "months_since_first_use": g(0, "Control: no new method (P26); 0 by rule."),
    "series_position": g(1, "Control: no new method; ordinary attack (P26).")}}))
print("written")
