"""
Canonical Battle and BattleState container.

Derived from Pokémon Showdown `sim/battle.ts` & `sim/state.ts` (MIT License)
Upstream commit: 3d04c821e98f0eb57591433cd517e0a25963319e
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .events import EventDispatcher
from .field import Field
from .generation import GEN9_NATDEX_SINGLES, GenerationRules
from .prng import PRNG, PRNGSeed
from .queue import BattleQueue
from .side import BattleSide


@dataclass
class BattleState:
    """Serializable snapshot of the canonical battle state."""

    turn: int = 0
    started: bool = False
    ended: bool = False
    winner: Optional[str] = None
    weather: str = ""
    terrain: str = ""
    seed: Optional[PRNGSeed] = None
    log: List[Dict[str, Any]] = field(default_factory=list)


class Battle:
    """
    Root battle coordinator owning PRNG, GenerationRules, Field, Sides,
    BattleQueue, EventDispatcher, and authoritative battle log.
    """

    def __init__(
        self,
        *,
        rules: GenerationRules = GEN9_NATDEX_SINGLES,
        seed: Optional[PRNGSeed] = None,
        p1_name: str = "Player",
        p2_name: str = "Opponent",
        p1_team: Optional[List[Any]] = None,
        p2_team: Optional[List[Any]] = None,
    ) -> None:
        self.rules = rules
        self.prng = PRNG(seed)
        self.field = Field()
        self.events = EventDispatcher()
        self.queue = BattleQueue(self.prng)

        self.p1 = BattleSide("p1", p1_name, p1_team)
        self.p2 = BattleSide("p2", p2_name, p2_team)
        self.sides: Tuple[BattleSide, BattleSide] = (self.p1, self.p2)

        self.turn: int = 0
        self.started: bool = False
        self.ended: bool = False
        self.winner: Optional[str] = None
        self.log: List[Dict[str, Any]] = []

    def add_log(self, event_type: str, **payload: Any) -> Dict[str, Any]:
        entry = {"type": event_type, "turn": self.turn, **payload}
        self.log.append(entry)
        return entry

    def start(self) -> None:
        if self.started:
            return
        self.started = True
        self.turn = 1
        for side in self.sides:
            if side.active is not None:
                side.active.on_switch_in()
                self.add_log("switch", side=side.id, pokemon=side.active.name)
        self.events.run_event("BattleStart", self)

    def get_opponent_side(self, side: BattleSide) -> BattleSide:
        return self.p2 if side is self.p1 else self.p1

    def check_win(self) -> Optional[str]:
        p1_lost = self.p1.pokemon_left == 0
        p2_lost = self.p2.pokemon_left == 0
        if p1_lost and p2_lost:
            self.ended = True
            self.winner = "draw"
        elif p1_lost:
            self.ended = True
            self.winner = self.p2.name
        elif p2_lost:
            self.ended = True
            self.winner = self.p1.name
        return self.winner

    def snapshot(self) -> BattleState:
        return BattleState(
            turn=self.turn,
            started=self.started,
            ended=self.ended,
            winner=self.winner,
            weather=self.field.weather_id,
            terrain=self.field.terrain_id,
            seed=self.prng.seed,
            log=list(self.log),
        )
