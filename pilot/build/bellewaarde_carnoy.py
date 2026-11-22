"""Pilot 2 rows: Bellewaarde 16 Jun 1915 (P26 control) and Carnoy 1 Jul 1916
(P27 flame, with a P17 same-day neighbour).

bellewaarde15-0616-d03  V Corps attack, 3rd Division (BOH ii pp. 98-102).
                        Control, matched to ypres15-0524-d28 (gas on the same
                        ground, 23 days earlier).
somme16-0701-d18        18th Division; a Livens flame projector cleared the
                        west side of the Carnoy crater zone (BOH iii pp. 321-
                        340). NOTE: the projector covered only a strip of the
                        division's front; the row is divisional.
somme16-0701q-d30       30th Division beside it, same corps and plan, no flame
                        (P17 neighbour control).
The 7th Division (left neighbour, XV Corps) is not drafted.
Run once; refuses to overwrite.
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


def g(v, q, conf=0.95):
    return {"value": v, "quote": q, "source_id": "timeline", "confidence": conf,
            "coder": {"kind": "human", "name": "pilot-timeline"}, "coded_at": NOW}


def meta(cid, **kw):
    w(f"data/meta/{cid}.json", json.dumps({"series_id": None, "fame": 1, **kw}, indent=2))


def gold_control(attack, why="Control: no new method (P26); 0 by rule."):
    w(f"data/gold/{attack}.json", json.dumps({"pre": {
        "months_since_first_use": g(0, why),
        "series_position": g(1, "Control: no new method; ordinary attack (P26).")}}))


# -------------------------------------------------------------- Bellewaarde
A = "bellewaarde15-0616"
w(f"sources/{A}/names.txt", """
PLACE: Bellewaarde ridge | Bellewaarde Farm | Bellewaarde
PLACE: Hooge
PLACE: Railway Wood
PLACE: Zouave Wood
PLACE: Menin road | Ypres-Menin road
PLACE: Ypres
PLACE: Kemmel
PLACE: Givenchy
ARMY: Second Army
CORPS: V. Corps
CORPS: II. Corps
CORPS: VI. Corps
CORPS: French XXXVI. Corps | XXXVI. Corps
CORPS: XXVII. Reserve Corps
CORPS: XV. Corps
DIVISION: 3rd Division
DIVISION: 14th Division
DIVISION: 50th Division
BRIGADE: 7th Brigade
BRIGADE: 8th Brigade
BRIGADE: 9th Brigade
BRIGADE: 42nd Brigade
UNIT: 4/Royal Fusiliers | Royal Fusiliers
UNIT: 1/Royal Scots Fusiliers | Royal Scots Fusiliers
UNIT: 1/Northumberland Fusiliers | Northumberland Fusiliers
UNIT: 1/Wiltshire
UNIT: 1/Lincolnshire | Lincolnshire
UNIT: 1/10th King's (Liverpool Scottish) | Liverpool Scottish
UNIT: H.A.C.
UNIT: 2/R. Irish Rifles | Royal Irish Rifles | R. Irish Rifles
UNIT: 3/Worcestershire | Worcestershire
UNIT: 1/4th South Lancashire | South Lancashire
UNIT: No. 2 Group H.A.R.
UNIT: No. 6 Squadron R.F.C.
UNIT: 246th and 248th Reserve Regiments
UNIT: 132nd Regiment
PERSON: Allenby
PERSON: Plumer
PERSON: Haldane
PERSON: Douglas Smith
PERSON: Ballard
PERSON: Markham
PERSON: Stuart
PERSON: Hoskins
""")
w(f"sources/{A}/pre/01-plan.md", """
source_id: boh-ii-p98-99
From [the] ridge, situated on the eastern side of the lake, the enemy was able to overlook the greater part of the ground east of Ypres. A minor operation -- timed to coincide with and assist as a diversion the attacks at Givenchy -- was therefore planned by the V. Corps (Lieut.-General Sir E. Allenby). Its object was to improve the position by the capture of the ridge, which would deprive the enemy of observation, and at the same time straighten out the re-entrant in the British line between Hooge and Railway Wood. General Plumer (Second Army) attached No. 2 Group H.A.R., with a very limited allotment of ammunition, and No. 6 Squadron R.F.C. to the V. Corps for the attack.

