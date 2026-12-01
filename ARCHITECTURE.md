# NMAC architecture (Stage 1)

> Design record, written before the pilots. The pilot 2 test (28 November 2026) failed, so no effective window is reported as a finding; see `out/pass-result.html`.

NMAC = Novel-Method Analysis Capability. This file is the source of truth for
module boundaries and invariants. The PRD says *what* and *why*; this says *how*.
If code and this file disagree, fix one of them in the same change.

## 1. Shape of the system

```
sources/ (passages, tagged pre | outcome)
   │
   ▼
jobs.build ──► jobs/pending/*.json ──► WORKER (Claude Code session now, API later)
                                            │
jobs.ingest ◄── jobs/done/*.json ◄──────────┘
   │  validate against schema, reject or accept
   ▼
data/cases/*.json  (Case records, every value carries provenance)
   │
   ├─► embed     PCA + kNN + novelty score
   ├─► models    Lanchester-plus-decay sim  |  logistic / kNN  |  baselines
   ├─► evaluate  leave-one-campaign-out CV, calibration, recovery study
   └─► brief     staff brief (analogues, decay, flags)
```

Everything left of the WORKER and right of it is deterministic Python. The AI
never computes a number that enters a model; it only fills schema fields from
text, and critiques.

## 2. Decisions that are not up for re-litigation in Stage 1

**D1. The job directory is the provider abstraction.** The pipeline never calls
an AI. It writes job files and later ingests result files. A "provider" is just
a worker that moves a job from `pending/` to `done/`. Session mode: a human
tells a Claude Code session to follow `WORKER.md`. API mode (later): a script
does the same loop with API calls. Nothing else in the codebase changes.
Consequence: every pipeline command must be resumable and must tolerate a
half-processed job directory.

**D2. Job ids are content hashes.** `job_id = sha256(kind, prompt_version,
schema_version, canonical inputs)`. Re-building the same job is a no-op.
Changing a prompt changes `prompt_version`, which changes the id, which forces
a re-run. The model name is *not* in the id (unknown until run); it is recorded
in the result and checked against `config.expected_model` at ingest. A mismatch
is accepted but flagged, and evaluation reports results per model.

**D3. The leakage barrier is structural, not a prompt instruction.** Features
that describe the situation *before* the attack (`PreFeatures`) and what
happened (`Outcomes`) are coded by separate jobs that receive disjoint
passages. Passages are tagged `pre` or `outcome` in `sources/`. The job builder
refuses to put an `outcome` passage in a `code_pre` job. Passages for `code_pre`
are also masked (names, places, dates replaced by tokens) by `masking.py`.
Masking is imperfect: the model may still recognise a famous battle. We do not
pretend otherwise; we *measure* it with the famous/obscure split (D7).

**D4. Unit of analysis is the engagement, grouped by campaign.** One row per
attack. `series_id` links repeated uses in one campaign; `campaign_id` is the
cross-validation group. No CV split may ever put two rows of one campaign on
opposite sides. `evaluate.py` takes groups as a required argument with no
default, so this cannot be forgotten.

**D5. Two time scales in the model.** Within an engagement (hours to days):
shock, attrition, break point, exploitation. Across a series (weeks to months):
the novelty effect decays as defenders adapt. Decay is *not* modelled inside
an engagement. See section 4.

**D6. A drawn plan and a historical case are the same object downstream.**
`Scenario.to_features()` returns the same `PreFeatures` a coded case has. This
is the only thing Stage 1 does for the future map interface, besides storing
geometry as GeoJSON (WGS84, lon/lat) with timestamps.

**D7. Every case carries a `fame` tier** (1 obscure, 2 known, 3 famous), set by
a human, never by the AI. All evaluation metrics are reported overall and split
by fame. A large gap means memorisation, not skill.

**D8. No AI-chosen model selection in Stage 1.** The `critique` job may
*suggest* a model family in free text. Nothing reads that field
programmatically.

## 3. Modules

| Module | Responsibility | Depends on |
| --- | --- | --- |
| `schema.py` | Pydantic contracts: `Coded`, `PreFeatures`, `Outcomes`, `Case`, `Scenario`, `Job`, `JobResult` | - |
| `sim.py` | Lanchester-plus-decay engagement and series simulator, vectorised | numpy |
| `links.py` | Maps ordinal coded features (0-3) to simulator inputs. All modelling assumptions about that mapping live here and nowhere else | schema, sim |
| `jobs.py` | Build, hash, write, ingest, validate, cache jobs | schema |
| `masking.py` | Token-mask names, places, dates in `pre` passages | - |
| `embed.py` | Standardise, PCA, kNN retrieval, novelty score | sklearn |
| `models.py` | Common `fit/predict_proba` wrapper over sim-based model, logistic, kNN, baselines | sim, links, sklearn |
| `evaluate.py` | Grouped CV, Brier, calibration, kappa, fame split, novelty AUC | sklearn |
| `recovery.py` | Simulation recovery study (section 5) | sim, models, evaluate |
| `brief.py` | Render the staff brief (markdown) | embed, models |
| `cli.py` | `nmac jobs build|status|ingest`, `nmac recover`, `nmac eval`, `nmac brief` | all |

