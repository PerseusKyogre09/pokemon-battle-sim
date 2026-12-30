"""
Battle Action Queue with Showdown-compatible action ordering.

Derived from Pokémon Showdown `sim/battle-queue.ts` (MIT License)
Upstream commit: 3d04c821e98f0eb57591433cd517e0a25963319e
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, List, Optional


class ActionType(str, Enum):
    START = "start"
    TEAM = "team"
    BEFORE_TURN = "beforeTurn"
    MEGA_EVO = "megaEvo"
    RUN_SWITCH = "runSwitch"
    SWITCH = "switch"
    INSTA_SWITCH = "instaSwitch"
    MOVE = "move"
    RESIDUAL = "residual"


# Default Showdown action order (lower runs first)
ACTION_DEFAULT_ORDER = {
    ActionType.START: 1,
    ActionType.TEAM: 2,
    ActionType.BEFORE_TURN: 3,
    ActionType.SWITCH: 103,
    ActionType.INSTA_SWITCH: 103,
    ActionType.RUN_SWITCH: 101,
    ActionType.MEGA_EVO: 104,
    ActionType.MOVE: 200,
    ActionType.RESIDUAL: 300,
}


@dataclass
class BattleAction:
    choice: ActionType
    pokemon: Any = None
    target: Any = None
    move_id: Optional[str] = None
    switch_index: Optional[int] = None
    order: int = 0
    priority: int = 0
    speed: float = 0.0
    sub_order: int = 0
    prng_tiebreak: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.order == 0:
            self.order = ACTION_DEFAULT_ORDER.get(self.choice, 200)


class BattleQueue:
    """Ordered queue of battle actions resolved each turn."""

    def __init__(self, prng: Any) -> None:
        self._prng = prng
        self._list: List[BattleAction] = []

    def __len__(self) -> int:
        return len(self._list)

    def __bool__(self) -> bool:
        return bool(self._list)

    def clear(self) -> None:
        self._list.clear()

    def add(self, action: BattleAction) -> None:
        self._list.append(action)

    def insert_front(self, action: BattleAction) -> None:
        self._list.insert(0, action)

    def shift(self) -> Optional[BattleAction]:
        if not self._list:
            return None
        return self._list.pop(0)

    def peek(self) -> Optional[BattleAction]:
        return self._list[0] if self._list else None

    def cancel_move(self, pokemon: Any) -> bool:
        before = len(self._list)
        self._list = [
            a for a in self._list if not (a.choice == ActionType.MOVE and a.pokemon is pokemon)
        ]
        return len(self._list) != before

    def sort(self) -> None:
        """
        Sort queued actions by Showdown rules:
        1. order ascending
        2. priority descending
        3. speed descending (ties broken deterministically via PRNG)
        4. sub_order ascending
        """
        for action in self._list:
            action.prng_tiebreak = int(self._prng.random(1 << 30))

        self._list.sort(
            key=lambda a: (
                a.order,
                -a.priority,
                -a.speed,
                a.sub_order,
                a.prng_tiebreak,
            )
        )
