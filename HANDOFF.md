# Handoff: implementation tasks

Read `ARCHITECTURE.md` first. The design decisions (D1-D8) and invariants are
settled; do not change them, the model equations, the loss definition, or the
schema fields without stopping to ask. Everything below is implementation
against existing interfaces.

## Current status

**T1-T11 are done** (22 tests: `tests/test_sim.py`, `tests/test_core.py`,
`tests/test_pipeline.py`, each runnable with `python <file>`).

| Task | Module | Notes |
| --- | --- | --- |
| T1 | `recovery.py`, `scope_study.py`, `bias_study.py` | Results in `out/`; decisions D9, D10 |
| T2 | `models_stat.py` | Logistic, kNN, force-ratio-only; uses `embed.feature_matrix` |
| T3 | `evaluate.py` | calibration, weighted kappa, numeric agreement, fame split, novelty AUC |
| T4 | `masking.py` | names from `names.txt`, dates by pattern |
| T5 | `sources.py`, `prompts/` | `code_pre` v1 and v1b, `code_outcome` v1 |
| T6 | `assemble.py` | gold wins; lower median / mode; `_disagreements.json` |
| T7 | `cli.py` | see README.md |
| T8 | `brief.py`, `casebase.py` | window (D10), both kappa_c fits (D9) |
| T9 | `sensitivity.py` | `out/sensitivity.md` |
| T10 | `window.bootstrap_window` | campaign bootstrap, `brief --bootstrap N` |
| T11 | `schema.py`, `sources.py`, `assemble.py`, `casebase.py`, `embed.py` | sector rows (user approved). `Case.attack_id`/`sector`; job kind `code_sector` for `LOCAL_FIELDS`; shared facts coded once per attack; brief drops the whole attack from its own fit and lists one analogue per attack |

**Open:** sensitivity finding to act on: `d_creep`, `d_break`, `v0`
and `t_close` move the window by up to 50% while barely changing CV loss,
so the data cannot catch a wrong value; they need sourced values before
real results are reported.

## Pilot on real attacks (current work)

Design: `pilot/PILOT.md` (cases, rules P1-P7, measures). Sources:
`pilot/SOURCES.md`. Tasks, in order; stop and ask if a rule does not fit what
the sources say, rather than bending it.

- **PL1. Get the texts.** Ask the user before downloading anything (file,
  source, size). Prefer reading the page text online over bulk downloads.
- **PL2. One attack first, end to end:** `loos15-0925` with its three sectors.
  Write `names.txt`, trimmed `pre` and `outcome` passages (P3, P4, P6),
  `data/meta`, and the gold file for the P1 fields. Run code_pre,
  code_sector, code_outcome, ingest, assemble. Time the human-style work.
  **Report to the user before doing the other nine.**
  **PL2 done 2026-11-16:** `out/pilot-loos.md`. Three rows assembled, 0
  rejections. Coding was by the pipeline session after reading outcomes (not
  independent). Six problems found; masking token map per item is a code fix,
  the other five need design decisions (Fable) before PL3.
  **Masking fixed:** one token map per item; `a | b` name variants share a
  token; dates masked before names. `jobs/pending/` now holds re-masked Loos
  code_pre and code_sector jobs, left for an independent fresh-session coding.
- **PL2b. Apply the post-Loos decisions (PILOT.md P4 revised, P8-P12), then
  redo Loos.** Approved schema change, nothing beyond it:
  1. `schema.LOCAL_FIELDS` gains `warning`, `countermeasures`,
     `defender_experience`. `SectorDraft` fields all optional (null =
     inherit). `assemble`: per-field inheritance, `local_fallback` lists the
     inherited fields per row. Ingest must accept a null field without a
     quote. Update tests.
  2. Prompts `code_pre/v2`, `code_sector/v2`, `code_outcome/v2`: P9
     battalion-count convention with the table; sector coder returns null
     when the passage says nothing specific to the sector; P10 distance rule;
     P2 nightfall. Keep v1 files.
  3. Move the three-sector Loos material (sources, meta, cases, the two
     queued pending jobs) to `pilot/loos-v1/`. Rebuild Loos as six division
     rows with echelon kinds in `names.txt` and a geography passage per item.
  4. Coding by a fresh context (P11). A subagent started cold fits; **ask the
     user before starting one.** Otherwise the user opens a new session and
     says "process the pending jobs, following WORKER.md".
  5. `pilot/annotations.json` with `delivery` per row (P12).
  6. Update `out/pilot-loos.md` and the Loos artifact; report to the user
     before PL3.
- **PL3. The other nine**, same way. Second coding with prompt `v1b` for all;
  Canadian-account coding for the two Ypres attacks (P5), as separate case
  folders `<id>--can` kept out of `data/cases` (compare only).
- **PL4. Leak check.** Give each masked `pre` passage set to a fresh worker
  with a prompt asking it to name the battle and guess whether the line broke.
  Use the existing `critique` job kind if its output schema fits; if it does
  not, stop and ask before adding a kind.
- **PL5. `out/pilot.md`** with the measures table from PILOT.md filled in, and
  an artifact for the user. No model fit, no window.

## Original task list (kept for reference)

## Tasks, in order

Each task ends with tests passing. Install pytest (`pip install -e .[dev]`) and
keep the `__main__` runners working too.

**T1. Recovery sweep (milestone 2). Do this first; its result decides scope.**
- `recovery.sweep(ns=(30, 60, 100, 200, 400), generators=VARIANTS, p_flips=(0.0, 0.15, 0.30), n_trials=30)`
  using `concurrent.futures.ProcessPoolExecutor`; one trial is about 5-8 s at N=100.
- Write `out/recovery.csv` (one row per cell) and `out/recovery.md` with the
  power curve as a table, plus a matplotlib PNG if matplotlib is installed.
- Also report selection by plain lowest CV loss next to the one-SE rule.
- Resumable: skip cells already in the CSV.
- Smoke result to reproduce (6 trials per cell, N=100, p_flip=0.15):
  null 6/6 correct, const 6/6 correct, decay 2/6 correct (4 picked const),
  lambda median 0.86 against a true 0.5.
- **Stop and report after T1.** If decay-vs-const stays under 80% at the N we
  can reach, that is a scope decision for the user, not something to tune away.

**T2. `models_stat.py`.** Same `fit/predict -> Pred` interface as `models.py`:
`LogisticModel` (standardised numeric + one-hot, L2, `LogisticRegression` for
broke and exploited, `Ridge` for log1p depth), `KNNModel` (k=5 on the same
matrix), `ForceRatioOnly`. Reuse `embed._matrix`; make it public as
`feature_matrix` rather than copying it. Guard single-class training folds
(fall back to the base rate for that target).

**T3. `evaluate.py` additions.** `calibration(pred_p, y, bins=5)`,
`cohen_kappa_by_field(coded_a, coded_b)` (weighted kappa for ordinals),
`by_fame(case_loss, fame)`, `novelty_auc(novelty, is_first_use)`. Use sklearn
where it exists.

**T4. `masking.py`.** `mask(text, names: list[str]) -> str`. Replace the
supplied proper names with stable tokens (`UNIT_1`, `PLACE_1`, `PERSON_1`),
plus years and day-month dates by regex (`DATE_1`...). Names come from a
per-case `sources/<case_id>/names.txt` written by a human; no NER. Keep
relative time phrases ("three weeks later") intact.

