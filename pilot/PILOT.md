# Pilot on real attacks: cases and rules (decided 2026-11-16)

Purpose: find out what breaks when the pipeline meets real text, and what one
case costs. **Not** to estimate anything: 10 attacks in 5 campaigns cannot
support a fit, and no window from the pilot is to be reported.

The case notes below were written from memory to choose the set. They are
**not data**. Every value that enters the case base comes from the sources
through the coding jobs or from a human-entered gold file.

## The ten attacks

Campaign ids group attacks for cross-validation. "Rows" is the planned sector
split; drop a split if the source does not describe the sectors separately.

| id | Attack | Date | Attacker | Kind | Campaign | Rows | Why it is in |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `ypres15-0422` | Gravenstafel Ridge | 22 Apr 1915 | German | novel | `ypres-1915` | `french` (gassed front), `canadian` (flank) | First use; line broke; not exploited |
| `ypres15-0424` | St Julien | 24 Apr 1915 | German | novel | `ypres-1915` | two Canadian brigade fronts | Two days later, improvised protection |
| `ypres15-0501` | Hill 60 | 1 May 1915 | German | novel | `ypres-1915` | 1 | Gas attack that the defenders held |
| `ypres15-0508` | Frezenberg Ridge | 8 May 1915 | German | control | `ypres-1915` | 2 if described | Same attacker, defender and ground, no gas cloud. Checked 2026-11-16 (user's research): no cylinder release on 8 May; the assault followed a conventional bombardment. One forum account mentions local gas shelling on the 83rd Brigade; check the official history per sector and note any gas shells in the passages |
| `ypres15-0524` | Bellewaarde Ridge | 24 May 1915 | German | novel | `ypres-1915` | north, south | A month in; respirators issued; small gain |
| `nchap15-0310` | Neuve Chapelle | 10 Mar 1915 | British | control | `neuve-chapelle-1915` | 1 | Pre-gas baseline. Caveat: its short surprise bombardment may itself count as `barrage`; code from the text and see what the coder says |
| `artois15-0509` | Aubers Ridge | 9 May 1915 | British | control | `artois-1915` | north, south | Ordinary attack that failed outright |
| `loos15-0925` | Loos | 25 Sep 1915 | British | novel | `loos-1915` | south, centre, north | British first use; gas worked in the south and blew back in the north: the cleanest sector contrast available |
| `loos15-1013` | Hohenzollern Redoubt | 13 Oct 1915 | British | novel | `loos-1915` | 1 | Repeat use three weeks later; failed |
| `hulluch16-0427` | Hulluch | 27 Apr 1916 | German | novel | `hulluch-1916` | 1 (29 Apr as a second attack if the source supports it) | A year in, defenders equipped and trained |

Held in reserve: Hill 60 on 5 May 1915; Festubert (May 1915, control);
Wulverghem (30 Apr 1916). Excluded for now: Bolimów (Jan 1915), sources too
thin; the 1918 American cases, a different war of movement.

Sources: British official history 1915 vols I-II and 1916 vol I for all ten;
the Canadian official history as a second, independent account of
`ypres15-0422` and `ypres15-0424`. See SOURCES.md.

## Rules for real sources

**P1. Date-dependent fields are entered by a person, not coded.** Dates are
masked, so a coder cannot know `months_since_first_use` or `series_position`.
They go in `data/gold/<attack_id>.json` (coder kind `human`), computed from the
timeline. The clock for cloud gas starts on 22 Apr 1915 for both sides: the
method was public knowledge within days. Whether *this defender* had met it is
`defender_experience`, which the coder reads from the text. The AI still codes
both fields; the pilot compares its answer with the gold value.

**P2. "End of the attack" is nightfall on the day the assault began**, per
sector. Ground lost to a counter-attack before then does not count; ground
lost later does. Where a source only gives a multi-day result, code it and
set confidence at or below 0.3.

**P3. Trim hindsight out of "before" passages.** Official histories narrate
with the ending in view. A `pre` passage keeps only sentences about what was
true or known before the assault; cut any clause that reveals the result,
with `[...]` marking the cut. Do not paraphrase: quotes are checked character
for character.

**P4.** Superseded; see "Decisions after the Loos run" below.

**P5. Two accounts of one attack are coded as two independent codings**, never
merged into one passage set. Their agreement is a pilot measurement.

**P6. Fix OCR against the page image before saving a passage**, and make
`source_id` carry volume and page (`boh-1915-1-p176`). An uncorrected passage
makes every quote check fail for the wrong reason.

**P7. `kind` follows the attacker's method, not the result.** A gas attack
that failed is `novel`. An attack with a release but no infantry assault is
still coded, with depth 0.

## Decisions after the Loos run (2026-11-16)

These replace P4 and add P8-P12. Evidence: `out/pilot-loos.md`.

**P4 (revised). A sector row is one assaulting division.** The official
histories narrate by division and give each one's frontage, task and
opponent. Rows are fixed from the order of battle and the orders, **never
from how the day went**: grouping "where the gas worked" against "where it
failed" selects on the outcome. Loos becomes six rows (47th, 15th, 1st, 7th,
9th, 2nd). No cap of three. A division with a flank task and one with a
break-through task are different rows by construction, which removes the
mixed-objective problem.

