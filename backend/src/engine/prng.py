"""
Showdown-compatible 64-bit LCG PRNG.

Derived from Pokémon Showdown `sim/prng.ts` (MIT License)
Upstream commit: 3d04c821e98f0eb57591433cd517e0a25963319e
"""

from __future__ import annotations

import secrets
from typing import Sequence, Tuple, TypeVar

T = TypeVar("T")

PRNGSeed = Tuple[int, int, int, int]

# Gen 5+ 64-bit LCG constants from Pokémon Showdown sim/prng.ts
_LCG_MULTIPLIER = 0x5D588B656C078965
_LCG_INCREMENT = 0x0000000000269EC3
_MASK_64 = (1 << 64) - 1
_MASK_32 = (1 << 32) - 1
_MASK_16 = 0xFFFF


class PRNG:
    """Deterministic 64-bit Linear Congruential Generator matching Showdown's PRNG."""

    def __init__(self, seed: PRNGSeed | None = None):
        if seed is None:
            seed = self.generate_seed()
        if len(seed) != 4:
            raise ValueError(f"PRNG seed must be a 4-tuple of 16-bit ints, got {seed!r}")
        self.starting_seed: PRNGSeed = tuple(int(x) & _MASK_16 for x in seed)  # type: ignore[assignment]
        self._state: int = self._seed_to_int(self.starting_seed)

    @staticmethod
    def generate_seed() -> PRNGSeed:
        return (
            secrets.randbelow(0x10000),
            secrets.randbelow(0x10000),
            secrets.randbelow(0x10000),
            secrets.randbelow(0x10000),
        )

    @staticmethod
    def _seed_to_int(seed: PRNGSeed) -> int:
        return ((seed[0] & _MASK_16) << 48) | ((seed[1] & _MASK_16) << 32) | ((seed[2] & _MASK_16) << 16) | (seed[3] & _MASK_16)

    @property
    def seed(self) -> PRNGSeed:
        return (
            (self._state >> 48) & _MASK_16,
            (self._state >> 32) & _MASK_16,
            (self._state >> 16) & _MASK_16,
            self._state & _MASK_16,
        )

    def clone(self) -> "PRNG":
        cloned = PRNG(self.seed)
        cloned.starting_seed = self.starting_seed
        return cloned

    def _next_frame(self) -> int:
        """Advance state by 1 frame and return the upper 32 bits."""
        self._state = (self._state * _LCG_MULTIPLIER + _LCG_INCREMENT) & _MASK_64
        return (self._state >> 32) & _MASK_32

    def random(self, from_val: int | None = None, to_val: int | None = None) -> float | int:
        """
        Showdown `PRNG.random(from?, to?)`:
        - No args: float in [0, 1)
        - 1 arg (from_val): int in [0, from_val)
        - 2 args (from_val, to_val): int in [from_val, to_val)
        """
        result = self._next_frame()
        if from_val is None:
            return result / (1 << 32)
        if to_val is None:
            return (result * from_val) >> 32
        return ((result * (to_val - from_val)) >> 32) + from_val

    def random_chance(self, numerator: int, denominator: int) -> bool:
        """Return True with probability numerator / denominator."""
        if numerator <= 0:
            return False
        if numerator >= denominator:
            return True
        return int(self.random(denominator)) < numerator

    def sample(self, items: Sequence[T]) -> T:
        """Return a uniformly random element from a non-empty sequence."""
        if not items:
            raise ValueError("Cannot sample from an empty sequence")
        return items[int(self.random(len(items)))]

    def shuffle(self, items: list[T]) -> list[T]:
        """Fisher-Yates shuffle in-place matching Showdown's PRNG.shuffle."""
        for i in range(len(items) - 1, 0, -1):
            j = int(self.random(i + 1))
            items[i], items[j] = items[j], items[i]
        return items
