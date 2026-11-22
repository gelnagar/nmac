# NMAC — architecture for approval

*State as of 2026-11-16. Detail lives in ARCHITECTURE.md, HANDOFF.md and pilot/PILOT.md.*

## What the tool does

NMAC estimates how an offensive using a **new method** (gas, tanks, a new barrage) is
likely to go, by comparing it with similar historical attacks. Each historical attack is
a row of "before" features and "after" outcomes. A Lanchester-style model with a
novelty multiplier, plus nearest-analogue matching, turns a new scenario into an
estimate with ranges.

## The architecture

```
sources/ (passages from the history)
   │  mask names, places and dates in "before" passages
   ▼
jobs/pending/  ──►  an AI coder in a fresh session  ──►  jobs/done/
   │  ingest: schema check + every quote must appear word for word in its passage
   ▼
cache/accepted/  +  data/meta (human)  +  data/gold (human values always win)
   │  assemble
   ▼
data/cases/  ──►  model, analogues, evaluation, brief
```

**Rules built into the code, so no prompt can undo them**
1. **Leakage barrier.** Jobs that code the "before" situation can only contain masked
   "before" passages.
2. **Quote check.** Every coded value carries an exact quote and its source. Any value
   whose quote can't be found is rejected.
3. **Human values win.** A gold value entered by a person replaces any AI coding.
4. **Blind coding.** Coders work in fresh sessions with no outcome context. Item IDs are
   anonymous codes; the lookup table sits in `cache/`, which coders never read.
5. **Repeatable builds.** Jobs are content-hashed, and a case already coded is not
   issued again.

**Sector rows.** A large attack is split into **one row per assaulting division**, which
are fixed from the orders. The situation shared by the whole attack is coded once.
Six local fields are coded per division, and each can be null, in which case the row
inherits the whole-attack value:
- force ratio, counted in battalions;
- front width;
- objective depth;
- warning;
- countermeasures;
- defender experience.

## What has been done

| Area | Status |
|---|---|
| Model, simulator, evaluation, demo on synthetic data | Done. 23 tests pass |
| Job pipeline: masking, ingest, quote check, assembly | Done, tested on real text |
| Pilot rules P1–P12 (what is coded, how, and by whom) | Written in pilot/PILOT.md |
| **Loos pilot: 6 division rows** | Coded blind by two fresh sessions. 5 jobs accepted, 0 rejected. 13 of 15 sector numbers matched across the two runs |
| Fixes found by the pilot | Done: masking tokens stable within a case, plurals and combined unit names masked separately, anonymous item IDs, superseded codings archived rather than pooled |
| Report | Loos artifact v3 and out/pilot-loos.md |

## For your approval

1. **The pipeline above:** coding by AI with quote checks, human gold overriding it, and
   blind coding in fresh sessions.
2. **One row per assaulting division.** Most attack details are stated at division level;
   anything finer is not.
3. **A person fills what the text can't give.** At Loos that was 8 values across the six rows:
   5 end-of-day depths, which the history gives only as trench names, and 3 ordered
   depths with no stated distance. Allow 30–45 minutes
   per attack with a trench map.

## Decisions settled on 2026-11-16 (pilot rules P13–P15)

| Question | Decision | Effect at Loos |
|---|---|---|
| A defending regiment faces two divisions, but each coder sees only one | The geography passage quotes the history's own sentence naming every division the regiment faced. The coder splits it evenly | 7th and 9th odds move from 2.7 : 1 to about 5 : 1 |
| Does "warning" mean warning of the method or of any attack? | Warning of the method. Warning of the attack as such is noted beside the data, not in it | Whole-attack warning is 0 |
| What is a "campaign" for series position? | A named offensive as the official histories name it; theatre plus year where there is no name. Series position counts the attacker's uses within it | Loos is position 1, at 5.1 months on the war-wide clock |

## What remains

| Step | Work | Model |
|---|---|---|
| Put P13–P15 into the prompts and Loos sources, then re-code Loos's "before" jobs | HANDOFF task PL2c | Opus, plus a fresh coder session |
| Map-measure Loos (8 values) | Gold entries | Person |
| **PL3** | Code the other nine pilot attacks the same way | Opus, plus fresh coder sessions |
| **PL4** | Leak check: can a blind coder name the battle from masked text? | Opus |
| **PL5** | Pilot report: effort per row, source coverage, repeatability, leak rate | Opus, then Fable for go / no-go |

Deferred until you ask:
- **D-DATA:** expanding to the full case base.
- **The map interface.**