Directory layout:

```
nmac/
  ARCHITECTURE.md  HANDOFF.md  WORKER.md  pyproject.toml
  src/nmac/        package
  tests/
  sources/<case_id>/{pre,outcome}/*.md     passages with a source id header
  jobs/{pending,done,rejected}/            transient
  cache/accepted/                          accepted results, keyed by job_id
  data/cases/<case_id>.json                assembled Case records
  data/gold/<case_id>.json                 hand-coded seed set (15 cases)
  prompts/<kind>/<version>.md              instructions, versioned by filename
```

## 4. The model

### 4.1 Series level (decay of novelty)

For the k-th use of a method, at time tau_k months after first use by anyone:

    nu_k = exp(-lambda * tau_k) * (1 - kappa_w * warning_k) * (1 - kappa_c * counter_k)

`nu` in [0,1] is the *remaining novelty*. `lambda` is the adaptation rate and
the main quantity of interest: half-life of surprise = ln 2 / lambda.
`warning` and `counter` are the coded 0-3 features rescaled to [0,1].
`kappa_w`, `kappa_c` in [0,1] say how much those erode novelty beyond time.

Note the deliberate overlap: time-decay and coded countermeasures both capture
adaptation. With good coding, `lambda` should shrink toward 0 once `counter` is
in the model. If it does not, the coded feature is missing something. That
comparison is itself a result, so `models.py` must support fitting with
`kappa_c` fixed at 0.

### 4.2 Engagement level

State: attacker strength A, defender strength D (arbitrary units; only the
ratio matters), on a front of width w.

1. **Shock.** A fraction `phi = phi0 * nu` of the defender is removed from the
   fight at t=0 (casualties plus flight; the model does not distinguish).
2. **Attrition.** Square law, `dA/dt = -b D`, `dD/dt = -a A`, integrated
   numerically. `a`, `b` get lognormal noise per engagement.
3. **Break point.** Defender breaks when its cumulative loss fraction
   (shock included) reaches `beta_D`. Attacker culminates at `beta_A`.
   Novelty also lowers the defender's break threshold:
   `beta_D = beta0 * (1 - psi * nu)`. This is the panic channel, separate from
   the casualty channel `phi`. At Ypres the line broke far below the losses
   that would normally break it, so both channels are needed.
4. **Exploitation.** If the defender breaks at `t_b`, a gap is open until
   defender reserves close it at `t_b + T_close`, `T_close ~ Exp(mean = T0)`.
   The attacker advances at `v = v0 * r` where `r` in [0,1] is
   reserves-within-reach, to at most the planned objective depth.
   `depth = min(d_plan, d_break + v * T_close)`; without a break,
   `depth = d_creep * (defender loss fraction)`.
5. **Outputs.** `depth_km`, `broke`, `exploited = depth >= d_zone` (through the
   defended zone), `casualty_ratio = attacker losses / defender losses`.

Ypres, 22 April 1915, in this vocabulary: nu near 1, large phi and psi so the
line breaks almost at once, r near 0 and small d_plan, so depth is a few km and
`exploited` is false. The model has to reproduce that pattern from features
alone; `tests/test_sim.py` pins it.

### 4.3 What is fitted and what is fixed

Fitted on data (5 parameters): `lambda, phi0, psi, kappa_w, kappa_c`.
Fixed by assumption in Stage 1, documented in `links.py`: `a, b` baseline,
`beta0, beta_A, v0, T0, d_break, d_creep, d_zone`, noise scales. With ~100
cases we cannot fit more than about five; each fixed value gets a sensitivity
run in `recovery.py` instead.

Fitting is simulation-based: for a parameter vector, simulate S replicates per
case, and score the observed outcomes. Loss = Brier on `exploited` + Brier on
`broke` + squared error on log(1 + depth), each averaged then summed. Optimise
with a coarse Latin-hypercube search followed by Nelder-Mead, common random
numbers across evaluations (fixed seed per case) so the surface is smooth.
Do not build ABC or a neural surrogate in Stage 1.

### 4.4 What is reported: the effective window, not lambda

Finding (bias study, `out/bias_trials.csv`, `out/bias_fixes.csv`): the joint
fit returns lambda 20-70% too high (median 0.77 against a true 0.5 at N=200).
The cause is structural, not a bug:

- The objective is consistent. With the other parameters known, lambda is
  recovered without bias (median 0.50). Correcting the loss for finite
  replicates changes nothing.
