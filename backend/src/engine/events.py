"""
Priority-ordered Battle Event Dispatcher.

Derived from Pokémon Showdown `sim/battle.ts` (`runEvent`, `singleEvent`, `findEventHandlers`) (MIT License)
Upstream commit: 3d04c821e98f0eb57591433cd517e0a25963319e
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


EventCallback = Callable[["BattleEvent"], Any]


@dataclass
class BattleEvent:
    """Mutable context passed through all handlers for a single battle event."""

    name: str
    battle: Any
    target: Any = None
    source: Any = None
    effect: Any = None
    relay_var: Any = None
    cancelled: bool = False
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EventHandler:
    """Registered handler with Showdown-compatible ordering keys."""

    event_name: str
    callback: EventCallback
    effect_id: str = ""
    order: int = 0
    priority: int = 0
    sub_order: int = 0
    speed: float = 0.0
    once: bool = False


class EventDispatcher:
    """
    Central event bus supporting Showdown-style handler ordering:
    1. `order` ascending (lower runs first; 0 means default)
    2. `priority` descending (higher runs first)
    3. `speed` descending (faster Pokémon runs first)
    4. `sub_order` ascending (tie-breaker)
    """

    def __init__(self) -> None:
        self._handlers: Dict[str, List[EventHandler]] = {}

    def register(
        self,
        event_name: str,
        callback: EventCallback,
        *,
        effect_id: str = "",
        order: int = 0,
        priority: int = 0,
        sub_order: int = 0,
        speed: float = 0.0,
        once: bool = False,
    ) -> EventHandler:
        handler = EventHandler(
            event_name=event_name,
            callback=callback,
            effect_id=effect_id,
            order=order,
            priority=priority,
            sub_order=sub_order,
            speed=speed,
            once=once,
        )
        self._handlers.setdefault(event_name, []).append(handler)
        return handler

    def unregister(self, handler: EventHandler) -> None:
        handlers = self._handlers.get(handler.event_name)
        if handlers and handler in handlers:
            handlers.remove(handler)

    def clear(self, event_name: Optional[str] = None) -> None:
        if event_name is None:
            self._handlers.clear()
        else:
            self._handlers.pop(event_name, None)

    def run_event(
        self,
        event_name: str,
        battle: Any,
        *,
        target: Any = None,
        source: Any = None,
        effect: Any = None,
        relay_var: Any = None,
        extra_handlers: Optional[List[EventHandler]] = None,
    ) -> BattleEvent:
        event = BattleEvent(
            name=event_name,
            battle=battle,
            target=target,
            source=source,
            effect=effect,
            relay_var=relay_var,
        )
        handlers = list(self._handlers.get(event_name, []))
        if extra_handlers:
            handlers.extend(extra_handlers)

        # Sort by Showdown precedence: order asc, priority desc, speed desc, sub_order asc
        handlers.sort(key=lambda h: (h.order, -h.priority, -h.speed, h.sub_order))

        to_remove: List[EventHandler] = []
        for handler in handlers:
            result = handler.callback(event)
            if handler.once:
                to_remove.append(handler)
            if result is not None:
                event.relay_var = result
            if event.cancelled:
                break

        for handler in to_remove:
            self.unregister(handler)

        return event