**T5. Source loading and job building.** `sources.py`: read
`sources/<case_id>/{pre,outcome}/*.md` (first line `source_id: <id>`) into
`Passage`s, masking `pre`. `cli.py jobs build --kind code_pre --batch 10`
groups cases into jobs via `JobStore.build`. Prompts live in
`prompts/<kind>/<version>.md`; write `code_pre/v1.md` and `code_outcome/v1.md`
with explicit anchors for every 0-3 scale (take the wording in the schema
comments as the starting point). A second framing `v1b` for repeat coding.

**T6. `assemble.py`.** Accepted outputs + human-entered `data/meta/<case_id>.json`
(name, date, campaign_id, series_id, kind, matched_to, fame, geometry) ->
`data/cases/<case_id>.json` validated as `Case`. Invariant 7: values whose
coder is `human` (the gold set in `data/gold/`) always win over model values.
When a case has several accepted codings, take the median for ordinals and
numbers, the mode for categoricals, and keep the disagreement count.

**T7. `cli.py`.** `nmac jobs build|status|ingest`, `nmac recover`,
`nmac eval` (all models through `grouped_cv`, table of loss, SE, fame split),
`nmac brief <case_id | scenario.json>`. argparse, no new dependencies.

**T8. `brief.py`.** Markdown one-pager: the query's features, top-5 analogues
with distances and what happened, novelty score and the no-good-analogue flag,
SimModel prediction with a replicate-based interval, decay half-life estimate,
and the fixed footer: "Historical analogy, not a forecast."

**T9. Sensitivity runs.** For each field of `sim.Fixed`, halve and double it,
refit on one synthetic dataset, and tabulate the change in lambda and CV loss.

## Status after the studies (read before T2)

- **T1 is done**, plus a scope study and a bias study. Results: `out/recovery.md`,
  `out/scope.md`, and ARCHITECTURE.md section 4.4 (decisions D9 and D10).
- **D9:** Stage 1 uses sector rows and fits with `kappa_c` fixed
  (`SimModel(kappa_c_fixed=...)`), reporting the free fit alongside.
- **D10:** briefs report the effective window (`window.effective_window`), never
  lambda or a half-life. This changes T8: replace "decay half-life estimate"
  with the window and its reference engagement.
- New task **T10:** interval for the window by campaign bootstrap (resample
  campaigns with replacement, refit, recompute the window; report the 10-90%
  range). About 200 refits, so run it in a process pool.
- New task **T11:** sector support in the real pipeline: `Case` rows per sector
  sharing an `attack_id`; pre-attack features coded once per attack and copied
  to its sectors. Ask before changing the schema.
- `SimModel` options `debias`, `w_casualty`, `fixed_params`, `n_polish` exist
  from the bias study. They were tested and are off by default; leave them off.

## Deferred (user request, not scheduled)

**D-DATA. Plan to find more data**, so Stage 2 is not power-limited and can add
complexity (more features, free parameters, model families). The user asked for
the plan to be written later and implemented later. Do not start it unprompted.
The T1 result that motivates it: decay is identified about 50% of the time at
100 cases and needs roughly 300-400 for 80%. Candidate sources to assess when
the time comes: other fronts and wars with repeated novel-method use, sector-by-
week splitting of coded campaigns, open structured data (Wikidata), digitised
war diaries, and the Dupuy/HERO databases if access can be arranged.

## House rules

- All randomness through an explicit `numpy.random.Generator` or seed.
- No CV call without `groups`. No retrieval without a date.
- No new modelling assumptions outside `links.py` and `sim.Fixed`.
- Do not call any AI API. AI work happens only through `jobs/` and `WORKER.md`.
- Windows paths: use `pathlib`, UTF-8 everywhere.

### Anonymous item ids (2026-11-16)
Jobs no longer carry case ids. Each item is `item-<10 hex>`, a salted hash; the salt
(`cache/item_salt.txt`) and the map (`cache/item_ids.json`) stay in cache/, which workers
never read. Ingest translates back, so `cache/accepted/` and assembly are keyed by case id
as before. `jobs build` now skips cases already accepted for the same kind and prompt
version (reported as `already_accepted`); to re-code one, move its accepted job out of
`cache/accepted/`. Do not delete `cache/item_ids.json` while jobs are pending.

## PL2c — implement P13-P15 (Opus)

