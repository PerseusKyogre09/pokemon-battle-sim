"""
Canonical generation and format configuration.

Prevents accidental mixing of mechanics across generations.
Default format: Gen 9 Singles (with explicit format flags for Mega Evolution / Primal Reversion
to match the project's Gen 9 National Dex feature set).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class GenerationRules:
    """Immutable ruleset for a specific Pokémon generation and battle format."""

    gen: int = 9
    format_id: str = "gen9nationaldex"
    game_type: str = "singles"  # "singles" | "doubles"
    default_level: int = 100
    max_team_size: int = 6

    # Format-level gimmick flags (never mixed silently)
    allow_mega_evolution: bool = True
    allow_primal_reversion: bool = True
    allow_terastallization: bool = False

    # Core Gen 9 mechanics constants (Showdown Gen 9 reference)
    burn_damage_fraction: Tuple[int, int] = (1, 16)
    paralysis_speed_multiplier: float = 0.5
    paralysis_full_chance: Tuple[int, int] = (1, 4)
    freeze_thaw_chance: Tuple[int, int] = (1, 5)
    sleep_turns_range: Tuple[int, int] = (1, 3)
    crit_multiplier: float = 1.5
    crit_ratios: Tuple[int, ...] = (24, 8, 2, 1)  # Stage 0, 1, 2, 3+
    confusion_self_hit_chance: Tuple[int, int] = (1, 3)  # Gen 7+ is 33%
    weather_default_turns: int = 5
    terrain_default_turns: int = 5
    snow_replaces_hail: bool = True  # Gen 9 Snow: +50% Ice Def, no chip damage
    multihit_2_to_5_weights: Tuple[Tuple[int, int], ...] = (
        (2, 35),
        (3, 35),
        (4, 15),
        (5, 15),
    )

    def __post_init__(self) -> None:
        if self.gen != 9:
            raise ValueError(
                f"Only Generation 9 rules are currently implemented (got gen={self.gen}). "
                "Add an explicit GenerationRules preset before enabling other generations."
            )
        if self.game_type != "singles":
            raise ValueError(f"Only singles format is currently supported (got {self.game_type!r}).")


GEN9_NATDEX_SINGLES = GenerationRules(
    gen=9,
    format_id="gen9nationaldex",
    game_type="singles",
    allow_mega_evolution=True,
    allow_primal_reversion=True,
    allow_terastallization=False,
)

GEN9_STANDARD_SINGLES = GenerationRules(
    gen=9,
    format_id="gen9ou",
    game_type="singles",
    allow_mega_evolution=False,
    allow_primal_reversion=False,
    allow_terastallization=False,
)
