# Pokémon Showdown → Python Battle Engine Port

## 1. Purpose & Non-Goals

This document tracks the incremental rebuild of the Pokémon Battle Simulator's battle engine in pure Python (`backend/src/engine/`), using **Pokémon Showdown** as the primary reference implementation.

- **Production is 100% Python:** No Node.js runtime, no Pokémon Showdown subprocess, and no `@smogon/calc` dependency in production.
- **Showdown is the reference oracle:** Showdown is used only for studying mechanics and (in Stage G) development-only differential testing.

---

## 2. Upstream Reference & Licensing / Provenance

- **Upstream Repository:** `https://github.com/smogon/pokemon-showdown`
- **Pinned Reference Commit:** `3d04c821e98f0eb57591433cd517e0a25963319e` (2026-12-27T17:13:52Z)
- **Software License:** Pokémon Showdown is licensed under the **MIT License**:
  > Copyright (c) 2011-2026 Guangcong Luo and other contributors  
  > Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
- **Intellectual Property Distinction:** The MIT license applies strictly to Showdown's simulator software/algorithms. Pokémon species names, moves, abilities, items, types, and sprites remain the intellectual property of Nintendo, Game Freak, and Creatures Inc. This project is a non-commercial fan-made simulator.

---

## 3. Target Generation & Format

- **Canonical Generation:** **Generation 9 (`gen=9`)**
- **Primary Format:** **Gen 9 National Dex Singles (`gen9nationaldex`)** — 1v1 and 6v6 Singles, Level 100 default, Gen 9 core mechanics (Snow +50% Ice Defense, 1/16 Burn, 0.5x Paralysis Speed, 1.5x Crit at 1/24 base, 33% Confusion, Gen 5+ multi-hit 35/35/15/15 weights) with explicit format flags enabling Mega Evolution and Primal Reversion.
- **Standard Gen 9 Preset:** `GEN9_STANDARD_SINGLES` (`gen9ou`) with Mega Evolution and Primal Reversion disabled.
- **No Generation Mixing:** `GenerationRules` enforces explicit generation and format flags; legacy generation mechanics are never silently mixed.

---

## 4. Component Implementation Matrix

Statuses: `Not investigated` | `Investigated` | `Implemented` | `Tested` | `Differentially verified` | `Unsupported`

| Upstream Component | Python Equivalent | Stage | Status | Unit Tests | Differential Verification | Known Differences / Notes |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| `sim/prng.ts` | `backend/src/engine/prng.py` (`PRNG`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Gen 5+ 64-bit LCG (`0x5D588B656C078965`, `0x269EC3`), `random`, `random_chance`, `sample`, `shuffle`. |
| `sim/dex.ts` (gen rules) | `backend/src/engine/generation.py` (`GenerationRules`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Explicit Gen 9 Singles presets (`GEN9_NATDEX_SINGLES`, `GEN9_STANDARD_SINGLES`). |
| `sim/battle.ts` (`runEvent`) | `backend/src/engine/events.py` (`EventDispatcher`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Orders handlers by `(order, -priority, -speed, sub_order)` with cancellation support. |
| `sim/battle-queue.ts` | `backend/src/engine/queue.py` (`BattleQueue`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Action ordering with deterministic PRNG speed tie-breaking. |
| `sim/field.ts` | `backend/src/engine/field.py` (`Field`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Weather, Primal weather lock, terrain, pseudo-weathers, duration ticking. |
| `sim/side.ts` | `backend/src/engine/side.py` (`BattleSide`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Team roster, active slot, layered & timed side conditions. |
| `sim/pokemon.ts` | `backend/src/engine/pokemon.py` (`BattlePokemon`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Canonical Gen 3+ stat formula, boosts, volatiles, grounding, `active_turns`, switch lifecycle. |
| `sim/battle.ts`, `sim/state.ts` | `backend/src/engine/battle.py` (`Battle`, `BattleState`) | A | **Tested** | `tests/test_engine_stage_a.py` | Not yet run | Canonical battle container, turn counter, snapshot, win check. |
| `sim/battle-actions.ts` | *(Stage B)* | B | Investigated | — | — | Move execution, switching, damage calculator, fainting, end-of-turn. |
| `data/conditions.ts` | *(Stage C)* | C | Investigated | — | — | Major statuses, volatiles (incl. Flinch/Fake Out), weather, terrain, hazards, screens. |
| `data/moves.ts` | *(Stage D)* | D | Investigated | — | — | Multi-hit moves, secondary effects, recoil/drain, Protect variants, Counter/Mirror Coat, OHKO. |
| `data/abilities.ts`, `data/items.ts` | *(Stage E)* | E | Investigated | — | — | Ability & item event hooks and interactions. |
| FastAPI Integration & Sessions | *(Stage F)* | F | Not investigated | — | — | Session-isolated FastAPI adapter & frontend event compatibility. |
| Differential Test Harness | *(Stage G)* | G | Not investigated | — | — | Dev-only Showdown comparison harness & legacy engine retirement. |