1. Prompts v3. `code_pre/v3.md` and `code_sector/v3.md`: warning is warning of the **method**
   (P14), with the Loos-type example in neutral words ("the defender expected an attack but
   knew nothing of the method: 0"); method none gives 0. `code_pre/v3.md`: campaign and
   series_position as defined in P15. `code_sector/v3.md`: "the passages name every division
   the defending regiment faced; split it evenly between them".
2. Loos sources. Add the shared-front sentences (P13) to the geography passages of d07 and
   d09 (11th Reserve Regiment), and check d15, d01 and d47 already carry theirs. Quote only.
3. Add `attack_warning` 0-3 with a page reference for each Loos row in pilot/annotations.json.
4. Move Loos's accepted code_pre and code_sector jobs to pilot/loos-v2-superseded/, build v3
   jobs, and ask the user before starting a fresh-context coder (P11). Outcome codings stand.
5. Ingest, assemble, update out/pilot-loos.md and the Loos artifact. Then PL3.

## PL3 status and questions for Fable (2026-11-16)

Done on Opus: Aubers Ridge (`artois15-0509`: d01, dme, d08; control) and 13 Oct 1915
(`loos15-1013`: d01, d46). Jobs built (pre v3, sector v3, outcome v2); a blind coder is running.
Downloaded: BOH 1915 vol I (`pilot/raw/boh-1915-1/text.txt`), 1916 vol I (`pilot/raw/boh-1916-1/text.txt`).

Blocked, needs Fable before extraction continues:
1. **Rows when the Germans attack (P4).** P4 fixes one row per *assaulting* division from its
   orders. For the five Ypres attacks and Hulluch the attacker is German; the British history
   details the defending sectors (French 45th/87th Divisions, Canadian brigades, British brigades)
   and gives the German divisions only in end-of-chapter notes. Rows per German division are
   mostly uncodable; rows per defending sector match the source (the original PILOT.md split).
   Decide the row rule for attacker-side vs defender-side sources.
2. **Smoke-only division in a gas attack.** 13 Oct: the 12th Division attacked the Quarries with
   smoke and no gas. Left out for now. Row of its own (kind?), or excluded?
3. **Unstated defenders.** 13 Oct chapter never names the German units opposite; force ratio will
   be coded at confidence <= 0.3. Accept as missing, or person enters from other sources?

Not blocked: Neuve Chapelle (British attacker, P4 applies as written) can be extracted on Opus.

### Batch 1 coded (2026-11-16): 3 jobs accepted, 0 rejected
- 13 Oct (`loos15-1013-d01`, `-d46`) assembled. Both rows inherit whole-attack force_ratio 1.0, which the
  coder marked as a placeholder (confidence 0.05, no defenders named). Should not enter the model as data.
- Aubers (`artois15-0509-*`) **invalid**: the coder called the 40-minute bombardment method `barrage`
  (confidence 0.5, series 2 after Neuve Chapelle), so the control rule rejects all three rows.
4. **For Fable: is Aubers a control?** Short "hurricane" bombardment first used at Neuve Chapelle;
   coder treats it as a method in its second use. Options: gold method `none` (keep as control),
   or recode Aubers (and Neuve Chapelle) as kind `novel`, series `barrage`.
5. **For Fable: placeholders.** WORKER.md says always give a value, so coders fill unknown fields
   with low-confidence guesses (13 Oct: force_ratio 1.0 @0.05, width 3.0 @0.1). Set a confidence floor
   below which assemble treats a value as missing, or let coders return null?

## Fable decisions 2026-11-16: questions 1-5 above are settled as P16-P20 in pilot/PILOT.md

### PL3b task list (Opus)
1. **P20 in code.** Schema: numeric coded fields accept null + `missing_reason` (no quote check on
   nulls). Assemble: numeric confidence < 0.2 => missing; missing whole-attack numeric => `incomplete`.
   Tests for both. Prompts: code_pre v4, code_sector v4, code_outcome v3 (null allowed; P19 method
   definition goes into code_pre v4). WORKER.md: replace "always give a value".
   Do NOT re-code Loos: the floor covers existing codings. Check no Loos value changes on assemble.
2. **P16/P17 in code.** meta gains required `row_basis` (attacker|defender) and optional
   `neighbour_of`. Backfill `attacker` on all existing meta.
3. **P19.** Aubers meta: kind novel, series `barrage-1915`; gold months 2.0, series 1. Re-assemble;
   the three rows should now be valid. Annotate the d08 mine as not-a-method.
4. **P17.** Extract 12th Division 13 Oct as `loos15-1013q-d12` (BOH 1915 vol II ch XXI).
5. **Extract** (BOH 1915 vol I, source prefix `boh-i`): nchap15-0310 (novel, barrage, rows by
   assaulting division); ypres15-0422 (45th, 87th Divs); ypres15-0424; ypres15-0501;
   ypres15-0508 (control); ypres15-0524. Then hulluch16-0427 (1916 vol I, pick a non-year prefix
   and record it). All German attacks: `row_basis: defender`.
6. Build jobs, leak scan, ask the user before each blind coding run.
Back to Fable at PL5 (go / no-go), or earlier if a rule proves unworkable on a real attack.

### PL3b progress (2026-11-16, Opus)
- Done: P20 in code (nullable numerics + missing_reasons; floor 0.2 in assemble; report `below_floor`),
  `row_basis`/`neighbour_of` on Case and all meta, prompts code_pre v4 / code_sector v4 / code_outcome v3,
  WORKER.md. 10 + 7 + 8 tests pass. Loos unchanged except d02 ordered depth (1.0 @0.1 dropped; on the
  map-gold list anyway).
- Aubers recoded per P19: 3 rows now valid. 13 Oct d01/d46 now `incomplete` (no defenders), per P18.
- Extracted: `loos15-1013q-d12` (Quarries, neighbour control), `nchap15-0310` (d08, dme).
  Jobs built with scratchpad build_batch2.py (cases filter, so Loos/Aubers/13 Oct are not re-issued at v4).
  Leak scan clean after masking Estaires.
- Found: BOH 1915 vol II p376 note names the German divisions on the 13 Oct front (117th to the Quarries
  inclusive, 14th north of it). Same source, so P18 allows adding it as a 13 Oct pre passage and re-coding
  the 13 Oct pre job. Not done; ask the user.
- Next: Ypres x5 (row_basis defender for German attacks; sector pre passage must say the row is a
  defending formation), Hulluch 1916.

### PL3b batch 2 (2026-11-16)
- First batch-2 coder opened the unmasked outcome job before coding the masked ones. Its code_pre and
  code_sector results are set aside in pilot/batch2-not-blind/ (not ingested); its outcome result
  (Quarries, Neuve Chapelle x2) is ingested.
- Rule from now on: build masked jobs only; build outcome jobs (`build_batch2.py ROOT --outcome ...`)
  after the masked codings are ingested. jobs/pending never holds unmasked text during blind coding.
- code_pre v4 edited before any v4 coding was accepted: countermeasures and defender_experience are 0
  for method none (the coder had returned null, which would make every control incomplete).
- Extracted: ypres15-0422 (f45, f87; defender rows), ypres15-0424 (c2, c3; Canadian brigades).
  Masked NATION tokens (Canadian, Belgian, African, Algerian) and Turner.
- Pending: code_pre (4 items: Quarries, Neuve Chapelle, 22 Apr, 24 Apr), code_sector (6 items).
- Still to extract: Hill 60 (1 May), Frezenberg (8 May, control), Bellewaarde (24 May), Hulluch 1916.

## Map plan step 1: Loos end to end (2026-11-16, Opus)

Scan: archive.org in.ernet.dli.2015.210676 PDF (59.5 MB, user approved) in pilot/scans/boh-1915-2/.
Sketches are page-size plates in the scan (not omitted). Plate pages: s19=245, s20=283, s21=293,
s22=307, s23=315, s24=327, s25=335, s26=345, s27=363, s28=379, s29=383, s41=519 (13 Oct).

Code: src/nmac/geo.py (frontage, forward ray depths; tests/test_geo.py, 7 pass),
tools/plates.py (georef fit, snapped tracing), tools/register.py (plate-to-plate registration),
geo/work/loos15-0925.py (all judgements as data) -> geo/loos15-0925.geojson,
geo/candidates/loos15-0925.json, geo/work/loos15-0925-check.png.

Accuracy: s19 to OSM 7 villages, residuals 113-415 m (village point vs outline centre; display only).
s29 onto s19: 29 of 30 base-map patches, median 2.3 px (about 12 m). Depths compare lines registered
plate to plate, so they do not carry the 200-400 m absolute error.

| Row | Width map / coded | Depth map mean (min-max, cover) / coded | Ordered map / coded |
|---|---|---|---|
| d02 | 3.36 / 3.19 | 0.00 / 0 | 2.16 (railway, Canteleux) / ? |
| d09 | 1.31 / 1.37 | 0.66 (0-1.65, 1.0) / 1.0 | 8.5 canal (cover .16) / 3.22+ |
| d07 | 1.35 / 1.27 | 1.70 (1.56-1.90, .5) / 3.2 | 8.2 canal / 3.22+ |
| d01 | 1.61 / 1.27 | 1.01 (0.42-2.34, .63) / 3.5 | not measured |
| d15 | 2.09 / 1.37 | 2.94 (2.57-3.33, .72) / 3.2 | not measured |
| d47 | 0.92 / 1.18 | 1.50 (1.30-1.58, 1.0) / 1.0 | not measured |

Findings for Fable (not applied; candidates only):
- Depth definition: from the British start line (map) or from the German front line (text, e.g. 47th
  "1,100 yards")? No Man's Land is 0.2-0.4 km here, so the choice moves depth by that much.
- Mean or furthest: 1st Division is 1.0 mean but 2.3 max (1st Bde near the Lens road, 2nd Bde at
  Lone Tree). The coded 3.5 matches neither; 7th coded 3.2 vs map 1.7.
- Width: text yardages beat the map; map widths for 1st/15th/47th suggest the 1st/15th boundary
  point on s19 is placed too far north. Keep coded widths.
- Ordered depth to the Haute Deule canal is about 8.2-8.5 km for 7th and 9th, against coded "3.22+".
- Rays that miss a division's night line (cover < 1) lower confidence; forward parties (Pekin Trench,
  east of Hill 70) are left out by choice.