[Footnote: the guns, with total allotment of ammunition, were] 9.2-inch howitzers 8 (300 rounds); 6-inch guns 2 (100); 6-inch howitzers 8 (450); 60-pdrs. 8 (1,200); 4.7-inch 6 (2,000). The divisional artillery employed included: 5-inch howitzers 6 (500 rounds); 4.5-inch howitzers 12 (2,000); 18-pdrs. 66 (12,000); 2.75-inch 4 (400).

The wire, being hidden for the most part by the remains of trees, was impossible to reach and cut with shrapnel ; high explosive shell was therefore used and proved very effective [...]. Eight lines of jumping-off trenches, four behind the front trenches and four behind the support line were dug ; but, all the ground being under observation, they were discovered and ranged on by the enemy, and to save the troops from being heavily shelled whilst waiting for the assault it was decided to attack at dawn. [...] Reliance was placed on surprise as to time rather than deception as to the place of attack. Unfortunately the German observation posts on [the] ridge were too far away to be taken in the first rush ; they commanded all the ground over which the advance was made.
""")
w(f"sources/{A}-d03/pre/01.md", """
source_id: boh-ii-p100
This row is an attacking division's sector: the 3rd Division.

The actual assault was entrusted to the 9th and 7th Brigades of the 3rd Division (Major-General J. A. L. Haldane), which relieved the 8th Brigade in the line on the night of the 15th/16th, and formed up in four lines undiscovered by the enemy. [...]

The attack was divided into three stages : the first objective was the German front line ; the second, the line of the road from Hooge to [the] Farm ; and the final one the trench on the edge of the lake. [...]

