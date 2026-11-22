"""Two fictional example cases for trying the AI-worker loop end to end.
Everything here is invented: units, places, people and figures. The cases are
marked FICTIONAL and must not enter a real case base.
"""
from __future__ import annotations

import json
from pathlib import Path

CASES = {
    "example-gas-first-use": {
        "names": "UNIT: 41st (Fictional) Division\nUNIT: Vierhoek Brigade\n"
                 "PLACE: Kastelburg Ridge\nPLACE: Vierhoek\nPERSON: General Ardell\n",
        "pre": ("source_id: fictional-history-vol2-p88\n"
                "FICTIONAL EXAMPLE. On 9 March 1916 the 41st (Fictional) Division held "
                "a quiet sector of about 6 km below Kastelburg Ridge, on open, gently "
                "rising ground. A prisoner taken a week earlier spoke of cylinders "
                "being dug in, but corps headquarters judged the report unreliable and "
                "no action was taken. The troops had no respirators of any kind and had "
                "never encountered gas. Opposite them the attackers had massed roughly "
                "three battalions for every two of the defence. General Ardell's orders "
                "set the first objective at Vierhoek, about 3 km away, and no reserves "
                "were placed behind the assault to exploit beyond it. This was the "
                "first time the method had been used anywhere."),
        "outcome": ("source_id: fictional-history-vol2-p95\n"
                    "FICTIONAL EXAMPLE. The cloud reached the line within minutes and the "
                    "defenders abandoned their trenches along most of the attacked front. "
                    "The attackers advanced to Vierhoek, about 3 km, and dug in. With no "
                    "reserves at hand they made no attempt to push on, and by evening the "
                    "gap had been sealed by a scratch force from the neighbouring brigade. "
                    "Attacking casualties were roughly a third of the defenders'."),
        "meta": {"name": "FICTIONAL: gas first use at Kastelburg Ridge",
                 "date": "1916-03-09", "campaign_id": "fictional-kastelburg-1916",
                 "series_id": "fictional-kastelburg-gas", "kind": "novel", "fame": 1,
                 "what_is_new": "Chlorine released from cylinders on a wide front."},
    },
    "example-control": {
        "names": "UNIT: 12th (Fictional) Division\nPLACE: Morlaix Wood\n",
        "pre": ("source_id: fictional-war-diary-12div-1916-04\n"
                "FICTIONAL EXAMPLE. On 2 April 1916 the 12th (Fictional) Division "
                "attacked Morlaix Wood after a four-day bombardment of the ordinary "
                "kind. No new weapon or technique was used. The front was about 2 km "
                "wide through broken, wooded ground. The attackers had perhaps twice "
                "the defenders' strength, with one brigade in reserve some distance "
                "back. The objective lay 1.5 km beyond the start line. Sources are a "
                "war diary and a short divisional history."),
        "outcome": ("source_id: fictional-war-diary-12div-1916-04b\n"
                    "FICTIONAL EXAMPLE. The leading waves took the edge of the wood but "
                    "were held by machine guns in the second line. The line did not "
                    "break. By nightfall the division held a strip roughly 400 metres "
                    "deep. Casualties among the attackers were about three times those "
                    "of the defence."),
        "meta": {"name": "FICTIONAL: ordinary attack on Morlaix Wood",
                 "date": "1916-04-02", "campaign_id": "fictional-morlaix-1916",
                 "kind": "control", "matched_to": "example-gas-first-use", "fame": 1},
    },
}


def write_examples(root: str | Path) -> dict:
    root = Path(root)
    written = []
    for cid, c in CASES.items():
        d = root / "sources" / cid
        (d / "pre").mkdir(parents=True, exist_ok=True)
        (d / "outcome").mkdir(parents=True, exist_ok=True)
        (d / "names.txt").write_text(c["names"], encoding="utf-8")
        (d / "pre" / "01.md").write_text(c["pre"] + "\n", encoding="utf-8")
        (d / "outcome" / "01.md").write_text(c["outcome"] + "\n", encoding="utf-8")
        m = root / "data" / "meta"
        m.mkdir(parents=True, exist_ok=True)
        (m / f"{cid}.json").write_text(json.dumps(c["meta"], indent=2), encoding="utf-8")
        written.append(cid)
    return {"cases": written,
            "next": "python -m nmac.cli jobs build --kind code_pre, then --kind "
                    "code_outcome, then ask a Claude Code session to follow WORKER.md"}