### Scans (2026-11-16)
Full scan PDFs deleted at the user's request to save space; only the map plates are kept, as lossless 400 dpi PNG:
- pilot/scans/boh-1915-1/plates/ : vol. I sketches A, B, 2-18 (index.json lists page and caption). Sketch 19 (Bellewaarde) is not in the scan.
- pilot/scans/boh-1915-2/plates/ : Loos s19-s29, s41; pages/pNNN.png = every map page of vol. II (Aubers etc., captions not yet read).
Re-download if ever needed: archive.org in.ernet.dli.2015.210675 (vol. I) and .210676 (vol. II). The user does not want further downloads (1916 vol. I for Hulluch is not to be fetched).

## Map plan step 3: Ypres series (2026-11-16)
Lines: geo/work/ypres15-series.py traces the six dated Allied lines of BOH 1915 vol. I Sketch B
(22 Apr, 23 Apr, 30 Apr, 4 May, 13 May, final) -> geo/ypres15-series.geojson, and cuts per-attack
rows -> geo/ypres15-MMDD.geojson + geo/candidates/ypres15-MMDD.json. Check image:
geo/work/ypres15-series-check.png. Georef: 15 villages, residuals 33-354 m. The fold-out was
squeezed unevenly in the scan (about 5.4 m/px N-S, 9.7 m/px E-W); the affine fit absorbs it.
Line identity is read from dash patterns + narrative; confidence 0.5-0.7. Sketch 19 (Bellewaarde)
is missing from the scan, so 24 May uses the 13 May line -> final line.
Defender rows: depth = ground lost, rays back toward Ypres, capped at 5 km (longer rays hit
the far side of the salient). New geo helpers: clip_between, clip_by_rays, max_km (tests: 8 pass).
Row bounds come from the source geography extracts (noted per row in the candidates).

Map vs coded (km), for Fable:
| row | width map/coded | lost map/coded | note |
| 0422-f87 | 4.28 / 5.37 | 3.10 / 1.61 | French sum 6.6 km vs "5 miles" (8.0): junction may sit too far west |
| 0422-f45 | 2.27 / 2.68 | 3.89 / 1.61 | coded 1.61 = 1 mile; map shows the fall-back to Mauser ridge |
| 0424-c3 | 3.44 / 0.91 | 2.13 / - | coded width = 1,000 yd gas front, map = brigade frontage; after-line is 30 Apr (includes 25-29 Apr) |
| 0424-c2 | 2.42 / 0.91 | 1.44 / 0.00 | as above |
| 0501-b15 | 0.58 / 0.40 | 0.10 / - | line unchanged on Sketch B |
| 0508-d28 | 5.81 / - | 1.03 / 0.37 | after-line 13 May includes 9-12 May |
| 0508-d27 | 0.97 / - | 0.44 / - | |
| 0524-d04 | 3.90 / 7.24 | 0.94 / - | all three rows coded with the whole 7.24 km gas front; map rows sum to 7.86 |
| 0524-d28 | 1.94 / 7.24 | 0.07 / - | |
| 0524-cav1 | 2.01 / 7.24 | 0.00 / - | |
Decisions for Fable: (1) width = gas front or formation frontage? (2) when the next dated line is days
later, is map depth an upper bound only? (3) whole-attack width falling back onto sector rows (24 May).
Pages: tools/mapview/build.py now reads properties.view from the geojson (title, keyframes, underlay,
notes); incomplete rows are shown from accepted codings, marked "not assembled".
Not yet done in step 3: Neuve Chapelle (vol. I s02-s07), Aubers and Loos 13 Oct (vol. II pages/), Hulluch (no map: no download).

## Map plan step 3: Neuve Chapelle, Aubers, Loos 13 Oct (2026-11-18)
- Neuve Chapelle (geo/work/nchap15-0310.py, plate s04 = vol. I Sketch 4): old British front line
  (dashed) -> nightfall line (large dots), one plate. Georef 4 points, residuals 60-103 m.
  | row | width map/coded | depth map/coded | note |
  | d08 | 2.21 / 0.73 | 0.67 / 0.91 | map row runs from Moated Grange (23rd + 25th Bdes); coded 0.73 looks like one brigade. Cover 0.55 |
  | dme | 0.73 / 0.55 | 0.36 / 0.91 | coded 0.91 = 1,000 yd; nightfall dots south of the village are ~0.36 km out. Cover 0.67 |
- Aubers Ridge (geo/work/artois15-0509.py, plate pages/p071r.png = vol. II Sketch 3, turned upright;
  the unrotated copy was deleted). Small-scale objectives sketch, ~10 m/px, schematic: Lorgies left
  out of the fit (1.3 km off); 10 villages, residuals 47-390 m. No end-of-day line drawn.
  Frontages NOT measured: attacks are arrows only, so each start line is the coded width laid on the
  traced front line, centred on the arrow (method "placed", confidence 0.3); map width left empty.
  Ordered depth to the first objective (the stretch each arrow points at): d08 2.59 (coded 2.73,
  "3,000 yd"), dme 3.05 and d01 3.00 (coded 9.66 = Haute Deule canal, the final objective).
  Decision for Fable: ordered depth = first objective or final objective?
- Loos 13 Oct: NOT traced. On p519 (= s41) at this scan resolution the night-position dots, the
  stippled battalion bars and the trench lines merge; which marks are start vs night cannot be read
  without guessing. Needs a decision (skip, or accept coded only); no better scan without a download.
- Hulluch: no map (no download).
Pages: Neuve Chapelle [private page; local copy in out/],
Aubers [private page; local copy in out/].

## For Fable (map plan step 4 done, 2026-11-18)

