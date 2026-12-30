"""
Battle Field state (weather, terrain, pseudo-weathers).

Derived from Pokémon Showdown `sim/field.ts` (MIT License)
Upstream commit: 3d04c821e98f0eb57591433cd517e0a25963319e
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional


STRONG_WEATHERS = frozenset({"primordialsea", "desolateland", "deltastream"})


@dataclass
class ConditionState:
    id: str
    source: Any = None
    duration: Optional[int] = None
    data: Dict[str, Any] = field(default_factory=dict)


class Field:
    """Tracks global battlefield conditions: weather, terrain, and pseudo-weathers."""

    def __init__(self) -> None:
        self.weather: Optional[ConditionState] = None
        self.terrain: Optional[ConditionState] = None
        self.pseudo_weather: Dict[str, ConditionState] = {}

    @property
    def weather_id(self) -> str:
        return self.weather.id if self.weather else ""

    @property
    def terrain_id(self) -> str:
        return self.terrain.id if self.terrain else ""

    def set_weather(self, weather_id: str, source: Any = None, duration: Optional[int] = 5) -> bool:
        weather_id = weather_id.lower().replace(" ", "").replace("-", "")
        if not weather_id or weather_id == "none":
            return self.clear_weather()

        if self.weather and self.weather.id in STRONG_WEATHERS and weather_id not in STRONG_WEATHERS:
            return False

        if self.weather and self.weather.id == weather_id:
            return False

        self.weather = ConditionState(
            id=weather_id,
            source=source,
            duration=None if weather_id in STRONG_WEATHERS else duration,
        )
        return True

    def clear_weather(self) -> bool:
        if not self.weather:
            return False
        self.weather = None
        return True

    def set_terrain(self, terrain_id: str, source: Any = None, duration: Optional[int] = 5) -> bool:
        terrain_id = terrain_id.lower().replace(" ", "").replace("-", "")
        if not terrain_id or terrain_id == "none":
            return self.clear_terrain()

        if self.terrain and self.terrain.id == terrain_id:
            return False

        self.terrain = ConditionState(id=terrain_id, source=source, duration=duration)
        return True

    def clear_terrain(self) -> bool:
        if not self.terrain:
            return False
        self.terrain = None
        return True

    def add_pseudo_weather(self, pw_id: str, source: Any = None, duration: Optional[int] = 5) -> bool:
        pw_id = pw_id.lower().replace(" ", "").replace("-", "")
        if pw_id in self.pseudo_weather:
            return False
        self.pseudo_weather[pw_id] = ConditionState(id=pw_id, source=source, duration=duration)
        return True

    def remove_pseudo_weather(self, pw_id: str) -> bool:
        pw_id = pw_id.lower().replace(" ", "").replace("-", "")
        return self.pseudo_weather.pop(pw_id, None) is not None

    def tick_durations(self) -> Dict[str, Any]:
        """Decrement active weather/terrain/pseudo-weather durations at end of turn."""
        expired: Dict[str, Any] = {"weather": None, "terrain": None, "pseudo_weather": []}

        if self.weather and self.weather.duration is not None:
            self.weather.duration -= 1
            if self.weather.duration <= 0:
                expired["weather"] = self.weather.id
                self.weather = None

        if self.terrain and self.terrain.duration is not None:
            self.terrain.duration -= 1
            if self.terrain.duration <= 0:
                expired["terrain"] = self.terrain.id
                self.terrain = None

        for pw_id in list(self.pseudo_weather.keys()):
            state = self.pseudo_weather[pw_id]
            if state.duration is not None:
                state.duration -= 1
                if state.duration <= 0:
                    expired["pseudo_weather"].append(pw_id)
                    del self.pseudo_weather[pw_id]

        return expired