[Footnote:] the 9th Brigade had [...] 3,663 [men]. The 42nd Brigade of the 14th Division, assembled south-east of Ypres, [was available to the V. Corps].
""")
w(f"sources/{A}-d03/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): on the front of attack the enemy's trenches were about fifty yards distant in the centre, and about two hundred on the flanks. The final objective, the trench on the edge of the lake, is not given a distance.
""")
w(f"sources/{A}-d03/outcome/01.md", """
source_id: boh-ii-p100-102
The bombardment was begun at 2.30 a.m. and continued, with pauses, until 4.15 a.m., when the artillery lifted, and the infantry assaulted and captured the German front line with very little resistance. [...] The 3rd Line caught up the 2nd, which was waiting for the barrage to lift, and so fast did the four battalions push on, that they ran into their own artillery fire directed on the second objective [...].

The trenches grew crowded with men, units got mixed up, and it became almost impossible to organize or control the fight ; and to add to the confusion, German artillery fire, very heavy and accurate, swept the battalions of the 3rd Division from three sides. Nevertheless, the German second line was reached, and some [...] actually got through to the final objective. [...] About 7.30 a.m. the enemy made a definite counter-attack, which was repulsed [...] ; but at 9.30 a.m., being still under very heavy shell fire and having no bombs left, the attackers fell back to the first line of German trenches [...].

[The 42nd Brigade was ordered up; the afternoon attack, delivered at 3.30 p.m. by less than two battalions, was stopped by fire.] Thus no further progress could be made, and eventually, at 6 p.m., it was decided to consolidate what had been previously gained, the German front line for half a mile between the Menin road and Railway Wood, and the area of No Man's Land behind. The re-entrant had been slightly reduced [...] but the enemy remained in possession of [the] ridge and the observation posts on it.

The casualties of the 3rd Division had been 140 officers and 3,391 men [...]. The Germans lost 157 prisoners and had some three hundred other casualties.
""")
w(f"sources/{A}-d03/outcome/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the German front trench was fifty to two hundred yards from the British front. The ground held at the end was the German front line, for half a mile of front.
""")
meta(f"{A}-d03", name="Bellewaarde 16 June, 3rd Division", date="1915-06-16",
     campaign_id="bellewaarde-1915", attack_id=A, sector="d03", kind="control",
     matched_to="ypres15-0524-d28", row_basis="attacker")
gold_control(A)

# ------------------------------------------------------------ Carnoy 1916
C = "somme16-0701"
Q = "somme16-0701q"
NAMES_C = """
PLACE: Carnoy
PLACE: Montauban Alley | Montauban
PLACE: Mametz spur | Mametz
PLACE: Maricourt ridge | Maricourt
PLACE: Carnoy spur
PLACE: Pommiers Trench | Pommiers Redoubt | Pommiers Lane | Pommiers line | Pommiers
PLACE: Casino Point
PLACE: Breslau Support Trench | Breslau Alley | Breslau Trench
PLACE: the Loop | The Loop | Loop Trench
PLACE: Back Trench
PLACE: Train Alley
PLACE: Caterpillar Valley | Caterpillar Wood | Caterpillar Trench
PLACE: Glatz Redoubt
PLACE: Dublin Trench | Dublin Redoubt
PLACE: Casement Trench
PLACE: Alt Trench
PLACE: Nord Alley
PLACE: Talus Boise
PLACE: Railway Valley
PLACE: German's Wood
PLACE: The Warren | the Warren
PLACE: The Castle
PLACE: Beetle Alley
PLACE: Maple Trench
PLACE: White Trench
PLACE: Popoff Lane
PLACE: Black Alley
PLACE: The Triangle
PLACE: La Briqueterie
PLACE: Bernafay Wood
PLACE: Trones Wood | Trônes Wood
PLACE: Cambridge Copse
PLACE: Billon Wood
PLACE: Faviere Wood
PLACE: Guillemont
PLACE: Longueval
PLACE: Bazentin le Grand | Bazentin
PLACE: Maurepas
PLACE: Hardecourt
PLACE: Falfemont Farm
PLACE: Somme
CORPS: XIII. Corps
CORPS: XV. Corps
CORPS: French XX. Corps | XX. Corps
DIVISION: 18th Division | 18th (Eastern) Division
DIVISION: 30th Division
DIVISION: 9th Division
DIVISION: 7th Division
DIVISION: French 39th Division
DIVISION: 12th Division
DIVISION: 28th Reserve Division
DIVISION: 10th Bavarian Division
BRIGADE: 53rd Brigade
BRIGADE: 54th Brigade
BRIGADE: 55th Brigade
BRIGADE: 89th Brigade
BRIGADE: 90th Brigade
BRIGADE: 21st Brigade
BRIGADE: 91st Brigade
UNIT: 183rd Tunnelling Company R.E. | 183rd Tunnelling Company
UNIT: 7/Buffs | Buffs
UNIT: 7/Queen's | Queen's
UNIT: 8/East Surrey | East Surrey
UNIT: 7/Royal West Kent | 7/R. West Kent | West Kent
UNIT: 8/Norfolk | Norfolk
UNIT: 6/Royal Berkshire | 6/R. Berkshire | Berkshire
UNIT: 10/Essex | Essex
UNIT: 8/Suffolk
UNIT: 7/Bedfordshire | Bedfordshire
UNIT: 11/Royal Fusiliers | Royal Fusiliers
UNIT: 6/Northamptonshire
UNIT: 8/Royal Sussex
UNIT: 17/King's
UNIT: 20/King's
UNIT: 18/King's
UNIT: 19/Manchester
UNIT: 17/Manchester
UNIT: 16/Manchester | Manchesters
UNIT: 2/R. Scots Fusiliers | Scots Fusiliers
UNIT: 2/Green Howards
UNIT: 2/Wiltshire
UNIT: 2/Bedfordshire
UNIT: 11/South Lancashire
UNIT: 149th Brigade R.F.A.
UNIT: 201st Field Company R.E.
UNIT: No. 5 Battalion Special Brigade R.E.
UNIT: 153rd Regiment
UNIT: 6th Bavarian Reserve Regiment
UNIT: 16th Bavarian Regiment
UNIT: 109th Reserve Regiment | 109th Regiment
UNIT: 62nd Regiment
UNIT: 63rd
UNIT: 23rd Regiment
UNIT: Feld.-Art. Regt. No. 21
PERSON: Maxse
PERSON: Jackson
PERSON: Higginson
PERSON: Shoubridge
PERSON: Livens
PERSON: Shea
PERSON: Stanley
PERSON: Sackville-West | Sackville
PERSON: Steavenson
PERSON: Metcalfe
PERSON: White
PERSON: Fairfax
PERSON: Le Petit
PERSON: Walsh
"""
w(f"sources/{C}/names.txt", NAMES_C)
w(f"sources/{Q}/names.txt", NAMES_C)
PLAN_C = """
source_id: boh-iii-p321-325
The German position was held by about 9 battalions of the 12th, 28th Reserve and 10th Bavarian Divisions. The German defences consisted of a front position of several trenches, with a recently dug reserve line [...] 700 to 1,000 yards behind it. [...] The 2nd Position, some three thousand yards behind the first [...]. The 3rd Position was in course of construction. The front system was strengthened by numerous strongpoints [...].

[Footnote:] The 6th Bavarian Reserve Regiment (10th Bavarian Division) held from the Somme to the Montauban -- Carnoy road, with the 63rd (opposite the French) and 62nd Regiments (12th Division) in support ; and the 109th Reserve Regiment (28th Reserve Division) from that road to Mametz (inclusive). Attempts had been made on the night of the 30th June/1st July to relieve the 109th by the 23rd Regiment (12th Division), but, on account of heavy fire, only 1 1/2 companies had got up to the line, the others remaining at Montauban.

The 30th Division was to attack on the right, the 18th on the left [...]. The 9th Division was to be in corps reserve, assembling about Billon Wood (2 miles behind the front) [...].

[The corps heavy artillery] gives one heavy gun or howitzer for every 47 yards ; with a field gun or howitzer to every 17 yards of front. [It], combined with that of the French XX. Corps on the right, was greatly superior in numbers to the German in this sector, being nearly four to one [...].

It was decided not to attempt to cover the assault across No Man's Land by smoke [...]. Although the morning was fine, the low ground near Carnoy, where the British and German front trenches lay, was at first hidden in mist, which cleared about 7 a.m.
"""
w(f"sources/{C}/pre/01-plan.md", PLAN_C)
w(f"sources/{Q}/pre/01-plan.md", PLAN_C)
w(f"sources/{C}-d18/pre/01.md", """
source_id: boh-iii-p323-329
This row is an attacking division's sector: the 18th Division.

The 18th Division, moving up the Carnoy spur and the southern slope of the Mametz spur, was to capture the first objective, Train Alley and Pommiers Trench, using its three brigades in line. These, continuing abreast, were all to go on to the second objective, Montauban Alley [...]. The total advance was nearly two thousand yards. The division was then, if possible, to push on to its third objective, a short distance only on the right but four hundred yards or more on the left [...].

Major-General Maxse attacked with his three brigades in line, from right to left, the 55th, the 53rd and the 54th. Having been in the area since March, the units knew it well. There had been mine fighting in May on the Carnoy front, resulting in a mass of small craters which covered a width of about a hundred and fifty yards in No Man's Land close to the Carnoy -- Montauban road. The Germans here had withdrawn from the front line after filling it with barbed wire and spiked stakes, and held the support line ; but they continued to occupy some of the craters, in which they had built dug-outs, with a few machine guns and snipers. The 55th and 53rd Brigades were to pass on either side of the crater zone, which was to be cleared and occupied by a party from the 55th Brigade, assisted by a large flame projector.

[Footnote:] This flame projector was under the direction of Major W. H. Livens, R.E. [...]. The range of the flame was limited by its being in a fixed emplacement at the end of a Russian sap.

[Footnote:] The 18th Division [...] had not taken part in any previous battle.

At 7.27 a.m. two mines (one 5,000 lbs. and the other 500 lbs.), laid by the 183rd Tunnelling Company R.E., were fired [...] under the enemy's parapet, at the salient Casino Point and at the western end of the enemy front to be attacked, in order to destroy flanking machine guns and blow in dug-outs. [...] the leading lines of the three brigades started forward from old trenches cleaned out for the purpose and from taped positions.

[Footnote:] It was considered that freshly dug assembly trenches would probably give the enemy warning of the assault.
""")
w(f"sources/{C}-d18/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): No Man's Land was only about two hundred yards wide. The German reserve line (first objective) lay 700 to 1,000 yards behind the front position; the total advance to the second objective was nearly two thousand yards.
""")
w(f"sources/{C}-d18/outcome/01.md", """
source_id: boh-iii-p330-333
The bombardment of the crater area had not, however, destroyed its garrison, and, although the flame projector on the western side of it successfully stifled resistance there, the eastern side was not affected, and the clearing party [...] was unable to force an entry. A German machine gun firing eastwards along No Man's Land from the craters, and some others just east of the crater area, were therefore able to rake the line of the 7/Queen's, on the left of the 55th Brigade, causing it, and the following troops of the 7/Royal West Kent, heavy casualties. The confusion and delay which ensued gave the Germans time to man the support trench [...]. When therefore the barrage lifted and the advance was continued, there were over three hundred Germans ready in position [...].

The 53rd Brigade, west of the Carnoy road [...] was able to get forward more easily. This was due to the effect on its right of the flame projector, which cleared resistance off the western edge of the Carnoy craters, and on its left, of the mine under Casino Point, which destroyed the flanking arrangements [...]. The wire having been almost completely cut, the battalions crossed the enemy front and support lines, meeting little opposition [...] and at 7.50 a.m. Pommiers Trench was occupied [...].

Meantime the 54th Brigade [...] had crossed both the German front and support lines with little loss. [...] At 7.50 a.m., on the lift of the guns, this trench, the first objective, was at once assaulted and entered [...].

[Pommiers Redoubt] made a stout defence. [...] The fight for the redoubt lasted an hour ; the casualties incurred were heavy [...] the Bedfordshire and Royal Fusiliers [...] pressed on to Beetle Alley [...]. This trench was entered at 10.15 a.m. [...].
""")
w(f"sources/{C}-d18/outcome/02.md", """
source_id: boh-iii-p338-340
By the original time-table, the objective of the 18th Division, the northern face of the Montauban ridge, should have been reached by 10 a.m. ; although the left of the division had got there by that hour, the right was still short of Train Alley, while the centre -- the inner wings of the 55th and 53rd Brigades -- was still near the German old front trench. It was not till 9.30 a.m. that the clearing party of the 7/Buffs was able to overcome the unexpectedly strenuous opposition in the Carnoy crater area, which had proved a regular warren of Germans. [...]

[The Germans about Breslau Support Trench and the Loop gave way after 10 a.m.; the strongpoint in Back Trench surrendered about 2 p.m.] Thus the right half of the second objective of the 18th Division was secured. [...] the whole alley, the second objective of the 18th Division, was in British possession.

[...] Both Norfolks and Berkshire established advanced parties in the third objective, the advanced line overlooking Caterpillar Wood [...]. On the front of the 54th Brigade, the 7/Bedfordshire and 11/Royal Fusiliers had worked forward to White Trench, their third objective [...].

[Casualties: 7/Queen's 15 officers and 463 other ranks ; 8/Norfolk 11 and 292 ; 6/R. Berkshire 12 and 339.]
""")
w(f"sources/{C}-d18/outcome/03-geography.md", """
source_id: geo
Geography (distances as stated in the source): the second objective, Montauban Alley, lay nearly two thousand yards from the start line; the third objective lay a short distance beyond it on the right and four hundred yards or more on the left.
""")
w(f"sources/{Q}-d30/pre/01.md", """
source_id: boh-iii-p322-326
This row is an attacking division's sector: the 30th Division.

[As soon as the plan was settled,] the 30th Division dug a new front trench, 150-200 yards nearer the enemy, with six communication trenches [...].

The two leading brigades of the 30th Division were to capture the first objective, Dublin Trench -- Glatz Redoubt, between Maricourt ridge and Montauban, in two stages, by 8.28 a.m. [...] The third brigade, moving up Railway Valley, was then, at 9.30 a.m., to pass through the leading ones and capture Montauban, the second objective. [...]

At 7.22 a.m. there was a hurricane bombardment by six Stokes mortar batteries distributed on the divisional front at the end of special Russian saps, opened up during the previous night. At 7.30 a.m. through the mist and smoke the two leading battalions [...] advanced in quick time, with rifles slung, across No Man's Land -- which averaged 500 yards in width -- in extended lines of companies at 100 paces' distance.

[Footnote:] Except these battalions, the units of the division had not taken part in any previous battle [...].
""")
w(f"sources/{Q}-d30/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): No Man's Land averaged 500 yards in width. The German reserve line (first objective) lay 700 to 1,000 yards behind the front position; Montauban, the second objective, beyond it.
""")
w(f"sources/{Q}-d30/outcome/01.md", """
source_id: boh-iii-p326-328
The wire of the front line was found to have been exceedingly well cut [...]. The German defenders, cowed perhaps by the bombardment and certainly depressed by want of food, no rations having reached them for six days, were not out of their dug-outs in time to man the trench, and offered little resistance. Three hundred prisoners [...] were subsequently captured in the dug-outs by the "mopping-up" parties [...]. The 89th Brigade pressed on with the utmost steadiness to Dublin Trench, the first objective, which was reached at 8.30 a.m. [...]

The 21st Brigade achieved similar success. The German front line was crossed with few casualties. [...] The 18/King's [...] had been severely handled by enfilade machine-gun and rifle fire from the western side of Railway Valley, where the 18th Division was in difficulties. [...] The 21st Brigade [...] advanced without further incident to Glatz Redoubt, which was reached at 8.35 a.m. [...] The 30th Division [...] had thus attained its first objective in little over an hour.
""")
w(f"sources/{Q}-d30/outcome/02.md", """
source_id: boh-iii-p334-335
[The 90th Brigade went through at 8.30 a.m.] Train Alley and the 21st Brigade line was reached fifteen minutes before scheduled time [...]. The front wave sprang forward and swept up the slope to the village [...]. Although the trench outside the southern edge of Montauban was well-sited, the Germans made no effort to defend it, and the village was entered [...] at 10.5 a.m. without opposition. [...] By 11 a.m. [...] the part of Montauban Alley beyond the northernmost houses, the second and last objective, was entered. [...] Across Caterpillar Valley beyond could be seen several hundreds more [Germans] streaming northwards [...]. The last to leave were the German field artillerymen, driven from their guns in Caterpillar Valley [...].

[La Briqueterie was taken at 12.34 p.m.] The 30th Division had most successfully and expeditiously accomplished the first phase of its task, reaching and holding its second objective. It had cleared the Germans off a frontage of fifteen hundred yards to a depth of two thousand yards, captured 12 officers and 489 other ranks, and three field guns [...]. The French XX. Corps on the right [...] was prepared to go on ; the men of the 30th Division were not tired, nor had the losses been heavy ; and the XIII. Corps reserve, the 9th Division, was available [...]. But failure on other parts of the British battle line led to Major-General Shea being ordered to delay the initiation of the further phases [...]. Patrols were sent out, including some into Bernafay Wood which was found empty [...].
""")
w(f"sources/{Q}-d30/outcome/03-geography.md", """
source_id: geo
Geography (distances as stated in the source): the division cleared a frontage of fifteen hundred yards to a depth of two thousand yards.
""")
meta(f"{C}-d18", name="Carnoy 1 July 1916, 18th Division", date="1916-07-01",
     campaign_id="somme-1916", attack_id=C, sector="d18", kind="novel",
     row_basis="attacker", **{"series_id": "flame-1916"})
meta(f"{Q}-d30", name="Montauban 1 July 1916, 30th Division", date="1916-07-01",
     campaign_id="somme-1916", attack_id=Q, sector="d30", kind="control",
     neighbour_of=C, row_basis="attacker")
w(f"data/gold/{C}.json", json.dumps({"pre": {
    "months_since_first_use": g(16.2, "First flame-projector attack, German on the French at "
                                "Malancourt 26 Feb 1915; this attack 1 Jul 1916: 16.2 months. "
                                "From general history, not the passages: CHECK.", 0.6),
    "series_position": g(1, "First British use of a flame projector in an attack (BOH iii "
                         "p329 footnote). CHECK.", 0.7)}}))
gold_control(Q, "Neighbour control (P17): no flame on this front; 0 by rule.")
print("written")