Read this section first. Everything Opus could do before the rule decisions is done. Nothing below is
applied to coded data: map values sit in geo/candidates/*.json only.

### What exists
- Combined page: out/nmac-map.html (tools/mapview/series.py + series.html). Tab "Series": the five
  Ypres 1915 attacks on Sketch B in date order, a gas-use counter (8 May = control, not counted),
  ground lost per attack map vs coded. Tab "Attack": picker over the per-attack pages
  (out/<attack>-map.html, tools/mapview/build.py). No effective-window figure anywhere (PL5).
- Map candidates: 8 attacks, 20 of 26 rows (geo/candidates/). Not drawn: loos15-1013 (d01, d46) and
  loos15-1013q-d12 (plate unreadable at scan resolution), hulluch16-0427 (d15, d16; no map, no download).
- Series result on the map (ground lost, width-weighted mean): 22 Apr 3.37 km, 24 Apr 1.85, 1 May 0.10,
  8 May (control) 0.94, 24 May 0.48. Coded means: 1.61, 0.00, 0.00, 0.18, none. The map and the coded
  values agree on the direction (the method wears off within a month) and disagree on size.

### Assemble report now (run on a scratch copy; data/cases not touched)
13 of 26 rows written: Aubers x3, Loos 25 Sep x6, Neuve Chapelle x2, Ypres 22 Apr x2.
13 incomplete (P20), whole-attack fields missing:
| rows | missing | can a map candidate fill it? |
| hulluch16-0427 d15, d16 | width, objective depth, series_position | no map |
| loos15-1013 d01 | force_ratio | no (P18: p376 German divisions, see decision 5) |
| loos15-1013 d46 | force_ratio, width | no |
| loos15-1013q d12 | width, reserves, objective depth | no |
| ypres15-0424 c2 | objective depth | no |
| ypres15-0424 c3 | objective depth, outcome depth | depth only (2.13, upper bound) |
| ypres15-0501 b15 | warning, force_ratio, reserves, objective depth | no |
| ypres15-0508 d27 / d28 | reserves, objective depth (+ width for d28) | d28 width only (5.81) |
| ypres15-0524 d04, d28, cav1 | reserves, objective depth, outcome depth | depth only (0.94, 0.07, 0.00) |
So map values alone complete no row. The binding gaps are attack-level objective depth and reserves for
the German (defender-basis) attacks: the British history rarely states the German objective.
Below the confidence floor: loos15-0925-d02 objective 1.0 @0.1; loos15-1013 force_ratio 1.0 @0.05 and
width 3.0 @0.1. _disagreements.json is empty.
**Bug for Opus after your decisions:** assemble never removes a case file. data/cases still holds
loos15-1013-d01.json and -d46.json from before P20, though assemble now marks both incomplete.
load_cases() would feed them to the model. Fix (clear stale rows, or write to a fresh dir) before PL5.

### Decisions, with evidence
1. **Incompleteness (P20).** Should one missing whole-attack value keep every row of that attack out?
   Evidence: table above; 7 attacks fall out entirely, including 4 of the 5 Ypres gas attacks, which are
   the core of the series. Options: keep strict; allow named fields (objective depth, reserves) to be
   missing for defender-basis rows and impute or drop the term in the model; or allow map values.
   Files: src/nmac/assemble.py, pilot/PILOT.md P18/P20.
2. **Map vs coded precedence.** When does a map value beat or fill a coded one? Evidence per attack in
   the "Map plan step 1/3" sections above and on each page. Sub-questions the maps raised:
   a. Depth from the British start line (map) or the German front line (text)? No Man's Land is
      0.2-0.4 km at Loos.
   b. Mean or furthest? Loos 1st Div map 1.0 mean / 2.3 max vs coded 3.5 (range 3.2-3.6).
   c. Width = gas front or formation frontage? Ypres 24 Apr coded 0.91 (1,000 yd gas front) vs map
      brigade frontages 3.44/2.42; 24 May all three rows coded with the whole 7.24 km front.
      Neuve Chapelle 8th Div map 2.21 vs coded 0.73 (one brigade?).
   d. Ordered depth = first or final objective? Aubers map to first objective 2.6-3.0 km; coded 9.66
      (Haute Deule canal) for 1st and Meerut, 2.73 (first objective) for 8th. Loos coded "3.22+".
   e. When the next dated line is days later (Sketch B: 24 Apr -> 30 Apr, 8 May -> 13 May), is the map
      depth an upper bound only?
   f. Partial cover: depth rays meet only part of the earlier line (Neuve Chapelle 55-67%, Loos 50-100%).
   Files: geo/candidates/*.json, geo/work/*.py (every judgement as data), src/nmac/geo.py.
3. **Minimum depths.** Text gives some depths and objectives only as a minimum ("3.22+" at Loos) or a
   range (depth_km_range on 7 rows: Loos x5, Neuve Chapelle x2). Treat as censored, use the bound, or use
   the range midpoint? Files: data/cases/*.json, src/nmac/schema.py.
4. **Corps convention.** Force ratio when only a corps is named. Evidence: assemble local_fallback shows
   force_ratio inherited from the attack for ypres15-0424 c2/c3, 0508 d27/d28, 0524 d04, and
   loos15-1013q-d12. Needs a rule for counting divisions or battalions from a corps name (P9 table).
5. **13 Oct re-code.** BOH 1915 vol II p376 names the German divisions on the 13 Oct front (117th to the
   Quarries inclusive, 14th north). Same source, so P18 allows adding it as a pre passage and re-coding
   the 13 Oct pre job; that would supply force_ratio for loos15-1013 d01/d46. Needs the user's OK for a
   blind coding run. Also decide whether the 13 Oct rows go ahead with no map (the plate is unreadable).
6. **Still open from earlier:** sensitivity of d_creep, d_break, v0, t_close (top of this file);
   Canadian-account coding (P5) cannot proceed without a download the user has declined.
Then: PL4 leak check, PL5 go/no-go. Implementation goes back to Opus after the decisions.

## Opus only (2026-11-18)
The user cannot use Fable. The decisions above are drafted on Opus as provisional rules P21-P25 in
pilot/PILOT.md, to be applied only after the user approves. From here every phase runs on Opus.

What P21-P25 would do, row by row (projection, nothing applied):
| row | P22 map fill | still missing | primary fit | P21 check fit |
| ypres15-0424-c2 | - | objective | out | in |
| ypres15-0424-c3 | depth 2.13 -> range only (line 6 days later) | objective, outcome depth | out | out |
| ypres15-0508-d27 | - | reserves, objective | out | in |
| ypres15-0508-d28 | width 5.81 | reserves, objective | out | in |
| ypres15-0524-d04 / d28 / cav1 | width 3.90 / 1.94 / 2.01 (replaces inherited 7.24); depth 0.94 / 0.07 / 0.00 (cover >= 0.93, line 1 day later) | reserves, objective | out | in |
| loos15-1013-d01 | P25 re-code may supply force_ratio | - | in if re-code gives it | in |
| loos15-1013-d46 | - | width (3.0 @0.1 under floor) | out | in |
| ypres15-0501-b15, loos15-1013q-d12, hulluch16-0427 x2 | - | 3-4 fields | out | out |
Primary fit: 13 rows (14 with 13 Oct d01). Check fit: up to 21 rows, covering 3 of the 4 Ypres gas
attacks plus the 8 May control. Aubers d01/dme ordered depth (9.66) is re-checked under P22d.

Order after approval (Opus):
1. Fix assemble stale files (clear rows no longer written). Test.
2. P22: write map gold for the fills above (cite Sketch B / s04 / Sketch 3), P22d re-check of ordered
   depths. P23: min/range handling in assemble + schema check. P24 into prompts (code_pre v5,
   code_sector v5). P21: sensitivity fit option in PL5.
3. P25: add the p376 pre passage, build the 13 Oct pre job, ask the user, blind coding run.
4. PL4 leak check (ask before the coding run). 5. PL5: measures table, primary and check fits, artifact.

## P21-P25 applied (2026-11-18, Opus, user approved)
- assemble now deletes case files it did not write this run (report["removed"]); test added. Removed the
  stale loos15-1013-d01/-d46.
- P23: Outcomes.depth_km_range is tuple[float, float | None] ([n, None] = minimum only).
  prompts/code_outcome/v4.md: depth = mean advance across the row's frontage (P22b), furthest point in
  the range, minimum-only values as [n, null]. Existing codings used v3 ("deepest advance"), so they
  read high against v4 / the map: a stated bias, like the start-line point (P22a).
- P24: prompts/code_pre/v5.md and code_sector/v5.md: corps named only -> 2 divisions, 24 battalions,
  confidence <= 0.4. Applies to new codings; existing inherited force ratios are not re-coded.
- P22: geo/work/p22_gold.py wrote data/gold rows: ypres15-0508-d28 width 5.81; ypres15-0524 d04/d28/cav1
  width 3.90/1.94/2.01 (replacing the inherited 7.24) and ground lost 0.94/0.07/0.00; artois15-0509 d01/dme
  objective 2.74 (P22d, from the text: "three thousand yards"). Coder names say Claude traced/read them.
  Not filled (rule conditions not met): 0424-c3 depth (next line 6 days later -> range only).
  Flagged, not overwritten (P22f): loos15-0925-d02 objective 12.88 @0.45 quotes the breadth of a plain,
  not a depth (map 2.16). Recommend a gold correction; needs the user's say.
- P25: sources/loos15-1013/pre/02-german-line.md (BOH II p376 note, dated 27 Sep in the 26 Sep-8 Oct
  section); names.txt extended; code_pre v5 job for loos15-1013 in jobs/pending (leak scan clean).
  Waiting for the user's OK to run the blind coder.
- Assemble now: 13 written, 13 incomplete. Every test file passes (geo 8, core 7, pipeline 10, sim 8).
  The P21 check fit set (missing <= 2 pre fields, outcomes present): 0424-c2, 0508-d27, 0508-d28,
  0524 x3, 1013-d46 (+1013-d01 if the re-code supplies force ratio).
Next: blind coding run (13 Oct) -> ingest -> assemble; PL4 leak check; PL5.
- 13 Oct re-code done (2026-11-18): blind coder (fresh subagent, WORKER.md + jobs/pending only), code_pre v5,
  1 accepted. force_ratio 0.61 @0.25 (quote: the 14th Division and supports north of the Quarries).
  Assemble: 14 written; loos15-1013-d01 now complete (inherits the whole-attack force ratio, logged in
  local_fallback; the quote describes the northern sector, so it is a weak value for d01). d46 still lacks
  width (3.0 @0.1 under the floor). Next: PL4 leak check (ask the user before the coding run), then PL5.

## PL4 leak check (2026-11-18): FAILS
tools/leak_check.py (critique kind, prompt critique/pl4-v1, own output schema; no new kind). One job per
attack (attack pre item + its sector pre items), 11 fresh workers, each saw only WORKER.md and its job.
11 accepted. Result out/pl4-leak.json: battle named in 36 of 36 items, 11 of 11 attacks (median confidence
0.85). Line held/broke guessed right in 14 of 14 rows with a coded outcome. Fail line: more than a third.
Leaks the workers listed:
- Fixable in masking: source_ids carry volume and page (boh-ii-p376, boh-iii-...); unit numbers left in
  ("25th" brigade, "24th and BRIGADE_3", 80th-85th brigades, 2nd brigade); day-of-month dates ("the 25th",
  "the 27th", "fixed for the 13th", "night of the 23rd-24th"); missed names ("Fosse Trenches", "Lens Road"
  and "Loos Road" Redoubts, "G.H.Q. Line").
- Not fixable by masking: the facts that ARE the features (first cloud gas, first British gas "ten days
  after", 35/40-minute bombardments, wet handkerchiefs, first helmets, Algerian/Territorial troops,
  deserter warnings, two canals and crassiers). A capable model knows these battles.
Decision needed (user): see the PL4 options in this session's report.

## PL5 done (2026-11-18, Opus)

Masking fixed first (opaque pre source ids, ordinal masking, missed names;
tests pass). `python tools/pl5.py --boot 200` -> out/pl5.json; report page
out/pilot.html ([private page; local copy in out/]). It
replaces out/pilot.md (the user prefers artifacts).

- Primary fit: 14 rows, 4 campaigns, no controls. Sim 0.726±0.205 vs force
  ratio only 0.728±0.160, base rate 0.877±0.256. No model separable.
- Check fit (P21): 21 rows. Force ratio only 0.654 beats the sim 0.783.
- Window: 0.11 months (erosion fixed 0.5) vs 18.1 (fitted); bootstrap
  0.11-7.5. Set by the erosion assumption, not the data. Not an estimate.
- Measures: effort, codability (5 fields over 40%) and leakage fail;
  rejections, sector support pass; agreement not run.
- Drafted recommendation: CHANGE (add controls, widen campaigns, drop
  casualty ratio, cut effort, run v1b). Awaiting the user's go/change/stop.

## Pilot 2 started (2026-11-18): P26-P31 approved by the user

- Prompts: code_outcome v5 (no casualty ratio, P28); code_pre v6 and
  code_sector v6 (P29: objective depth / reserves null with a reason;
  `flame` method). schema.Method gains `flame` (P27).
- tools/pl5.py: casualty ratio dropped from codability; P29 nulls under v6
  are not counted as failures.
- tools/find_passages.py (P30): page-aware search of pilot/raw OCR text
  (find / show / draft / time). Page numbers checked against Aubers
  pp. 35-39. Effort log: pilot/effort.json.
- First pair built by pilot/build/hooge15.py: hooge15-0730-b41 (German
  flame on the 41st Brigade, novel, campaign hooge-1915) and
  hooge15-0809-d06 (6th Division retakes it, control, matched_to the
  former). Not coded yet. Expected gap: German strength on 30 Jul is not
  in BOH, so force_ratio will likely be missing. Gold months 5.1 for 30 Jul
  rests on Malancourt 26 Feb 1915 (general history): CHECK.
- Still to draft: Festubert 15 May, Givenchy 15 Jun, Bellewaarde 16 Jun
  1915 (controls); 1 July 1916 Carnoy flame sector and its neighbours
  (BOH iii pp. 329-331, 344).
- Drafted (pilot/build/first_army15.py), controls, not coded: festubert15-0515
  d02/dme (night assault; matched to Aubers d01/dme; flag: "first British
  night attack" may read as a new method) and givenchy15-0615 d07/d51
  (matched to Aubers d08).
- Drafted (pilot/build/bellewaarde_carnoy.py), not coded:
  bellewaarde15-0616-d03 (control, matched to ypres15-0524-d28, same
  ground 23 days after the gas); somme16-0701-d18 (novel, flame, series
  flame-1916; gold months 16.2 from Malancourt and series_position 1,
  both CHECK; the Livens projector covered only the ~150-yard crater strip
  of a divisional front); somme16-0701q-d30 (P17 neighbour control). The
  7th Division (left neighbour, XV Corps) is not drafted. Masking scan
  clean; scratch assemble 14 written, 21 incomplete (new rows wait only
  on coding); tests 7/8/11/8 pass. Expected gaps: German strength at
  Bellewaarde not stated (force_ratio); no objective depth at Bellewaarde.

## Scenario explorer (2026-11-18)

[private page; local copy in out/] (out/explorer/index.html).
tools/explorer_export.py -> out/explorer/model.json (primary-fit params,
fixed and fitted erosion, 60 campaign-bootstrap refits, the 14 rows with the
Python prediction, 5 check scenarios); tools/explorer/build.py inlines it
into tools/explorer/template.html. The page is a JS port of sim.simulate
with common random numbers; it matches Python within 0.5 points on the
checks and gives the fitted window as 18.0 months (Python 18.07). Re-run
both tools after every refit. The fixed fit's lam sits at the cap (10/month).

## Pilot 2 blind coding (2026-11-18/19)
User OK ("Yes, run coding"). Fresh coders read only WORKER.md + jobs/pending; masked jobs first
(code_pre v6: 7 attacks, code_sector v6: 9 rows), outcome after ingest (code_outcome v5: 9 rows).
All accepted, none rejected.
- Drafting error fixed: Carnoy's flame passage sat only in the sector folder, so code_pre coded
  method none. That item was removed from cache/accepted (full original kept in pilot/set-aside/),
  sources/somme16-0701/pre/02-flame.md added, re-coded by a fresh coder: flame @0.55.
- Festubert code_pre: method infiltration @0.45 ("first British night attack"). P26 treats it as an
  ordinary attack; left as coded pending the user's call (gold method none would follow P26).
- Assemble: still 14 written; all 9 new rows incomplete. Missing: Bellewaarde force_ratio, width,
  reserves, objective depth; Festubert x2 countermeasures, defender_experience, reserves (asked for
  only because of the infiltration call); Givenchy x2 width; Hooge 30 Jul force_ratio, width,
  reserves, objective depth, outcome depth; Hooge 9 Aug objective depth; Carnoy d18 warning,
  countermeasures, defender_experience, width; Montauban d30 width, objective depth.
  Widths and depths are P29 map/gold candidates. Tests 7/8/11/8 pass.

## Gold decisions (user, "Apply all four", 2026-11-19)
- festubert15-0515: method none (P26), so countermeasures and defender_experience 0 by rule.
  Both rows now lack only reserves_in_reach; set to 1 @0.6 from BOH ii p49-56 (user, 2026-11-19): both complete.
- somme16-0701: months 16.1 (day count, was 16.2 by calendar months), series_position 1; confirmed.
- hooge15-0730: months 5.1 confirmed.
- loos15-0925-d02: objective_depth_km 2.16 from Sketch 19 (replaces the coded 12.88). This changes
  one of the 14 fitted rows: the PL5 fit and the explorer (model.json) are now stale; refit with
  pilot 2.
Assemble: 14 written, 21 incomplete. Tests 7/8/11/8 pass.

## Two-week plan started (2026-11-28)
Plan: the lean product brief (private doc). Goal: one pass/stop run of the pre-registered test.
- somme16-0701q-d30: front 1.37 km, objective 1.83 km (gold, from BOH iii p334-335). Complete.
  Assemble: 17 complete. Tests pass.
- Carnoy (somme16-0701-d18): the 18th Division frontage is not stated anywhere in BOH 1916 I.
  Proposed to the user, not applied: width 1.21 km derived from the corps figure (60 heavy guns at
  one per 47 yards = 2,820 yd, less the 30th Division's 1,500 yd); warning 0, countermeasures 0,
  defender_experience 1 (the anchor excludes the defender's own use of flame). Without these Carnoy
  stays out of the frozen set and the test has no flame row.
- Carnoy values applied on the user's yes ("Apply all four", 2026-11-28): width 1.21 km @0.4 (derived),
  warning 0, countermeasures 0, defender_experience 1 (gold somme16-0701 and somme16-0701-d18).
- Pilot-2 test set frozen (user, "Freeze them", 2026-11-28): 18 rows in data/frozen/pilot2.json and
  pilot/PILOT.md, with a sha256 of their case files. Next: leak check on pilot-2 masked text (ask first).
- PL4 leak check re-run on pilot-2 text (user "Yes, run it", 2026-11-28): FAILS, 18/18 attacks and 53/53
  items named; out/pl4-leak-v2.json, pilot/PILOT.md. Masking bug: initials left beside PERSON tokens (fix
  later; the frozen rows are not re-coded). Next: pass test on the frozen 18 rows (user decision).
- Pass test run once (user "Yes, run the test", 2026-11-28): STOP. (a) fails for fixed erosion (gain 0.037,
  SE 0.177), holds for fitted (0.156, SE 0.083); (b) windows 4.6 vs 24.0+ months, ratio 5.2. out/pass-test.json.
  Next in the plan: one-page result; then explorer and README figures.
- One-page result written (user "Yes, write it", 2026-11-28): out/pass-result.html, published as a private
  page [local copy in out/]. Brief item ticked. Left: explorer and README figures (refit), push; scope decision.
- Refit started (user "to actually fit the model and do all of that", 2026-11-28). Done: sim.py divide-by-zero
  guarded (tests pass 8/7/11/8); explorer_export note now states the pilot-2 fit. Left, in order:
  1) PYTHONPATH=src python tools/explorer_export.py --boot 60  (check out/explorer/model.json fits)
  2) python tools/explorer/build.py   3) python tools/readme_figures.py (window.svg captions still say
  "it will change when pilot 2 is fitted": update to the STOP result)   4) README sections 6-7 and status:
  state the STOP result, link out/pass-result.html   5) tests, secret scan, commit (noreply email), push.
  6) tick brief item mggjy37jtt9.4317.
- Refit and publish done (Sonnet, 2026-11-30): explorer_export (fits match the pass test: windows 4.59 and
  24.0 censored), explorer rebuilt, window/casebase figures and README updated to STOP; Loos date wording
  fixed on the result page; tests 8/7/11/8; secret scan clean; committed and pushed to the public repo.
  One-page undergraduate explainer written as a private doc. Next: scope decision (user).
- Map animation wobble (user request, 2026-11-30): slight cosmetic jitter on the moving line in
  tools/mapview/{series,template}.html and the built out/*-map.html pages (patched in place, not rebuilt). Zero at
  both ends, off for reduced motion, stated on the pages. NOT committed: push publishes to GitHub Pages (ask first).
- Map lines joined for display (user: "smoothly connect them, even if that's inaccurate historically", 2026-11-30):
  joinPlan/joined in both map templates and built pages; series reference lines now solid (dashes were in km
  units). Pages say the joins are not historical; data and measurements unchanged. Not committed (ask first).
- NMAC sub-site (user: reachable under Projects, 2026-11-30): new hub out/index.html; tools/build_site.py wraps
  fragment pages and adds a nav bar at deploy (pages.yml). Website Projects card points to /nmac/ on branch
  nmac-subsite in personal-site. Not committed or pushed (ask first).
- Sub-site and Projects link published and checked live (2026-11-30; nmac cd579a9, website 99c8817).
- Window mismatch (explorer 5.1 vs recorded 4.6) is Monte Carlo noise: 20 seeds at n=600 give 4.2-5.3, n=20000
  about 4.8. Explorer now uses the same 3000 draws for both arms (4.8) and states the recorded 4.6; result page
  says so; stale explorer hints and the series map's PL5 line replaced. Verdict unaffected. Not committed (ask).
- Those fixes published and checked live (2026-11-30, nmac d25af57).
- Copy-edit pass 2 (user: Haiku swarm for wordy, hedged or unprofessional text, 2026-11-30): 8 read-only Haiku
  reviewers; findings checked against the real files (extraction artefacts dropped). Applied by
  tools/polish_pages.py (run after tidy_pages.py; reports unmatched pairs): first person and chat-style wording
  removed (pilot.html "Drafted on Opus...", "awaits your call", "on disk"), titles in "NMAC · X" form, "Pilot 2"
  labels dropped from the home and result pages, series-map heading and labels, map flag text, Loos/Aubers/
  Neuve Chapelle notes; sources page attack names no longer repeat the date. Tests 7/8/11/8. Not committed (ask).
- Review fixes (user: "implement his fixes and then implement all the rest", 2026-11-30). Patch scripts retired:
  tidy_pages.py and polish_pages.py deleted; their map wording moved into geo/*.geojson and geo/candidates/*.json,
  record-code labels and citations applied at build by citations.display(); tools/build_all.py rebuilds every page.
  Simulator now one file, tools/sim.js, inlined by the explorer and board builds. Board renamed "Counterfactual
  board"; sketches ship as out/board/*.jpg (page 4.3 MB -> 64 KB). Maps: "Traced lines only" switch (#traced).
  Every page is a complete document; build_site adds one bar and a footer (version, author, cite) to all pages.
  Home: finding stated as the result, limits section, citation; archive.html holds the pilot 1 pages. Sources page:
  "Limits of the source" (#limits) with further reading marked not yet consulted. Result page: post-hoc Loos check
  (tools/sensitivity.py -> out/sensitivity.json: window 0.18-0.24 months in 6 of 7 runs, fitted 24+ in one),
  fold caveat, attacker split (16 of 18 rows British attacks). CI runs all tests before deploying. CITATION.cff,
  version 0.2.0, tests/test_site.py. Deferred, needs sources not held: French and German official histories,
  modern scholarship, objective-based scoring and casualties, dated countermeasure issue. Not committed (ask).
- Theme (user: "1917 newspaper war maps and bunker lighter look", 2026-11-30): out/theme.css rewritten. Light =
  newsprint (aged paper with grain, serif headlines, typewriter labels, carmine and Prussian-blue map inks, double
  rules, stamped STOP). Dark = the same sheet by dugout lamplight (warm dark ground, amber glow from above). Sets
  every page's colour tokens for both modes; system typefaces only, nothing fetched. Not committed (ask).
- Theme, second pass (user: "find actual newspapers from that era and literally borrow that aesthetic", "vintagey
  feel", 2026-11-30). Reference studied: The New Orleans Bee front page, 7 April 1917 (public-domain scan on
  Wikimedia Commons; loc.gov was behind a human check). Borrowed: gothic nameplate with two ears, folio line under a
  thick-and-thin rule, centred gothic-capital banner heads, bold serif decks with jim dashes, justified body, column
  rules for the home index. build_site.bar() now emits that masthead (compact on inside pages). Ageing: browned
  edges, foxing, one fold line (body::after, off in frames and print). System typefaces only. Not committed (ask).
- Clippings (user: boxes "like newspaper from that era, textury, kind of crumbly", 2026-11-30): tools/paper_css.py
  writes a generated block at the end of out/theme.css. Panels, map boxes, KPI tiles, notices and the masthead ears
  get torn, chipped edges (four tiling SVG mask strips, fixed seed) and a fibre/speck/mottle paper surface, fainter
  in dark mode. Masks are off in print. Rerun the script after editing it. Not committed (ask).
- Desk (user shared a 1910s office photograph as inspiration, 2026-11-30): mood only, the photo is a stock image
  and is not used. paper_css.py now also writes the desk: dark boarded wood ground with lamp light from the upper
  right, content laid on it as paper sheets (masthead slip, page, imprint slip), home index cards as tin labels
  (ruled border, name reversed out of a black band). Night mode: near-black desk, stronger lamp. Not committed (ask).
- Ground simplified (user: background colour "too forced... something very subtle, or just a white", 2026-11-30):
  wood desk, lamp, vignette and page ageing removed. Page is a plain warm white (#fbfaf6; #14120e at night); only
  the boxes carry the aged-paper look. Home headline is now "Applied Mathematical Lessons from World War One"
  (user's title); the old question opens the deck. Not committed (ask).
- Published d2b27f5 (plain page, torn clippings, new title), 2026-11-30. Then (user shared a New York evening
  paper's 6 April 1917 front page: "text needs to be like this... boxes also"): style only, the photo is a stock
  image. Text: bold italic line over the banner, very large condensed banner on reading pages (smaller on maps and
  tools), bold italic deck, indented justified copy, gothic crossline heads. Boxes: torn edges and heavy texture
  dropped (tools/paper_css.py deleted); every box is one thin ink rule on faint-grain newsprint; ears carry a
  reversed band; index cards are ruled boxes with a condensed head. All in out/theme.css. Not committed (ask).
- Published c5c7ee0 (Journal-style text, thin-ruled boxes), 2026-12-01. Then a switch (user: "an option to switch
  it off"): a "Plain view" button in the masthead disables out/theme.css so pages fall back to their own plain
  styles, with a plain dark bar; "Newspaper view" switches back. Remembered per browser (localStorage, guarded);
  applies to every page and to framed pages. In tools/build_site.py (PLAIN). Not committed (ask).
- Published dc1221f (Plain view switch), 2026-12-01. Then: (1) navigation regrouped in reading order (user: fix
  ordering, group, more professional, "where's the model?"): Overview | The model: How it works (logic.html),
  Explorer, Counterfactuals | The evidence: Maps, Sources | Result | All projects, Plain view; current page
  underlined (build_site INDEX/current). The equations page was not in the bar before. (2) Project title (user:
  creative, concise, the overall title): "Fading Edge", subtitle "Applied Mathematical Lessons from World War One";
  nameplate, footer, home <title>, citation, CITATION.cff, README heading. NMAC stays the name of the model and
  repository. Home headline is the question again. Not committed (ask).
- Title changed again at the user's request (maths, game theory and history, slightly epic): "The Attrition Game", same subtitle. Not committed (ask).
- Title changed again (user: a famous Belgian general of the war): "Leman", for Lt-Gen. Gérard Leman (Liège 1914; a mathematician; forts fell to heavy siege artillery, a new method). Note on the home page, sourced to Britannica 12th ed. via Wikipedia. Not committed (ask).
- Title now "The Leman" (user typed "They Leman"; read as "The Leman", flagged to the user). Not committed (ask).

- 1 Dec 2026: the model in pictures. tools/thread/ builds out/thread.js (the one simulator plus the fitted values) and draws a figure under each equation on logic.html (novelty, shock and panic, the fight, the advance, the two windows), with one attack followed through all of them (logic.html?row=<case id>#model). The overview shows the two-window figure in the finding and a four-step chain (map, record, model, test). Map cards link each tested formation to the model and the explorer (explorer/?row=<case id>); explorer labels carry the equation symbols.

- 1 Dec 2026: a table of symbols on logic.html#params (drawn by out/thread.js from the fitted values): every input, fitted number and fixed constant in plain words, with both versions side by side. In the newspaper theme it is styled as a coffee-stained page of an old textbook (out/theme.css, .tpar).
