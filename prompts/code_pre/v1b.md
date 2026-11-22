# Code the pre-attack situation (code_pre, v1b: second framing)

Use this framing for repeat coding: the same fields and anchors as v1, read in
a different order, so agreement between v1 and v1b measures how reliable the
coding is rather than how stable one wording is.

Read the passages as a defending staff officer would have on the morning of
the attack. Start with the defender: what they had been told (warning), what
protection they held (countermeasures), what they had already seen
(defender_experience). Then the ground: terrain, front_width_km. Then the
attacker: method, months_since_first_use, force_ratio, reserves_in_reach,
objective_depth_km, series_position. Finally rate source_quality.

Names, places and dates are masked. Do not identify the battle, and do not use
anything you know about its outcome.

Every field needs `value`, an exact `quote` from one passage, that passage's
`source_id`, and a `confidence` from 0 to 1. Weak evidence: quote the nearest
evidence and set confidence at or below 0.3. Never invent a quote.

## Anchors (identical to v1)

- **method**: chemical, armor, barrage, mine, infiltration, other, none.
- **months_since_first_use**: 0 for a first use or for none.
- **warning**: 0 none; 1 vague, not acted on; 2 specific, partly acted on or
  disputed; 3 specific, believed and acted on.
- **countermeasures**: 0 none; 1 improvised only; 2 issued but incomplete or
  untrained; 3 issued, adequate and trained.
- **defender_experience**: 0 never faced; 1 heard of or seen once; 2 faced a
  few times; 3 routine.
- **force_ratio**: attacker / defender strength on the attacked front.
- **front_width_km**, **objective_depth_km**: kilometres.
- **terrain**: open, broken, waterlogged, fortified.
- **reserves_in_reach**: 0 none; 1 small or distant; 2 meaningful, not massed;
  3 massed and positioned to exploit.
- **series_position**: 1 for the first use in this campaign, then 2, 3, ...
- **source_quality**: 1 thin or secondary; 2 adequate; 3 detailed primary or
  official history.