- At first use the effect is saturated: the line breaks whatever the exact
  effect size. So the data cannot separate "large effect, fast decay" from
  "moderate effect, slower decay". Fits spread along that ridge (phi0 comes
  out at 0.67 against 0.3) and the search leans to the high side.
- More search effort helps partly (0.63). Fixing psi, multi-start polishing,
  and adding a casualty-ratio term (with realistically noisy casualties) do
  not; the casualty term makes it worse. None is adopted.

What the data do pin down is when the method stops working. **Decision D10:
the reported quantity is the effective window** (`window.py`): the time after
first use at which the method's excess break probability, for a stated
reference engagement, has fallen to half its initial value. It is the same
everywhere on the ridge: recovered within about 6% from the same fits whose
half-life is 35% off. Lambda and its half-life are internal and are never
shown in a brief. A window is always quoted with its reference engagement.

**Decision D9 (scope study, `out/scope.md`):** Stage 1 splits each attack into
sector rows and fits with `kappa_c` fixed. Together these identify decay 87%
of the time at about 100 attacks, with no false positives on constant-effect
data. If the fixed `kappa_c` is uncertain, err low: too high hides decay
(40-47% found), too low still finds it. The decay finding is always reported
both ways, `kappa_c` fixed and free.

Implementation of sector rows (T11): a split attack's rows share
`Case.attack_id`. The shared pre-attack features are coded once, by a
`code_pre` job on `sources/<attack_id>/`, so a coding error is shared by all
sectors exactly as the scope study assumed. Only `schema.LOCAL_FIELDS`
(force ratio, front width, objective depth) are coded per sector, by
`code_sector`; outcomes are coded per sector. Two rules follow from rows of
one attack being near-duplicates: a brief excludes the whole attack from its
own fit, and analogue lists show at most one row per attack. Cross-
validation groups by campaign, which already contains the attack.

Revised after the first real attack (pilot/PILOT.md P4, P8): a sector row is
one assaulting division, fixed from the order of battle and never from the
outcome; `LOCAL_FIELDS` also holds warning, countermeasures and defender
experience, each optional per sector and inherited from the attack when the
source says nothing sector-specific. The scope study assumed fully shared
pre-features, so its power figures are now conservative on that point and
optimistic if sector-level values are reported selectively by outcome; the
pilot measures the latter.

## 5. Recovery study (milestone 2, needs no historical data)

Three generating models:

- **M_decay**: full model, lambda > 0.
- **M_const**: lambda = 0. Novelty helps but never fades.
- **M_null**: phi0 = psi = 0. Novelty is irrelevant; force ratio and reserves only.

For each (generator, N cases, noise level): draw a synthetic dataset whose
feature distribution mimics the planned real one (series of 1-6 attacks, about
half novel and half control, ordinal features), fit all three, select by
leave-one-campaign-out loss, record whether selection is correct and the error
in lambda.

**The deliverable is a power curve, not a single pass/fail**: P(correct
model) and lambda error as a function of N in {30, 60, 100, 200, 400} and
noise. The PRD's "80% recovery" gate is read off this curve at the N we expect
to have. If 80% needs N = 400, we learn *before* coding a single battle that
Stage 1 as scoped cannot distinguish decay from no-decay, and we change the
scope (more series rows per campaign, or fewer free parameters). This is the
most important early output of the project.

Add ordinal coding noise to the features (flip a 0-3 code by one level with
probability p) in the generator, with p set from the kappa we expect, so the
curve reflects AI coding error and not just outcome noise.

## 6. Embedding and novelty

Standardise the numeric and ordinal `PreFeatures`, one-hot the categoricals,
PCA to the components explaining 90% of variance (cap 5). Retrieval is kNN
(k=5) in that space. Novelty score of a query = mean distance to its k nearest
*earlier* cases (by date), divided by the median of that same statistic over
the case base. "Earlier" matters: a case must not be its own analogue or be
compared with the future. `no_good_analogue = novelty > q90` of the base.

Known weakness, stated in the brief: a method that is new in a way the 12
features do not describe scores as ordinary. The free-text `what_is_new` field
is stored for a later text-embedding channel; Stage 1 does not use it.

## 7. Invariants (enforce in code, test each)

1. A `code_pre` job contains no `outcome` passage and no unmasked passage.
2. Every `Coded` value has a non-empty quote that is a substring of a passage
   in the job that produced it (checked at ingest; this catches invented quotes).
3. CV never splits a campaign.
4. Retrieval never returns a case dated on or after the query.
5. Rebuilding jobs with unchanged inputs writes nothing.
6. All randomness flows from an explicit `numpy.random.Generator`; no global seed.
7. `fame` and gold codes are human-entered; ingest refuses AI-written values for them.
