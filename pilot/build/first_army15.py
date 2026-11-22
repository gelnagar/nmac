"""Pilot 2 controls (P26), First Army 1915, BOH 1915 vol II.

festubert15-0515-d02 / -dme  night assault 15/16 May (pp. 49-57), matched to
                             the same divisions' ground at Aubers 9 May.
                             NOTE: "first British night attack of the war";
                             if a coder calls night attack a new method, the
                             user decides (P26 treats it as ordinary).
givenchy15-0615-d07 / -d51   IV Corps attack 15 June (pp. 92-95).
Run once from anywhere; refuses to overwrite.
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


def g(v, q):
    return {"value": v, "quote": q, "source_id": "timeline", "confidence": 0.95,
            "coder": {"kind": "human", "name": "pilot-timeline"}, "coded_at": NOW}


def control(attack, cid, sector, name, date, campaign, matched, basis="attacker"):
    w(f"data/meta/{cid}.json", json.dumps({
        "name": name, "date": date, "campaign_id": campaign, "series_id": None,
        "attack_id": attack, "sector": sector, "kind": "control", "matched_to": matched,
        "row_basis": basis, "fame": 1}, indent=2))


def gold_control(attack):
    w(f"data/gold/{attack}.json", json.dumps({"pre": {
        "months_since_first_use": g(0, "Control: no new method (P26); 0 by rule."),
        "series_position": g(1, "Control: no new method; ordinary attack (P26).")}}))


# ---------------------------------------------------------------- Festubert
A = "festubert15-0515"
w(f"sources/{A}/names.txt", """
PLACE: Festubert
PLACE: La Quinque Rue
PLACE: La Tourelle
PLACE: Rue du Bois
PLACE: Chocolat Menier Corner
PLACE: Port Arthur
PLACE: La Bassee | La Bassée
PLACE: Ferme du Bois
PLACE: Croix Barbee
PLACE: Aubers ridge
PLACE: Rue d'Ouvert
PLACE: Rue du Marais
PLACE: Violaines
PLACE: Beau Puits
PLACE: Chapelle St. Roch
ARMY: First Army
ARMY: Sixth Army
CORPS: I. Corps
CORPS: Indian Corps
CORPS: VII. Corps
DIVISION: 2nd Division
DIVISION: 7th Division
DIVISION: Meerut Division
DIVISION: Lahore Division
DIVISION: 47th Division
DIVISION: 13th Division
BRIGADE: 4th (Guards) Brigade | 4th Brigade
BRIGADE: 5th Brigade
BRIGADE: 6th Brigade
BRIGADE: Garhwal Brigade
BRIGADE: Sirhind Brigade
BRIGADE: Bareilly Brigade
BRIGADE: Jullundur Brigade
UNIT: 55th Regiment
UNIT: 1/7th King's
UNIT: 1/Royal Berkshire
UNIT: 1/K.R.R.C.
UNIT: 2/Royal Inniskilling Fusiliers | Inniskilling Fusilier
UNIT: 2/Worcestershire
UNIT: 2/Leicestershire
UNIT: 39th Garhwal Rifles
UNIT: 2/Oxfordshire
UNIT: No. 1 Group H.A.R.
PERSON: Haig
PERSON: Horne
PERSON: Fanshawe
PERSON: Chichester
PERSON: Anderson
PERSON: Blackader
PERSON: Southey
PERSON: Sir John French
""")
w(f"sources/{A}/pre/01-plan.md", """
source_id: boh-ii-p50-51
The general idea for the infantry assault was similar to that of the 9th May, though on a less ambitious scale. [...] whereas on that day the first common objective of the two attacks had been Aubers ridge, entailing an advance of 3,000 yards, it was now to be the line of La Quinque Rue, the road from Festubert to La Tourelle, roughly 1,000 yards ahead.

Major-General H. S. Horne, commanding the 2nd Division, proposed to carry out the assault by night, over the ground now so well known, in order to gain a footing in the first two lines of German trenches before dawn. [...]

The offensive was therefore to open with an assault under cover of darkness by two brigades of the 2nd Division, the left supported by a brigade of the Meerut Division, on a total frontage of 1,600 yards between Chocolat Menier Corner and Port Arthur, with the object of carrying the German front and support trenches. [...]

A short and intense bombardment, followed by a breakthrough and an advance with unlimited objectives was thus abandoned, and replaced by the slow and deliberate [methods with limited objectives favoured by the French].
""")
w(f"sources/{A}/pre/02-bombardment.md", """
source_id: boh-ii-p52-55
The bombardment of the German defences on a frontage of 5,000 yards [...] was to begin on the morning of the 13th May, and be continued without cessation throughout the 13th and 14th. [...] a total of 433 guns and howitzers on the front of attack and co-operating on the flanks. [...] For the first time wire-cutting may be described as deliberate : every round fired on the first two days was observed, and the wire on the I. Corps front was effectively cut. [...] The bombardment of 36 hours originally intended was thus prolonged over a period of 60 hours.

