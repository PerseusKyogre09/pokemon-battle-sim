"""
Battle Side state (team roster, active slot, side conditions, slot conditions).

Derived from Pokémon Showdown `sim/side.ts` (MIT License)
Upstream commit: 3d04c821e98f0eb57591433cd517e0a25963319e
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SideConditionState:
    id: str
    layers: int = 1
    duration: Optional[int] = None
    source: Any = None
    data: Dict[str, Any] = field(default_factory=dict)


class BattleSide:
    """Represents one player's side of the field in a singles battle."""

    def __init__(self, side_id: str, name: str, team: Optional[List[Any]] = None) -> None:
        self.id = side_id  # "p1" | "p2"
        self.name = name
        self.pokemon: List[Any] = list(team) if team else []
        self.active: Optional[Any] = self.pokemon[0] if self.pokemon else None
        self.side_conditions: Dict[str, SideConditionState] = {}
        self.slot_conditions: Dict[str, SideConditionState] = {}
        self.fainted_this_turn: bool = False
        self.fainted_last_turn: bool = False
        self.has_mega_evolved: bool = False

        for idx, mon in enumerate(self.pokemon):
            mon.side = self
            mon.position = idx

    @property
    def pokemon_left(self) -> int:
        return sum(1 for mon in self.pokemon if not mon.fainted)

    def has_available_switch(self) -> bool:
        return any(mon is not self.active and not mon.fainted for mon in self.pokemon)

    def add_side_condition(
        self,
        condition_id: str,
        *,
        source: Any = None,
        duration: Optional[int] = None,
        max_layers: int = 1,
    ) -> bool:
        cid = condition_id.lower().replace(" ", "").replace("-", "")
        existing = self.side_conditions.get(cid)
        if existing:
            if existing.layers < max_layers:
                existing.layers += 1
                return True
            return False
        self.side_conditions[cid] = SideConditionState(
            id=cid, layers=1, duration=duration, source=source
        )
        return True

    def get_side_condition(self, condition_id: str) -> Optional[SideConditionState]:
        cid = condition_id.lower().replace(" ", "").replace("-", "")
        return self.side_conditions.get(cid)

    def remove_side_condition(self, condition_id: str) -> bool:
        cid = condition_id.lower().replace(" ", "").replace("-", "")
        return self.side_conditions.pop(cid, None) is not None

    def tick_side_conditions(self) -> List[str]:
        """Decrement duration-based side conditions (Reflect, Light Screen, Tailwind, etc.)."""
        expired: List[str] = []
        for cid in list(self.side_conditions.keys()):
            state = self.side_conditions[cid]
            if state.duration is not None:
                state.duration -= 1
                if state.duration <= 0:
                    expired.append(cid)
                    del self.side_conditions[cid]
        return expired
