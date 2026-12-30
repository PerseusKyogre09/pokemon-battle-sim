"""
Canonical BattlePokemon state.

Derived from Pokémon Showdown `sim/pokemon.ts` (MIT License)
Upstream commit: 3d04c821e98f0eb57591433cd517e0a25963319e
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


STAT_KEYS = ("hp", "atk", "def", "spa", "spd", "spe")
BOOST_KEYS = ("atk", "def", "spa", "spd", "spe", "accuracy", "evasion")

NATURES: Dict[str, Tuple[Optional[str], Optional[str]]] = {
    "Hardy": (None, None), "Lonely": ("atk", "def"), "Brave": ("atk", "spe"),
    "Adamant": ("atk", "spa"), "Naughty": ("atk", "spd"),
    "Bold": ("def", "atk"), "Docile": (None, None), "Relaxed": ("def", "spe"),
    "Impish": ("def", "spa"), "Lax": ("def", "spd"),
    "Timid": ("spe", "atk"), "Hasty": ("spe", "def"), "Serious": (None, None),
    "Jolly": ("spe", "spa"), "Naive": ("spe", "spd"),
    "Modest": ("spa", "atk"), "Mild": ("spa", "def"), "Quiet": ("spa", "spe"),
    "Bashful": (None, None), "Rash": ("spa", "spd"),
    "Calm": ("spd", "atk"), "Gentle": ("spd", "def"), "Sassy": ("spd", "spe"),
    "Careful": ("spd", "spa"), "Quirky": (None, None),
}


@dataclass
class MoveSlot:
    id: str
    name: str
    pp: int
    max_pp: int
    disabled: bool = False


@dataclass
class VolatileState:
    id: str
    duration: Optional[int] = None
    source: Any = None
    data: Dict[str, Any] = field(default_factory=dict)


class BattlePokemon:
    """Canonical in-battle Pokémon state matching Showdown's Pokemon lifecycle."""

    def __init__(
        self,
        species: str,
        types: List[str],
        base_stats: Dict[str, int],
        *,
        level: int = 100,
        evs: Optional[Dict[str, int]] = None,
        ivs: Optional[Dict[str, int]] = None,
        nature: str = "Hardy",
        ability: str = "",
        item: str = "",
        moves: Optional[List[MoveSlot]] = None,
        nickname: Optional[str] = None,
        gender: str = "N",
        shiny: bool = False,
    ) -> None:
        self.species = species
        self.name = nickname or species
        self.types = [t.lower() for t in types]
        self.base_stats = self._normalize_stats(base_stats, default=100)
        self.level = level
        self.evs = self._normalize_stats(evs or {}, default=0)
        self.ivs = self._normalize_stats(ivs or {}, default=31)
        self.nature = nature if nature in NATURES else "Hardy"
        self.ability = ability.lower().replace(" ", "").replace("-", "")
        self.base_ability = self.ability
        self.item = item.lower().replace(" ", "").replace("-", "")
        self.move_slots: List[MoveSlot] = list(moves) if moves else []
        self.gender = gender
        self.shiny = shiny

        self.side: Any = None
        self.position: int = 0
        self.is_active: bool = False
        self.fainted: bool = False

        # Track turns on field for Fake Out / First Impression / Speed Boost
        self.active_turns: int = 0
        self.active_move_actions: int = 0
        self.previously_switched_in: bool = False
        self.last_move_id: Optional[str] = None

        # Major status & volatiles
        self.status: Optional[str] = None  # brn | par | psn | tox | slp | frz
        self.status_state: Dict[str, Any] = {}
        self.volatiles: Dict[str, VolatileState] = {}

        # Stat boosts (-6 to +6)
        self.boosts: Dict[str, int] = {k: 0 for k in BOOST_KEYS}

        # Calculate canonical Gen 3+ stats
        self.stored_stats: Dict[str, int] = {}
        self.max_hp: int = 1
        self._recalculate_stats()
        self.hp: int = self.max_hp

    @staticmethod
    def _normalize_stats(raw: Dict[str, int], default: int) -> Dict[str, int]:
        aliases = {
            "hp": "hp",
            "atk": "atk", "attack": "atk",
            "def": "def", "defense": "def",
            "spa": "spa", "special_attack": "spa", "spAtk": "spa",
            "spd": "spd", "special_defense": "spd", "spDef": "spd",
            "spe": "spe", "speed": "spe",
        }
        result = {k: default for k in STAT_KEYS}
        for k, v in raw.items():
            norm = aliases.get(k, aliases.get(k.lower()))
            if norm:
                result[norm] = int(v)
        return result

    def _recalculate_stats(self) -> None:
        if self.species.lower() == "shedinja":
            self.max_hp = 1
        else:
            base = self.base_stats["hp"]
            iv = self.ivs["hp"]
            ev = self.evs["hp"]
            self.max_hp = ((2 * base + iv + (ev // 4)) * self.level) // 100 + self.level + 10

        plus, minus = NATURES.get(self.nature, (None, None))
        for stat in ("atk", "def", "spa", "spd", "spe"):
            base = self.base_stats[stat]
            iv = self.ivs[stat]
            ev = self.evs[stat]
            val = ((2 * base + iv + (ev // 4)) * self.level) // 100 + 5
            if plus == stat:
                val = (val * 110) // 100
            elif minus == stat:
                val = (val * 90) // 100
            self.stored_stats[stat] = max(1, val)

    def get_stat(self, stat: str, *, unboosted: bool = False, ignore_negative: bool = False, ignore_positive: bool = False) -> int:
        val = self.stored_stats[stat]
        if not unboosted:
            stage = self.boosts.get(stat, 0)
            if ignore_negative and stage < 0:
                stage = 0
            if ignore_positive and stage > 0:
                stage = 0
            if stage > 0:
                val = (val * (2 + stage)) // 2
            elif stage < 0:
                val = (val * 2) // (2 - stage)
        return max(1, val)

    def boost_by(self, stat: str, delta: int) -> int:
        if stat not in self.boosts:
            return 0
        old = self.boosts[stat]
        new = max(-6, min(6, old + delta))
        self.boosts[stat] = new
        return new - old

    def clear_boosts(self) -> None:
        for k in self.boosts:
            self.boosts[k] = 0

    def add_volatile(self, volatile_id: str, *, duration: Optional[int] = None, source: Any = None, data: Optional[Dict[str, Any]] = None) -> bool:
        vid = volatile_id.lower().replace(" ", "").replace("-", "")
        if vid in self.volatiles:
            return False
        self.volatiles[vid] = VolatileState(id=vid, duration=duration, source=source, data=dict(data or {}))
        return True

    def remove_volatile(self, volatile_id: str) -> bool:
        vid = volatile_id.lower().replace(" ", "").replace("-", "")
        return self.volatiles.pop(vid, None) is not None

    def has_volatile(self, volatile_id: str) -> bool:
        vid = volatile_id.lower().replace(" ", "").replace("-", "")
        return vid in self.volatiles

    def is_grounded(self) -> bool:
        if "flying" in self.types:
            return False
        if self.ability == "levitate":
            return False
        if self.item == "airballoon":
            return False
        return True

    def on_switch_in(self) -> None:
        self.is_active = True
        self.active_turns = 0
        self.active_move_actions = 0
        self.previously_switched_in = True

    def on_switch_out(self) -> None:
        self.is_active = False
        self.active_turns = 0
        self.active_move_actions = 0
        self.clear_boosts()
        self.volatiles.clear()
        self.last_move_id = None
        if self.status == "tox":
            self.status_state["stage"] = 0
