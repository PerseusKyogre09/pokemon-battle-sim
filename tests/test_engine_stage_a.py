import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from src.engine import (
    ActionType,
    Battle,
    BattleAction,
    BattlePokemon,
    BattleQueue,
    BattleSide,
    EventDispatcher,
    Field,
    GEN9_NATDEX_SINGLES,
    GEN9_STANDARD_SINGLES,
    GenerationRules,
    MoveSlot,
    PRNG,
)


class EngineStageATests(unittest.TestCase):
    def test_prng_is_deterministic_and_cloneable(self):
        seed = (1, 2, 3, 4)
        a = PRNG(seed)
        b = PRNG(seed)

        seq_a = [a.random(100) for _ in range(10)]
        seq_b = [b.random(100) for _ in range(10)]
        self.assertEqual(seq_a, seq_b)

        cloned = a.clone()
        self.assertEqual([a.random(1000) for _ in range(5)], [cloned.random(1000) for _ in range(5)])
        self.assertEqual(cloned.starting_seed, seed)

    def test_generation_rules_prevent_accidental_mixing(self):
        self.assertEqual(GEN9_NATDEX_SINGLES.gen, 9)
        self.assertTrue(GEN9_NATDEX_SINGLES.allow_mega_evolution)
        self.assertFalse(GEN9_STANDARD_SINGLES.allow_mega_evolution)

        with self.assertRaises(ValueError):
            GenerationRules(gen=7)

    def test_event_dispatcher_orders_by_order_priority_speed_and_cancels(self):
        bus = EventDispatcher()
        trace = []

        bus.register("ModifyDamage", lambda e: trace.append("slow") or (e.relay_var + 1), priority=0, speed=50)
        bus.register("ModifyDamage", lambda e: trace.append("fast") or (e.relay_var * 2), priority=0, speed=200)
        bus.register("ModifyDamage", lambda e: trace.append("high_prio") or (e.relay_var + 10), priority=5, speed=10)
        bus.register("ModifyDamage", lambda e: trace.append("early_order"), order=-1)

        event = bus.run_event("ModifyDamage", battle=None, relay_var=5)
        self.assertEqual(trace, ["early_order", "high_prio", "fast", "slow"])
        # ((5 + 10) * 2) + 1 = 31
        self.assertEqual(event.relay_var, 31)

    def test_battle_queue_orders_switches_before_moves_and_breaks_ties_deterministically(self):
        q1 = BattleQueue(PRNG((10, 20, 30, 40)))
        q2 = BattleQueue(PRNG((10, 20, 30, 40)))

        for q in (q1, q2):
            q.add(BattleAction(ActionType.MOVE, pokemon="slow_move", priority=0, speed=100))
            q.add(BattleAction(ActionType.MOVE, pokemon="prio_move", priority=1, speed=50))
            q.add(BattleAction(ActionType.SWITCH, pokemon="switcher", priority=0, speed=10))
            q.add(BattleAction(ActionType.MOVE, pokemon="tie_a", priority=0, speed=150))
            q.add(BattleAction(ActionType.MOVE, pokemon="tie_b", priority=0, speed=150))
            q.sort()

        order1 = [a.pokemon for a in iter(q1.shift, None)]
        order2 = [a.pokemon for a in iter(q2.shift, None)]
        self.assertEqual(order1, order2)
        self.assertEqual(order1[0], "switcher")
        self.assertEqual(order1[1], "prio_move")
        self.assertEqual(order1[-1], "slow_move")

    def test_field_weather_primal_lock_terrain_and_duration_ticking(self):
        field = Field()
        self.assertTrue(field.set_weather("raindance", duration=2))
        self.assertEqual(field.weather_id, "raindance")

        # Strong weather overwrites normal weather and blocks normal weather overwrite
        self.assertTrue(field.set_weather("desolateland"))
        self.assertFalse(field.set_weather("raindance"))
        self.assertEqual(field.weather_id, "desolateland")

        # Terrain ticks down and expires
        self.assertTrue(field.set_terrain("electricterrain", duration=2))
        expired_1 = field.tick_durations()
        self.assertIsNone(expired_1["terrain"])
        expired_2 = field.tick_durations()
        self.assertEqual(expired_2["terrain"], "electricterrain")
        self.assertEqual(field.terrain_id, "")

    def test_side_conditions_layers_and_expiration(self):
        side = BattleSide("p1", "Player")
        self.assertTrue(side.add_side_condition("spikes", max_layers=3))
        self.assertTrue(side.add_side_condition("spikes", max_layers=3))
        self.assertTrue(side.add_side_condition("spikes", max_layers=3))
        self.assertFalse(side.add_side_condition("spikes", max_layers=3))
        self.assertEqual(side.get_side_condition("spikes").layers, 3)

        self.assertTrue(side.add_side_condition("reflect", duration=1))
        expired = side.tick_side_conditions()
        self.assertEqual(expired, ["reflect"])
        self.assertIsNone(side.get_side_condition("reflect"))

    def test_battle_pokemon_stats_boosts_volatiles_and_switch_lifecycle(self):
        garchomp = BattlePokemon(
            "Garchomp",
            ["dragon", "ground"],
            {"hp": 108, "atk": 130, "def": 95, "spa": 80, "spd": 85, "spe": 102},
            evs={"atk": 252, "spe": 252, "hp": 4},
            nature="Jolly",
            moves=[MoveSlot("earthquake", "Earthquake", 10, 10)],
        )
        # Level 100 Garchomp 4 HP / 252 Atk / 252 Spe Jolly: HP=358, Atk=359, Spe=333
        self.assertEqual(garchomp.max_hp, 358)
        self.assertEqual(garchomp.stored_stats["atk"], 359)
        self.assertEqual(garchomp.stored_stats["spe"], 333)
        self.assertTrue(garchomp.is_grounded())

        garchomp.on_switch_in()
        garchomp.boost_by("atk", 2)
        garchomp.add_volatile("flinch", duration=1)
        self.assertEqual(garchomp.get_stat("atk"), 718)
        self.assertTrue(garchomp.has_volatile("flinch"))

        garchomp.on_switch_out()
        self.assertEqual(garchomp.boosts["atk"], 0)
        self.assertFalse(garchomp.has_volatile("flinch"))
        self.assertFalse(garchomp.is_active)

    def test_battle_start_snapshot_and_win_detection(self):
        p1_mon = BattlePokemon("Pikachu", ["electric"], {"hp": 35, "atk": 55, "def": 40, "spa": 50, "spd": 50, "spe": 90})
        p2_mon = BattlePokemon("Charizard", ["fire", "flying"], {"hp": 78, "atk": 84, "def": 78, "spa": 109, "spd": 85, "spe": 100})

        battle = Battle(seed=(1, 2, 3, 4), p1_team=[p1_mon], p2_team=[p2_mon])
        battle.start()

        snap = battle.snapshot()
        self.assertTrue(snap.started)
        self.assertEqual(snap.turn, 1)
        self.assertFalse(snap.ended)
        self.assertEqual(len(snap.log), 2)

        p2_mon.fainted = True
        self.assertEqual(battle.check_win(), "Player")
        self.assertTrue(battle.ended)


if __name__ == "__main__":
    unittest.main()