**P8. Warning, countermeasures and defender experience may differ by
sector.** They join `LOCAL_FIELDS`. Every local field is optional in a sector
coding: the coder returns it only when the sector's passages say something
specific to that sector, otherwise null and the row inherits the attack-level
value (logged in `local_fallback`). Reason: these are the model's main
inputs, and contrast between sectors of one attack (same date, same method)
is the cleanest evidence there is. Known risk: historians mention a sector's
unreadiness mostly where the attack succeeded. The pilot reports how often
sector values differ from the attack value, split by outcome.

**P9. Force ratio is counted, not estimated.** Attacker battalions in the
division's assault divided by defender battalions of the regiments holding
its front (all their battalions, front, support and rest). Conventions go in
the prompt: British division 12 battalions, brigade 4; German regiment 3.
The coder quotes the sentence naming the formations. For this to work the
masking must keep the echelon: `names.txt` uses kinds ARMY, CORPS, DIVISION,
BRIGADE, REGIMENT, BATTALION, so tokens read DIVISION_2, REGIMENT_1.

**P10. Distances come from the text, then from a map, never from a guess.**
Each item carries a short geography passage with the distances the source
states (front to second position, front to the named objective). The coder
converts place names to kilometres through that passage and quotes it. Where
the text gives no usable distance (positions known only by trench name), the
coder returns its nearest reading at confidence 0.3 or below, and the row is
listed for a person to measure on a map and enter as gold. The pilot counts
those rows; that count is the price of the depth outcome.

**P11. Extraction and coding are separate sessions.** The session that finds
and trims passages has read the outcomes, so it never codes. Coding is done
by a fresh context that sees only the job files. The 45-minute effort
threshold applies to a person's review time per row, not to reading the
source.

**P12. Delivery is recorded, not modelled.** Whether the method physically
reached the defender (wind, blow-back, discharge cancelled) decided several
Loos sectors and is not one of the twelve features. For each row a person
notes `delivery` 0-3 (0 not delivered, 3 as intended) in
`pilot/annotations.json`. It stays out of the case schema and out of every
model during the pilot. The pilot reports how often delivery failed; adding
it to the model is a scope decision for the user afterwards.

## What the pilot measures

| Measure | How | Worry if |
| --- | --- | --- |
| Effort | minutes of human work per row (finding, trimming, OCR fixes) | over ~45 min: scaling to 100+ rows is not realistic by hand |
| Codability | share of fields with confidence at or below 0.3 | any field over 40%: redefine it or drop it |
| Rejections | quote-check failures at ingest | over 10% after P6 |
| Agreement | v1 against v1b, and British against Canadian account | weighted kappa under 0.6 on a field |
| Leakage | masked `pre` passages given to a fresh coder asked to name the battle and guess the result | named in more than a third of cases: masking alone is not enough |
| Sector support | planned splits the sources actually support | fewer than half |
| Clock fields | AI value against gold for the P1 fields | (expected to fail; confirms P1) |

The report goes to `out/pilot.md` and an artifact. It ends with a go / change
/ stop recommendation on scaling up, which is a decision for the user.

