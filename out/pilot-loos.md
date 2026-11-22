# Pilot step PL2: Loos, 25 Sep 1915, end to end (2026-11-16)

Source: British official history 1915 vol. II (archive.org DLI scan, OCR text
1.3 MB, about 95% clean). Chapters VIII-XIII and XIV (Results) used.

## Rows

| Row | Front km | Force ratio | Objective km | Depth km | Broke | Exploited |
| --- | --- | --- | --- | --- | --- | --- |
| south (47th, 15th Div) | 3.7 | 6.0 (conf .3) | 5.0 (conf .2) | 3.0 (2.0-3.5, conf .35) | yes | no |
| centre (1st, 7th, 9th Div) | 3.9 | 8.0 (conf .25) | 3.2 (conf .25) | 2.0 (1.0-3.2, conf .3) | yes | no |
| north (2nd Div) | 3.2 | 3.5 (conf .2) | 1.0 (conf .2) | 0.0 | no | no |

Shared (attack level): chemical; warning 1; countermeasures 2; defender
experience 1 (conf .3); force ratio 7.0; terrain open; reserves 1; months since
first use 5.1 and series position 1 from the gold timeline.

**Coding was not independent**: this session read the outcomes before coding
the "before" passages. Treat these values as a mechanics test. The v1b coding
by a fresh session is the real measurement.

## Measures

| Measure | Result | Threshold | Verdict |
| --- | --- | --- | --- |
| Effort | AI session: ~5 min wall clock to find and trim. A person reading ~120 pages: estimated 3-5 h for the attack, 1-1.5 h per row | 45 min/row | over |
| Codability | 9 of 30 values at conf <= 0.3. Sector force ratio 3/3 and sector objective depth 3/3 | 40% per field | fails for those two fields |
| Rejections | 0 of 3 jobs | 10% | pass (weak test: passages and quotes by one hand) |
| Clock fields | AI 4.0 months (conf .15) vs gold 5.1 | expected fail | confirms rule P1 |
| Sector support | 3 of 3 planned splits | half | pass |
| Agreement, leakage | not yet measured | | needs fresh sessions |

## Problems found

1. **Masking tokens restart in every passage.** PLACE_5 is Ypres in one
   passage and Loos in the next, within one item. Fix: one token map per item
   (code, Opus).
2. **Masking misses variants.** "15th and 1st Divisions", "the 47th",
   "I. Corps", "Second Ypres" (as "Second PLACE_5") got through, and
   nationalities plus "first British gas attack" plus "six divisions" identify
   Loos to anyone who knows the war. Expect the leak check to fail for famous
   attacks; masking reduces cues, it does not hide the battle.
3. **Warning and countermeasures differ by sector.** The north sector faced
   defenders who were "prepared to meet a gas attack" with masks that "were
   satisfactory"; the south did not. The schema codes these once per attack.
   Adding them to LOCAL_FIELDS is a schema change: design decision.
4. **Sector strength and objective distance are rarely stated.** Sources give
   frontages in yards but strengths per corps and objectives as place names
   ("to the canal"). Without a map, the coder guesses.
5. **Nightfall positions are trench names** ("Fosse Alley", "Little Willie").
   Depth needs a map; either a person enters depth as gold from a trench map,
   or accept low confidence.
6. **Mixed-role sectors.** Grouping a flank division with limited objectives
   (47th, 1,100 yd) and an assault division (15th, to the canal) makes one
   objective depth meaningless. Split by role, not by geography.

## Recommendation (user's decision)

Change, then go: fix (1) and part of (2) in code; decide (3)-(6) on Fable;
then run the other nine, including a fresh-session coding.

## v2 — six division rows, blind coding (2026-11-16)

Loos rebuilt as six rows (loos15-0925-d47, d15, d01, d07, d09, d02); v1 archived in pilot/loos-v1/.
Coded by fresh-context subagents (P11): 5 jobs accepted, 0 rejected.

| Div | Front km | Odds (bn) | Ordered km | Delivery | Depth at nightfall | Broke |
|---|---|---|---|---|---|---|
| 47th | 1.18 | 1.67 | 1.0 | 2 | 1.0 (0.9-1.1) | yes |
| 15th | 1.37 | 5.33 | 12.9 | 2 | 3.2 (2.0-3.4) map | yes |
| 1st | 1.27 | 5.33 | 12.9 | 1 | 3.5 (3.2-3.6) map | yes |
| 7th | 1.27 | 2.67 | 3.22+ map | 2 | 3.2 (3.0-3.5) map | yes |
| 9th | 1.37 | 2.67 | 3.22+ map | 3 | 1.0 (0.6-1.5) map | yes |
| 2nd | 3.19 | 2.0 | ? map | 0 | 0 | no |

Repeatability: two blind runs agreed on 13/15 sector numbers; the other 2 were null vs the attack value.
Masking flaw found by run 1: combined names ("20th and 22nd Brigades") masked to one token, so the 7th's
odds came out 1.33. Fixed (split entries, plurals, "Second Ypres"); run 1's pre and sector codings moved
to pilot/loos-v2-superseded/ because assemble pools repeat codings (median, lower of two).

Open before PL3:
- Item IDs in jobs name the battle (loos15-0925-*): make them opaque, mapped back at ingest.
- Shared defending regiment double-counted (11th Res vs 7th and 9th): geography passage or human gold.
- Definitions: warning = of the method or of any attack (runs gave 1 and 0); "campaign" for series_position.
- Map gold: depth for d47, d15, d01, d07, d09; ordered depth for d02, d07, d09.

## v3 — rules P13-P15 (2026-11-16)

Pre and sector re-coded blind under v3 prompts: 2 accepted, 0 rejected. v2 pre/sector codings in
pilot/loos-v2-superseded/. Shared-front footnotes added as passages (boh-ii-p225-226n, boh-ii-p192n).
- 7th and 9th odds 2.67 -> 5.33 (11th Reserve split between them, P13). Others unchanged.
- Whole-attack warning (of the method) 0; 2nd Division's sector warning 3 (conf 0.4). attack_warning in
  pilot/annotations.json: 2 for five rows, 3 for the 2nd.
- Width and ordered depth identical across all three blind runs.
- Whole-attack force ratio coded 7.14 from men (75,000 / 10,500); in battalions it would be 72/13 = 5.5.
Open: map gold (5 nightfall depths, 3 ordered depths). Loos is otherwise ready; next is PL3.
