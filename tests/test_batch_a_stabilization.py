import os
import sys
import unittest
from unittest.mock import patch

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from src.core.game import Game, BattleSide
from src.models.move import Move
from src.models.pokemon import Pokemon


def make_pokemon(
    name: str,
    types,
    moves=None,
    ability: str = "noability",
    item: str = "",
    level: int = 100,
    is_player: bool = True,
) -> Pokemon:
    stats = {
        "hp": 100,
        "attack": 100,
        "defense": 100,
        "special_attack": 100,
        "special_defense": 100,
        "speed": 100,
    }
    p = Pokemon(
        name,
        types,
        "",
        stats,
        moves=moves or ["Tackle"],
        level=level,
        ability=ability,
        item=item,
        is_player=is_player,
    )
    return p


class BatchAStabilizationTests(unittest.TestCase):
    # --- A. Status Effects ---
    def test_status_apply_duplicate_and_recovery_messages(self):
        pikachu = make_pokemon("Pikachu", ["electric"])

        msg = pikachu.apply_status_effect("burn")
        self.assertEqual(pikachu.major_status, "burn")
        self.assertIn("burned", msg.lower())

        dup_msg = pikachu.apply_status_effect("burn")
        self.assertIn("already", dup_msg.lower())

        other_msg = pikachu.apply_status_effect("poison")
        self.assertIn("already", other_msg.lower())
        self.assertEqual(pikachu.major_status, "burn")

        # Test sleep move prevention and recovery
        snorlax = make_pokemon("Snorlax", ["normal"])
        sleep_msg = snorlax.apply_status_effect("sleep", duration=1)
        self.assertEqual(snorlax.major_status, "sleep")
        self.assertTrue(sleep_msg)

        can_move, prevent_msg = snorlax.can_use_move()
        self.assertFalse(can_move)
        self.assertTrue(prevent_msg)

        turn_start_msgs = snorlax.process_turn_start_effects()
        self.assertIsNone(snorlax.major_status)
        self.assertTrue(any("woke" in m.lower() or "recovered" in m.lower() for m in turn_start_msgs))

    # --- B. Weather Moves ---
    def test_weather_moves_set_weather_in_use_move_and_game(self):
        game = Game()
        player = make_pokemon("Pelipper", ["water", "flying"], moves=["Rain Dance", "Sunny Day", "Swords Dance"], is_player=True)
        opponent = make_pokemon("Snorlax", ["normal"], moves=["Tackle"], is_player=False)
        game.player_team = [player]
        game.opponent_team = [opponent]
        game.player_pokemon = player
        game.opponent_pokemon = opponent

        rain_move = player.moves["Rain Dance"]
        dmg, sub_dmg, eff_msg, stat_msg, weather_to_set = rain_move.use_move(player, opponent, game.weather)
        self.assertEqual(dmg, 0)
        self.assertEqual(weather_to_set, "raindance")

        turn_info = {"battle_events": []}
        game.execute_move(player, opponent, rain_move, "Rain Dance", True, turn_info)
        self.assertEqual(game.weather, "raindance")
        self.assertEqual(game.weather_duration, 5)

        # Ensure non-weather status moves still work and don't set weather
        sd_move = player.moves["Swords Dance"]
        _, _, _, sd_msg, sd_weather = sd_move.use_move(player, opponent, game.weather)
        self.assertIsNone(sd_weather)
        self.assertEqual(player.stat_stages["attack"], 2)

    # --- C. Multi-Hit Moves ---
    def test_multihit_move_returns_five_tuple_and_executes_in_game(self):
        game = Game()
        attacker = make_pokemon("Heracross", ["bug", "fighting"], moves=["Pin Missile"], is_player=True)
        defender = make_pokemon("Snorlax", ["normal"], moves=["Tackle"], is_player=False)
        game.player_team = [attacker]
        game.opponent_team = [defender]
        game.player_pokemon = attacker
        game.opponent_pokemon = defender

        pin_missile = attacker.moves["Pin Missile"]
        with patch.object(pin_missile, "_determine_hit_count", return_value=3), \
             patch.object(pin_missile, "_check_accuracy", return_value=True), \
             patch.object(pin_missile, "_get_critical_hit", return_value=False), \
             patch("src.models.move.random.randint", return_value=90), \
             patch("src.core.game.random.randint", return_value=1):
            result = pin_missile.use_move(attacker, defender, weather="none")
            self.assertEqual(len(result), 5)
            dmg, sub_dmg, eff_msg, stat_msg, weather_to_set = result
            self.assertGreater(dmg, 0)
            self.assertIn("Hit 3 times!", eff_msg)
            self.assertIsNone(weather_to_set)

            turn_info = {"battle_events": []}
            prev_hp = defender.current_hp
            game.execute_move(attacker, defender, pin_missile, "Pin Missile", True, turn_info)
            self.assertLess(defender.current_hp, prev_hp)

    # --- D. Terrain and Hazards ---
    def test_set_terrain_sets_terrain_state(self):
        game = Game()
        self.assertEqual(game.terrain, "none")
        self.assertTrue(game.set_terrain("electricterrain", 5))
        self.assertEqual(game.terrain, "electricterrain")
        self.assertEqual(game.terrain_duration, 5)

    def test_toxic_spikes_absorption_and_application(self):
        side = BattleSide("Player")

        # 1 layer poisons grounded non-Poison/Steel Pokemon
        side.toxic_spikes = 1
        pikachu = make_pokemon("Pikachu", ["electric"])
        msgs = side.apply_entry_hazards(pikachu)
        self.assertEqual(pikachu.major_status, "poison")
        self.assertTrue(msgs)
        self.assertEqual(side.toxic_spikes, 1)

        # 2 layers badly poisons (toxic) grounded non-Poison/Steel Pokemon
        side.toxic_spikes = 2
        snorlax = make_pokemon("Snorlax", ["normal"])
        msgs = side.apply_entry_hazards(snorlax)
        self.assertEqual(snorlax.major_status, "toxic")
        self.assertTrue(msgs)

        # Flying-type / Levitate is immune and does not absorb
        gengar = make_pokemon("Gengar", ["ghost", "poison"], ability="levitate")
        msgs = side.apply_entry_hazards(gengar)
        self.assertIsNone(gengar.major_status)
        self.assertEqual(side.toxic_spikes, 2)

        # Grounded Poison-type absorbs and clears Toxic Spikes without being poisoned
        muk = make_pokemon("Muk", ["poison"])
        msgs = side.apply_entry_hazards(muk)
        self.assertIsNone(muk.major_status)
        self.assertEqual(side.toxic_spikes, 0)
        self.assertTrue(any("disappeared" in m.lower() for m in msgs))


if __name__ == "__main__":
    unittest.main()