## Decisions after Loos v2 (2026-11-16)

**P13. A defending unit shared between divisions is shown from the source.** The extractor adds
to each division's geography passage the history's own sentence(s) naming every division that
the defending regiment faced (for example "The 22nd Reserve Regiment faced the 47th Division,
the 157th Regiment, the 15th and 1st Divisions"). No paraphrase: if the history says it in two
places, quote both. The coder then splits the regiment evenly (P9). If the history never says
who else the regiment faced, the regiment is counted whole and the confidence is 0.5 or less.

**P14. "Warning" means warning of the method.** It is how far the defender knew that this
method would be used here. Knowing that some attack was coming is not warning of the method.
For a matched ordinary attack (method none) warning is 0. Warning of the attack as such is
recorded 0-3 per row in pilot/annotations.json as `attack_warning`, like delivery (P12), so
the pilot can show whether it deserves a field. It is not in the schema.

**P15. Three clocks, three meanings.**
- A **campaign** is a named offensive as the official histories name it (Second Ypres, Loos,
  the Somme). Where the histories give no name, it is one theatre in one year.
- `series_position` counts the **attacker's** uses of the method within that campaign: 1 for
  the first, 2 for the second. Uses by the other side, or in earlier campaigns, do not count.
- `months_since_first_use` is the war-wide clock: months since anyone first used the method.
- `defender_experience` is this defender's own exposure to it.
So Loos is series position 1, at 5.1 months, against defenders with experience 0. Both date
fields stay human gold (P1).

## Rules settled 2026-11-16 (second round, approved by the user)

**P16. Row basis.** A row is a stretch of front fixed before the attack. Where the source gives
the attacker's orders (P4), rows are the assaulting divisions (`row_basis: attacker`). Where the
source describes the attack from the defender's side, rows are the defending formations holding
the assaulted front at zero hour (`row_basis: defender`): divisions, or brigades where a single
division held the whole assaulted front. A sector the attacker did not assault with infantry on
day 1 is not a row, even if it was shelled or gassed in passing. `row_basis` is a required field
in `data/meta`. The attacker's strength opposite each defending formation is quoted from the
history (end-of-chapter notes included) in that row's pre passage, as in P13.
Effect: ypres15-0422 rows are the French 45th and 87th Divisions; the Canadian flank is dropped.

**P17. Same-day neighbour without the method.** A division that assaults on the same day beside
a novel-method attack, but without the method itself, is a control row under its own attack_id
with its own pre passages, `kind: control`, and `neighbour_of: <attack_id>` in meta. Analyses must
be able to exclude neighbour controls. Smoke alone is not a method.
Effect: 12th Division, 13 Oct 1915 = `loos15-1013q-d12`, neighbour_of `loos15-1013`.

**P18. Unstated values stay missing.** If the pilot source does not give a number, it is missing
and is counted in the PL5 coverage figure. It may be filled only by human gold that cites a
second source by name and page. Never from memory, never by inference from the outcome.

**P19. What counts as a method.** A method is something (a) on the schema's method list and
(b) that the source itself presents as a departure from earlier practice, adopted to gain an
advantage. A repeat of it is a later use in the same method's clock, not a control. Mines,
smoke, and ordinary preparatory bombardment are not methods. A control is an attack in which
the source describes no such departure.
Effect: Neuve Chapelle (`nchap15-0310`) is kind novel, method barrage, months 0, series 1.
Aubers (`artois15-0509`) is kind novel, method barrage, months 2.0 (10 Mar to 9 May 1915),
series 1 within artois-1915 (P15). Remaining pilot controls: Frezenberg, 12th Division 13 Oct.
The full case base will need more controls (note for D-DATA).

**P20. Null beats a guess.** A coder returns null, with a one-line `missing_reason`, for any
numeric field the passages give no basis for. No quote is required for a null. Assemble also
treats any numeric value with confidence below 0.2 as missing. A sector-local null inherits the
whole-attack value (P8); a missing whole-attack value makes the row `incomplete`: kept out of
the model, counted in coverage. Categorical fields still always get a value.

## Rules P21-P25 (2026-11-18, drafted on Opus, approved by the user 2026-11-18)

The user cannot use Fable, so these were drafted on Opus from the evidence in HANDOFF.md
"For Fable". Each says what it changes and why.

**P21. Missing values: complete cases first, imputation only as a check.** P18 and P20 stand:
cases keep missing values missing, and an incomplete row stays out of the primary PL5 fit.
PL5 adds one sensitivity fit: rows missing at most two pre fields (never an outcome) get those
fields imputed in the model input only (median of earlier cases, invariant 4), marked, and the
window is reported with and without them. If the two windows differ by more than the bootstrap
interval, the result is reported as data-limited.
Why: the model uses every pre field (embed.feature_matrix), and strict P20 drops 4 of the 5
Ypres gas attacks, the core of the series. Imputing into the data would break P18; imputing
only in a labelled check keeps the data honest and still shows what the missing rows would do.

**P22. Map values: text first, map fills gaps under conditions.** Coded text values stay.
A map value enters as human gold (P10, citing "BOH <vol> Sketch <n>") only where the coded
value is missing or is an inherited whole-attack value standing in for a row, and only if:
the depth rays cover at least 60% of the row (cover >= 0.6), and the later line is dated
within one day of the attack. Otherwise the map value goes to the range only. Definitions:
  a. Depth is measured from the row's own start line (as the map does). Existing codings are
     not re-coded; the 0.2-0.4 km No Man's Land difference is a stated bias.
  b. Depth is the mean over the row's frontage; the furthest point is the range's upper end.
  c. Width is the row's formation frontage, not the gas-release front. An inherited
     whole-attack width (ypres15-0524: 7.24 km on all three rows) is not a row value.
  d. Ordered depth is the objective set for that day's assault (first objective), not the
     final exploitation aim. Aubers d01/dme (9.66, the canal) and Loos "3.22+" are re-checked.
  e. A later line dated days after the attack gives an upper bound only (range), never a value.
  f. A gap of 0.5 km or more between map and text is flagged in the coverage report, not
     overwritten.
Why: text yardages are the more precise measure where they exist (Loos widths), but the map
is the only source for several depths and widths, and P10 already provides for map gold.

**P23. Minimums and ranges.** A value the source gives only as a minimum ("3.22+") is coded as
that number with range [n, null]. A range is kept as coded (value inside it). The primary fit
uses the value; the PL5 sensitivity run also refits with range ends where they exist.
Why: using the bound is conservative and keeps the row; the sensitivity run shows whether it matters.

**P24. Corps named, divisions not.** If the source names only an attacking corps opposite a
row, count it as two divisions (German corps of 1915: 2 divisions; 24 battalions under P9),
confidence at most 0.4, and quote the sentence naming the corps. If the source names the
divisions anywhere in the same history (end notes included), count those instead.
Why: rows at Ypres inherit force ratio from the attack because only a corps is named; two
divisions per corps is the 1915 German norm, and the cap keeps it from looking like a count.

**P25. 13 October.** Add the BOH 1915 vol II p376 note (German divisions on the front: 117th to
the Quarries inclusive, 14th north of it) as a pre passage and re-code the 13 Oct pre job blind
(same source, so P18 allows it; needs the user's OK for the coding run). The rows go ahead
without a map: the plate cannot be read at the scan's resolution.

## Decision after PL5 (2026-11-18)

The user chose CHANGE, as drafted in out/pilot.html: no scale-up; a second
pilot with controls, more campaigns, casualty ratio dropped, effort tooling
and a second coding. Rules P26-P31 below were drafted on Opus and approved by the user
("Approve all", 2026-11-18).

- P26 Controls. Code conventional attacks from the volumes already on disk
  (BOH 1915 I-II, 1916 I) as kind=control, method none, matched_to the
  nearest novel attack by the same army within 90 days. Same-day neighbours
  of a novel sector stay P17 rows. Candidates: Festubert 15 May 1915,
  Givenchy 15 Jun, Bellewaarde 16 Jun, Hooge 9 Aug 1915, 1 July 1916
  sectors beside the Carnoy flame projector.
- P27 Flame as a new campaign, from disk: Hooge 30 Jul 1915 (first use on
  the British) and the 1916 I uses (index: flame projectors pp. 78, 233,
  244, 329). Mines are not a new method in 1915 and are not added.
- P28 Casualty ratio is no longer coded. The model never used it
  (w_casualty 0); old codings stay in cache but are ignored.
- P29 Objective depth and reserves in reach: a coder returns null with a
  reason when the text does not state them; the value then comes from a
  map plate (P22) or a hand-checked gold value. Low confidence is not
  counted as a codability failure for these two fields.
- P30 tools/find_passages.py: searches the on-disk OCR text by date window
  and place names, writes draft passage files for trimming. Effort is
  timed per row; target 45 min.
- P31 Second coding (v1b) of every row by a fresh worker, weighted kappa
  per field. Run only after the user says so.
- Pre-registered for pilot 2 (set before any fit): it passes if (a) the sim
  beats force ratio only by more than one SE in leave-campaigns-out CV, and
  (b) fixed and fitted erosion give windows within a factor of 2. If not,
  the recommendation is STOP for the window question.
- Not included: tanks (BOH 1916 II) and infiltration (1917-18 volumes) need
  downloads. Only on the user's say, text-only (OCR text, no PDF kept).

## Pilot 2 test set frozen (2026-11-28)

Frozen on the user's decision, before any pilot-2 fit. The pass test runs once on exactly these 18 rows (also in `data/frozen/pilot2.json`, with a hash of their assembled case files):

- `artois15-0509-d01`
- `artois15-0509-d08`
- `artois15-0509-dme`
- `festubert15-0515-d02`
- `festubert15-0515-dme`
- `loos15-0925-d01`
- `loos15-0925-d02`
- `loos15-0925-d07`
- `loos15-0925-d09`
- `loos15-0925-d15`
- `loos15-0925-d47`
- `loos15-1013-d01`
- `nchap15-0310-d08`
- `nchap15-0310-dme`
- `somme16-0701-d18`
- `somme16-0701q-d30`
- `ypres15-0422-f45`
- `ypres15-0422-f87`

Case-file hash: `c4ef575953128665`. Known limits accepted at freezing: 3 controls of 18; 6 campaigns, 7 rows from Loos.

## PL4 leak check, pilot 2 (2026-11-28): FAILS again

Re-run after the pilot-1 masking fixes (prompt critique/pl4-v2, one fresh worker per attack, 18 attacks,
53 items; result out/pl4-leak-v2.json). Battle named in 53 of 53 items and 18 of 18 attacks (median
confidence 0.80); all 18 frozen rows named. Held/broke guessed right in 17 of 18 rows with a coded outcome.
- Masking bug found: commanders' initials survive beside PERSON tokens ("H. E. PERSON_1", "Sir E. PERSON_1").
- The rest is not maskable: the features themselves (first liquid fire on the British, first British night
  attack, 35-minute bombardment, first cloud gas) and a model's general knowledge of these battles.
Reading: masking cannot make these passages blind for a capable model. Situation codings may carry
hindsight; the pass test reads them as they are, and this is reported as a limit, not fixed by re-coding.

## Pilot 2 pass test (2026-11-28): STOP

Run once on the 18 frozen rows (hash checked), tools/pass_test.py, rule fixed in that file before the run;
result out/pass-test.json. 6 campaigns, 5 CV folds, 3 controls, 15 novel.
- CV loss (lower is better): force ratio only 0.695 ±0.131; sim, erosion fixed 0.5: 0.673 ±0.236;
  sim, erosion fitted 0.576 ±0.170; base rate 0.718; logistic 0.775; nearest neighbours 0.851.
- (a) Paired gain over force ratio: fixed 0.037 (SE 0.177): fails. Fitted 0.156 (SE 0.083): holds.
- (b) Window: fixed 4.6 months, fitted 24.0 months (censored at the horizon), ratio 5.2: fails.
  Bootstrap (fixed) 10-90%: 0.1 to 13.6 months.
Verdict under the pre-registered rule: STOP for the window question on these sources.
The answer still turns on the countermeasure-erosion assumption, as in pilot 1. The fitted sim's CV gain
is a pointer, not a pass: it is one of two versions, on 5 folds, with leaked situation codings (PL4).
