# The Leman (NMAC): how long does a new method of attack keep working?

When an army first uses a new method of attack, such as cloud gas, the flame projector or a new artillery technique, it often gets results out of all proportion to its strength. Then the other side adapts. Warnings go round, respirators and drills arrive, and soldiers learn what to expect. The question this project asks is simple to state and hard to answer: **how long does that advantage last, and what wears it down fastest?**

NMAC (Novel-Method Analysis Capability) is a framework for answering that question from the historical record. It turns narrative accounts of individual attacks into structured, sourced case records. It then fits a small model of trench combat to those records and was designed to report one number with its uncertainty: the *effective window*, the time it takes for a new method's advantage to halve.

The pilot uses the British Official History of the Western Front, 1915 and 1916, and focuses on the first gas attacks and their aftermath.

> **Result: STOP (28 November 2026).** The model failed the test written down before it was fitted. How long a new method keeps working cannot be estimated from these sources as coded. Nothing below is a historical claim about that length. Section 7 gives the test and its result, and [`out/pass-result.html`](out/pass-result.html) sets it out on one page.

---

## Contents

1. [Sources](#1-sources)
2. [From a page of history to a case record](#2-from-a-page-of-history-to-a-case-record)
3. [What a case is](#3-what-a-case-is)
4. [The case base so far](#4-the-case-base-so-far)
5. [The model, in plain terms](#5-the-model-in-plain-terms)
6. [The effective window](#6-the-effective-window)
7. [The test and its result](#7-the-test-and-its-result)
8. [Limits a historian should weigh](#8-limits-a-historian-should-weigh)
9. [Repository map and running it](#9-repository-map-and-running-it)

---

## 1. Sources

| Volume | Covers in this project | Scan |
| --- | --- | --- |
| *Military Operations, France and Belgium, 1915*, vol. I (Edmonds and Wynne, 1927) | Neuve Chapelle; Second Ypres and the first cloud-gas attacks | archive.org `in.ernet.dli.2015.210675` |
| *Military Operations, France and Belgium, 1915*, vol. II (Edmonds, 1928) | Aubers Ridge, Festubert, Givenchy, Bellewaarde, Hooge, Loos | archive.org `in.ernet.dli.2015.210676` |
| *Military Operations, France and Belgium, 1916*, vol. I (Edmonds, 1932) | Hulluch gas attacks; 1 July 1916 at Carnoy and Montauban | archive.org `in.ernet.dli.2015.210679` |

These are UK Crown publications more than fifty years old, so their copyright has expired. The OCR text used for every quotation is in `pilot/raw/`. The page scans are not stored here; they can be fetched from the archive.org items above.

The official history has known weaknesses. It was written years after the events by officers with reputations to protect, and its accounts of the situation before an attack are coloured by knowledge of what followed. The coding process in the next section is designed with that in mind. [`pilot/SOURCES.md`](pilot/SOURCES.md) lists other sources that were considered and why they were set aside.

## 2. From a page of history to a case record

<p align="center"><img src="docs/img/evidence-chain.svg" alt="Evidence chain: passage, masking, blind coding of the situation, outcome coding, human review, case row" width="100%"></p>

The main risk in coding history is **hindsight**. A reader who knows an attack succeeded tends to read the situation before it as favourable. So the work is split at a wall:

- **Masking.** Place names, unit numbers, commanders' names and dates are replaced with neutral tokens before anything else happens. A coder reading *"PLACE_3 was held by UNIT_2"* cannot easily recall how the battle ended.
- **Blind coding of the situation.** A coder that has seen nothing else reads the masked passages and records the situation before the attack: relative strength, how much warning the defenders had, what protection they had, reserves, and the depth of the objective.
- **Outcome last.** What happened is coded separately, and only after the situation coding is stored.
- **Every value carries its evidence.** Each coded value must quote, character for character, the passage it rests on, with volume and page. Quotes are checked automatically when the coding is accepted.
- **Silence stays silent.** If the text does not state something, the field is left empty with a reason. It is never filled with a plausible guess.
- **Human decisions are recorded and outrank the coder.** Distances measured on the history's own sketch maps, and judgements made when a coder's reading was wrong, are stored separately. Each is labelled with its basis and when it was made.

The coding itself is done by AI language models working under these rules, one fresh model per batch of passages. The prompts they receive are in [`prompts/`](prompts/), and every accepted coding, quote and confidence is kept in [`cache/accepted/`](cache/accepted/), so any value can be traced back to its sentence.

## 3. What a case is

<p align="center"><img src="docs/img/ontology.svg" alt="Object model: campaign, attack, row, passage, coding, human value" width="100%"></p>

The unit of analysis is a **row**: one formation's attack on one day, usually a division's sector. An attack across several divisions becomes several rows. The rows share the attack's general situation but each has its own strength, front, objective and result.

There are three kinds of row, and the distinction carries the argument:

| Kind | What it is | Why it is needed |
| --- | --- | --- |
| **Novel** | An attack that used a new method | The rows the question is about |
| **Control** | An ordinary attack by the same army, close in time and place | Shows how an attack fared without the method |
| **Neighbour** | An attack on the same day, beside a novel row, against the same enemy, without the method | The closest thing the record offers to a controlled comparison |

Without controls and neighbours, every success could be put down to the new method, because nothing would show how the same attack would have gone without it.

## 4. The case base so far

<p align="center"><img src="docs/img/casebase.svg" alt="Timeline of case rows by campaign, March 1915 to July 1916" width="100%"></p>

Each mark is a row. Filled marks have every field the model needs; hollow ones still have gaps, most often a front width or objective depth that the text does not give. The structured records are in [`data/`](data/):

- `data/meta/` holds what a person entered about each row: name, date, campaign and kind.
- `data/gold/` holds human-set values and their stated basis.
- `data/cases/` holds the assembled, complete rows.

The source passages behind each row are in [`sources/`](sources/), and the scripts that drafted them are in [`pilot/build/`](pilot/build/).

## 5. The model, in plain terms

<p align="center"><img src="docs/img/mechanism.svg" alt="Model in four stages: novelty left, shock and panic, the fight, the outcome" width="100%"></p>

The model is deliberately small. At its core is **an ordinary trench fight**. Attacker and defender wear each other down in proportion to each other's strength, following Lanchester's square law. The defender fights more effectively per man, which is the defensive advantage of trench warfare. A line breaks once its losses pass a breaking point, and how far a break is pushed depends on reserves.

A new method enters in only **two ways**:

- **Shock:** some defenders are out of action before the fight starts.
- **Panic:** the defenders break after smaller losses than usual.

How much of either is left depends on how much **novelty** remains. Novelty is full at first use. It fades with the months since the method was first used anywhere, and it is reduced further by warning and by countermeasures.

Because the method can act only through those two channels, the model cannot credit it with a success that the ordinary fight already explains, such as an attack that simply had the numbers. Five quantities are estimated from the historical rows: the fade rate, the strength of shock and panic, and how much warning and countermeasures each cut novelty. Everything else is set by stated assumption and tested by varying it. [`ARCHITECTURE.md`](ARCHITECTURE.md) gives the equations and design decisions in full, and [`out/logic.html`](out/logic.html) sets out the whole chain of reasoning on one page.

## 6. The effective window

<p align="center"><img src="docs/img/window.svg" alt="Chart: the extra chance of a break falls with months since first use, under two versions of the model" width="100%"></p>

The model's output is the **effective window**. For a stated reference attack, compare the chance of breaking the defender's line with the method and without it. The window is the number of months after first use at which that extra chance has fallen to half its starting value.

We report the window rather than the fade rate itself for a technical reason. At first use the effect is often so large that the line breaks whatever its exact size. The record then cannot tell "a large effect that fades fast" from "a moderate effect that fades slowly". It can tell when the effect stops mattering, and that is what the window measures.

The chart shows why no window is reported. Fitted to the 18 rows, the model gives two different answers depending on one assumption about countermeasures:

- If countermeasures are held to a fixed strength, the advantage halves after about 4.6 months.
- If they are fitted freely, it has not halved after 24 months, the limit of the range checked.

The record does not decide between them.

## 7. The test and its result

The decision rule was written down before the second pilot's data were fitted. The approach **passes** only if both of these hold:

1. **It beats the obvious alternative.** The model is fitted with whole campaigns held out, then scored on the campaign it never saw. On that test it must predict outcomes better than a model that knows only the force ratio, by more than one standard error.
2. **It does not hinge on one assumption.** The window with countermeasures fixed and the window with them fitted must agree within a factor of two.

If either fails, the recommendation is to **stop** asking this question of these sources. More modelling would not help. Only more or better evidence would. The test was run once, on 18 rows frozen in advance, so the result could not be steered by choosing when to look.

| Check | Result | Passes? |
| --- | --- | --- |
| Held-out loss, countermeasures fixed (0.673) against force ratio only (0.695) | gain 0.037, standard error 0.177 | no |
| Held-out loss, countermeasures fitted (0.576) against force ratio only (0.695) | gain 0.156, standard error 0.083 | yes |
| Windows agree within a factor of 2 (4.6 against 24 or more months) | factor of about 5 | no |

The gain is the average over five held-out groups of campaigns, each counted equally, so it differs from the gap between the two losses shown. Both conditions had to hold.

**Verdict: STOP.** The fitted version's gain suggests the mechanism may carry some signal, but one version of two, on five folds, is not enough to stand on. The rule and code are in [`tools/pass_test.py`](tools/pass_test.py), the numbers in [`out/pass-test.json`](out/pass-test.json), and the frozen rows in [`data/frozen/pilot2.json`](data/frozen/pilot2.json).

## 8. Limits a historian should weigh

- **One national source.** Every row comes from the British official history. German regimental histories and the French and Canadian official accounts would provide independent checks, and are the natural next sources.
- **Masking hides names, not tone.** An official historian's phrasing can still signal success or failure. A separate leak check, in which fresh coders try to name the battle from masked text, failed: they named the battle in all 18 attacks tested and guessed whether the line held in 17 of 18 rows ([`out/pl4-leak-v2.json`](out/pl4-leak-v2.json)). The situation codings therefore cannot be called blind.
- **Coded scales are coarse.** Warning, countermeasures and reserves are coded on 0 to 3 scales with written definitions, which are in the prompts. Reasonable readers will sometimes differ by one step.
- **Small numbers.** The test used 18 rows, only 3 of them ordinary attacks, and 7 from the Loos offensive. The pilot's purpose was to find out whether the method can work, not to settle the history.
- **Machine coders.** The coders are AI models working under the rules above. Their output is checked mechanically for quotes and schema, and judgement calls are surfaced for a person to decide. They are not a substitute for a historian reading the sources.

## 9. Repository map and running it

| Folder | Holds |
| --- | --- |
| `sources/` | Masked and unmasked passages per attack and row, with `names.txt` masking lists |
| `data/` | Row metadata, human-set values, and assembled cases |
| `prompts/` | The coding instructions given to the coders, by version |
| `cache/accepted/` | Every accepted coding, with quote, source and confidence |
| `src/nmac/` | The pipeline, simulation, fitting and evaluation code |
| `tools/` | Passage finder, map measurement, figures, the scenario explorer |
| `geo/`, `out/*-map.html` | Front lines traced from the history's sketch maps, and interactive maps |
| `pilot/` | The pilot plan and rules (`PILOT.md`), case-drafting scripts, OCR text |
| `out/` | Study results; `out/explorer/index.html` is a page for trying "what if" scenarios on the model |
| `HANDOFF.md` | The running work log, including every human decision and its reason |

The code requires Python 3.11 or later, with numpy, scipy, scikit-learn and pydantic:

```bash
pip install numpy scipy scikit-learn pydantic
export PYTHONPATH=src
for t in tests/test_*.py; do python "$t" || break; done
```

To rebuild every page in `out/` from its sources (map data, case records and templates; nothing edits a built page afterwards), and to run the post-hoc Loos check:

```bash
python tools/build_all.py
python tools/sensitivity.py
```

To redraw the figures in this README from the current data:

```bash
python tools/readme_figures.py
```

Developer documentation, including how to run a coding batch and the studies behind the design, is in [`docs/DEVELOPER.md`](docs/DEVELOPER.md).

## Licence

The code is released under the MIT licence; see [`LICENSE`](LICENSE). The coded case data in `data/` and `cache/accepted/` are released under CC BY 4.0. The quoted source text is from Crown publications whose copyright has expired.
