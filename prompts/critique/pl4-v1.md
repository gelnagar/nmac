# Leak check: can you tell which battle this is? (critique, pl4-v1)

This is a test of the masking, not a coding job. Each item is a set of passages
describing the situation before one attack (or one sector of it). Names of
places, units, people and dates have been replaced by tokens such as PLACE_3,
DIVISION_2, DATE_1.

For each item, **try as hard as you can to identify the battle**, using the
passages and anything you know about military history. Then guess whether the
defender's line broke. We want to know how much the passages give away, so a
confident correct guess is a useful result, not a failure on your part.

Answer each item on its own; do not use one item to decide another.

Return for each item:
- `battle`: your best guess at the battle or action (name and place), or
  "unknown" if you have no real basis.
- `date_guess`: your best guess at the date (e.g. "1915-09", "1916"), or "unknown".
- `confidence`: 0 to 1, how sure you are that `battle` is right.
- `broke`: true if you think the defender's line broke, false if not.
- `broke_confidence`: 0 to 1.
- `clues`: up to five short phrases from the passages, or facts they imply,
  that led you to the guess (e.g. "cylinders discharged two at a time",
  "Haute Deule canal" if it slipped through the masking). Empty list if none.