The deliberateness of the artillery preparation [...] had necessarily discounted the factor of surprise. Nevertheless, it was hoped to obtain some of the advantages of an unexpected attack by misleading the enemy as to the hour of the assault. For this purpose feints were made during the 14th and 15th.
""")
w(f"sources/{A}/pre/03-forces.md", """
source_id: boh-ii-p49-56
The total strength of the three brigades detailed for the first assault in this first British night attack of the war was about 10,000 infantry.

[Footnote:] They were faced by the 55th Regiment which had two battalions in the front and support trenches, and the remaining battalion in reserve, making 2,200 men in all, with a large number of machine guns.

[Footnote:] The disposition of the German VII. Corps had not appreciably altered since the 9th May [...]. Each of these infantry regiments held its sector of front and support trenches with two battalions, the remaining battalion being in rest billets, two to three miles behind. The only other troops in this area were those in VII. Corps reserve. [...] The German Sixth Army had now no reserves opposite the British front.
""")
w(f"sources/{A}-d02/pre/01.md", """
source_id: boh-ii-p56
This row is an attacking division's sector: the 2nd Division.

The assault of the 2nd Division (Major-General H. S. Horne), on a similar frontage, 1,300 yards, to that of the 1st Division on the 9th May, was to be carried out by the 6th (Br.-General R. Fanshawe) and 5th (Br.-General A. A. Chichester) Brigades, with the 4th (Guards) Brigade in support. [...] Each front line battalion had 3 platoons of its supporting battalion as a carrying party.
""")
w(f"sources/{A}-d02/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the German front trench was three hundred yards from the British front breastwork. La Quinque Rue, the objective, was roughly 1,000 yards ahead.
""")
w(f"sources/{A}-dme/pre/01.md", """
source_id: boh-ii-p50-56
This row is an attacking division's sector: the Meerut Division.

The Meerut Division (Lieut.-General Sir C. A. Anderson) was to assist by a simultaneous attack on a frontage of 400 yards on the immediate left of the 5th Brigade, the Garhwal Brigade (Br.-General C. G. Blackader) in front line, the Sirhind Brigade in support, and the Bareilly Brigade (Br.-General W. M. Southey) at Croix Barbee in reserve. [...] the Meerut Division was to advance and build up as rapidly as possible a left defensive flank along the line of the Port Arthur -- La Bassee road.
""")
w(f"sources/{A}-dme/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the German front trench was three hundred yards from the British front breastwork.
""")
w(f"sources/{A}-d02/outcome/01.md", """
source_id: boh-ii-p56-57
The attack of the 6th Brigade on the right was entirely successful. Advancing in silence at a walk with bayonets fixed, the leading half companies almost reached the enemy breastwork before a shot was fired, and secured it without serious opposition [...]. Soon afterwards the pre-arranged signal [...] indicated to brigade headquarters that the supporting companies had passed through and reached the German support trench. There these companies halted and consolidated, to be ready at daybreak to continue the attack.

Unfortunately the 5th Brigade and the Garhwal Brigade had no chance of surprise. [...] When the assaulting battalions of the 5th and Garhwal Brigades rose to advance, this fire raked them from flank to flank. [...] Only the right half of the Inniskilling Fusilier attack, that nearest the 6th Brigade, was able to reach the German front trench. [...] An attempt to bomb up the German trenches northwards was made ; but the enemy rapidly improvised a trench block on this side and the attempt was of no avail.

[At dawn] the enemy with three hours in which to reorganize, had developed a new position by the conversion of communication trenches opposite the successful battalions of the 6th Brigade. [...] Thus the dawn attack of the 2nd and Meerut Divisions [...] failed to develop and the situation of the two divisions remained unchanged.
""")
w(f"sources/{A}-d02/outcome/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the German front trench was three hundred yards from the British front breastwork; the support trench lay behind it.
""")
w(f"sources/{A}-dme/outcome/01.md", """
source_id: boh-ii-p57
When the assaulting battalions of the 5th and Garhwal Brigades rose to advance, this fire raked them from flank to flank. In a moment too No Man's Land was illuminated by the enemy who used a searchlight in addition to light-ball grenades and flares [...]. The shell fire broke some of the bridges over the dyke and prevented the immediate advance of the supporting lines.

In the Garhwal Brigade, which was back at its starting point, two fresh battalions [...] were put in, but the leading lines at once lost so heavily that the remainder were held back. [...] the situation of the two divisions remained unchanged.
""")
w(f"sources/{A}-dme/outcome/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the German front trench was three hundred yards from the British front breastwork.
""")
control(A, f"{A}-d02", "d02", "Festubert 15 May, 2nd Division", "1915-05-15", "festubert-1915", "artois15-0509-d01")
control(A, f"{A}-dme", "dme", "Festubert 15 May, Meerut Division", "1915-05-15", "festubert-1915", "artois15-0509-dme")
gold_control(A)

# ---------------------------------------------------------------- Givenchy
B = "givenchy15-0615"
w(f"sources/{B}/names.txt", """
PLACE: Givenchy
PLACE: Violaines
PLACE: Chapelle St. Roch
PLACE: Rue d'Ouvert
PLACE: Duck's Bill
PLACE: Haisnes
PLACE: La Bassee | La Bassée
ARMY: First Army
CORPS: IV. Corps
DIVISION: 7th Division
DIVISION: 51st Division
DIVISION: Canadian Division
BRIGADE: 20th Brigade
BRIGADE: 21st Brigade
BRIGADE: 152nd Brigade
BRIGADE: 154th Brigade
BRIGADE: 1st Canadian Brigade
BRIGADE: 2nd Canadian Brigade
BRIGADE: 3rd Canadian Brigade
UNIT: 2/Green Howards
UNIT: 2/Wiltshire
UNIT: 1/6th Scottish Rifles | Scottish Rifles
UNIT: 1/4th Loyal North Lancashire
UNIT: 1/Grenadier Guards
UNIT: 1st Canadian Battalion (Western Ontario Regiment) | 1st Canadian Battalion
UNIT: 1/5th Seaforth Highlanders
UNIT: 176th Tunnelling Company R.E.
UNIT: Regt. No. 134 | Regiment No. 134
PERSON: Rawlinson
PERSON: Watts
PERSON: Hibbert
PERSON: Birch
""")
w(f"sources/{B}/pre/01-plan.md", """
source_id: boh-ii-p92-94
[The First Army planned] an attack against the line Chapelle St. Roch -- Rue d'Ouvert, involving an advance of a quarter of a mile [...]. The amount of heavy ammunition available at this time permitted only of an assault -- and that on a very narrow front -- by the IV. Corps [...].

The IV. Corps operation was to be carried out by the 7th and 51st Divisions, the Canadian Division forming a defensive flank on the right as the advance proceeded.

The assault was preceded by 48 hours' slow bombardment for destruction of trenches and wire cutting [...] followed by twelve hours' heavy fire. [...] At the end of the bombardment, after a mine at the Duck's Bill [...] had been fired at 5.58 P.M., the infantry went forward.

[Footnote:] The 1/6th Scottish Rifles had been sent to France in March [...]. The rest of the 51st Division was in battle for the first time.
[Footnote:] The 3rd Canadian Brigade was in divisional reserve, the 2nd in corps reserve.
[Footnote:] According to "Regt. No. 134", the position attacked was held by II. and III. Battalions [...] there being four companies of the II. in the front line. I. Battalion had the next sector south.
""")
w(f"sources/{B}-d07/pre/01.md", """
source_id: boh-ii-p94
This row is an attacking division's sector: the 7th Division.

The assault of the 7th Division was entrusted to the 21st Brigade (Br.-General H. E. Watts), led by the 2/Green Howards and 2/Wiltshire [...]. The 1/Grenadier Guards (20th Brigade) connected the two attacks [...].
""")
w(f"sources/{B}-d51/pre/01.md", """
source_id: boh-ii-p94
This row is an attacking division's sector: the 51st Division.

[The assault] of the 51st Division [was entrusted] to the 154th Brigade (Br.-General G. L. Hibbert) the 1/6th Scottish Rifles and 1/4th Loyal North Lancashire leading. [...] a company of the 1/5th Seaforth Highlanders (152nd Brigade) attempted a flank attack from the left.
""")
for s in ("d07", "d51"):
    w(f"sources/{B}-{s}/pre/02-geography.md", """
source_id: geo
Geography (distances as stated in the source): the objective, the line Chapelle St. Roch -- Rue d'Ouvert, involved an advance of a quarter of a mile.
""")
OUT_B = """
source_id: boh-ii-p94-95
The attack did not come as a surprise to the enemy [...]. The attacks were made with great dash and gallantry, but no covering fire was arranged for and directly they were launched a thick row of rifles appeared over the German parapet. [...] In spite of the heavy fire, and severe losses owing to little of the wire having been cut, the German trenches were entered at a number of places by both brigades, and some progress was made even beyond the front line ; but the strong points were not captured and in the support trenches the German resistance stiffened. [...] the main cause was the German cross-fire in No Man's Land. This made it well-nigh impossible, even after dusk, to send reinforcements or stores to the companies which had entered the German defences, and these were therefore left stranded. [...] they were gradually driven back, and by 3 a.m. only the 1/6th Scottish Rifles and a company of the 1/6th Seaforth Highlanders [...] were in possession of the ground originally won. At 4 a.m. these troops were also compelled to retire.
"""
for s in ("d07", "d51"):
    w(f"sources/{B}-{s}/outcome/01.md", OUT_B)
control(B, f"{B}-d07", "d07", "Givenchy 15 June, 7th Division", "1915-06-15", "givenchy-1915", "artois15-0509-d08")
control(B, f"{B}-d51", "d51", "Givenchy 15 June, 51st Division", "1915-06-15", "givenchy-1915", "artois15-0509-d08")
gold_control(B)
print("written")
