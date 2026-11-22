"""A case base: everything the models, the case space and the brief need, in
one place, from either real Case records or a synthetic demo.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

from .models import Obs
from .schema import Case, case_features


@dataclass
class CaseBase:
    ids: list[str]
    names: list[str]
    dates: list[date]
    campaigns: np.ndarray
    fame: np.ndarray
    kinds: list[str]
    rows: list[dict]
    obs: Obs
    synthetic: bool = False
    attacks: list[str] | None = None   # attack id per row; sector rows share one

    def __post_init__(self) -> None:
        if self.attacks is None:
            self.attacks = list(self.ids)

    def __len__(self) -> int:
        return len(self.ids)

    def index(self, case_id: str) -> int:
        return self.ids.index(case_id)

    def without(self, i: int) -> "CaseBase":
        """Drop row i and every other sector row of the same attack, so a
        brief's check against what happened is not fitted on its siblings."""
        drop = self.attacks[i]
        return self._keep([j for j in range(len(self)) if self.attacks[j] != drop])

    def _keep(self, keep: list[int]) -> "CaseBase":
        cr = self.obs.casualty_ratio
        return CaseBase([self.ids[j] for j in keep], [self.names[j] for j in keep],
                        [self.dates[j] for j in keep], self.campaigns[keep],
                        self.fame[keep], [self.kinds[j] for j in keep],
                        [self.rows[j] for j in keep],
                        Obs(self.obs.depth_km[keep], self.obs.broke[keep],
                            self.obs.exploited[keep], None if cr is None else cr[keep]),
                        self.synthetic, [self.attacks[j] for j in keep])

    @classmethod
    def from_cases(cls, cases: list[Case]) -> "CaseBase":
        if not cases:
            raise ValueError("no cases; run assembly first, or use the demo case base")
        o = [c.outcomes for c in cases]
        cr = [x.casualty_ratio.value if x.casualty_ratio else np.nan for x in o]
        camps = {c: i for i, c in enumerate(dict.fromkeys(c.campaign_id for c in cases))}
        return cls(
            ids=[c.case_id for c in cases], names=[c.name for c in cases],
            dates=[c.date for c in cases],
            campaigns=np.array([camps[c.campaign_id] for c in cases]),
            fame=np.array([c.fame for c in cases]),
            kinds=[c.kind for c in cases],
            rows=[case_features(c) for c in cases],
            obs=Obs(np.array([x.depth_km.value for x in o], float),
                    np.array([x.broke.value for x in o]),
                    np.array([x.exploited.value for x in o]),
                    None if np.isnan(cr).any() else np.array(cr, float)),
            attacks=[c.attack for c in cases],
        )

    @classmethod
    def demo(cls, n: int = 120, seed: int = 0, sectors: int = 1) -> "CaseBase":
        """Synthetic Western Front case base, generated from the model with
        the recovery study's true parameters. Every name says DEMO. With
        sectors > 1, each attack is split into that many sector rows."""
        from .recovery import synthesize, synthesize_sectors
        rng = np.random.default_rng(seed)
        data = (synthesize(n, "decay", rng, p_flip=0.15) if sectors == 1 else
                synthesize_sectors(n, "decay", rng, sectors, p_flip=0.15))
        first = date(1915, 1, 1).toordinal()
        span = date(1918, 6, 30).toordinal() - first
        n_camp = int(data.groups.max()) + 1
        starts = np.sort(rng.integers(0, span, n_camp))
        ids, names, dates, kinds, attacks = [], [], [], [], []
        sector_no: dict[str, int] = {}
        for r, g in zip(data.rows_coded, data.groups):
            k = r["series_position"]            # attack number within the campaign
            attack = f"demo-c{g:02d}-a{k}"
            s = sector_no.get(attack, 0) + 1
            sector_no[attack] = s
            novel = r["method"] != "none"
            label = f"DEMO campaign {g}, attack {k}" + (f", sector {s}" if sectors > 1 else "")
            ids.append(attack + (f"-s{s}" if sectors > 1 else ""))
            names.append(label + (f" ({r['method']})" if novel else ""))
            dates.append(date.fromordinal(first + int(starts[g]) + 21 * (k - 1)))
            kinds.append("novel" if novel else "control")
            attacks.append(attack)
        return cls(ids, names, dates, np.asarray(data.groups),
                   rng.integers(1, 4, len(ids)), kinds, data.rows_coded, data.obs,
                   synthetic=True, attacks=attacks)
