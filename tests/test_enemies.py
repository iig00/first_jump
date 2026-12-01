import unittest
from copy import deepcopy
from dataclasses import replace

from first_jump.contracts import InputFrame
from first_jump.gameplay.enemy import advance_enemy, initial_enemy
from first_jump.gameplay.game import Game
from first_jump.gameplay.model import Color, EnemyKind, EnemyPhase, EnemySpec, Phase, Platform, Player, Role
from first_jump.gameplay.stage import ENEMIES, FALL_STEPS, GRAVITY, PLATFORMS, STEP


IDLE = InputFrame()
RIGHT = InputFrame(right=True)


class EnemyBehaviorTest(unittest.TestCase):
    def test_color_reversal_moves_in_the_new_direction_even_at_an_endpoint(self):
        reverser = initial_enemy(ENEMIES[0])
        for x, direction, expected in (
            (150, 1, -1), (150, -1, 1),
            (118, 1, 1), (118, -1, 1), (198, 1, -1), (198, -1, -1),
        ):
            with self.subTest(x=x, direction=direction):
                enemy, _ = advance_enemy(replace(reverser, x=x, direction=direction), STEP, True)
                self.assertEqual(enemy.direction, expected)
                self.assertAlmostEqual(enemy.x, x + expected * 1.25)

    def test_patrols_reverse_at_both_ends_and_crawler_stays_on_p10(self):
        p10 = next(platform for platform in PLATFORMS if platform.id == "P10")
        for spec, outbound_steps in ((ENEMIES[0], 64), (ENEMIES[2], 52)):
            enemy = initial_enemy(spec)
            for edge, direction in ((spec.right, -1), (spec.left, 1)):
                for _ in range(outbound_steps):
                    enemy, _ = advance_enemy(enemy, STEP, spec.kind is EnemyKind.CRAWLER)
                    self.assertLessEqual(spec.left, enemy.x)
                    self.assertLessEqual(enemy.x, spec.right)
                    if spec.kind is EnemyKind.CRAWLER:
                        self.assertEqual(enemy.spec.y + enemy.spec.height, p10.y)
                self.assertEqual((enemy.x, enemy.direction), (edge, direction))

    def test_dasher_closes_wings_then_warns_then_moves_at_both_ends(self):
        enemy = initial_enemy(ENEMIES[1])
        for origin, destination, direction in ((174, 254, 1), (254, 174, -1)):
            self.assertEqual((enemy.x, enemy.direction, enemy.elapsed), (origin, direction, 0))
            for phase, count in ((EnemyPhase.REST, 12), (EnemyPhase.WARNING, 24)):
                for _ in range(count):
                    self.assertEqual((enemy.x, enemy.phase), (origin, phase))
                    enemy, _ = advance_enemy(enemy, STEP, True)
            for step in range(20):
                self.assertEqual(enemy.phase, EnemyPhase.DASH)
                self.assertAlmostEqual(enemy.x, origin + direction * 4 * step)
                enemy, _ = advance_enemy(enemy, STEP, True)
            self.assertEqual((enemy.x, enemy.phase), (destination, EnemyPhase.REST))


class EnemyContactTest(unittest.TestCase):
    deck = Platform("deck", 0, 100, 640, 8, Color.ALWAYS)

    def grounded_game(self, spec, x):
        game = Game((*PLATFORMS, self.deck), enemies=(spec,))
        game.state.player = Player(x, 84, ground_id=self.deck.id)
        return game

    def test_only_dasher_body_counts_regardless_of_wing_phase(self):
        spec = replace(ENEMIES[1], left=100, right=100, y=84)
        for phase in (EnemyPhase.REST, EnemyPhase.WARNING, EnemyPhase.DASH):
            for x, result in ((86, Phase.PLAYING), (88, Phase.PLAYING), (89, Phase.HIT)):
                with self.subTest(phase=phase, x=x):
                    game = self.grounded_game(spec, x)
                    game.state.enemies = (replace(game.state.enemies[0], phase=phase),)
                    game.update(IDLE)
                    self.assertIs(game.state.phase, result)

    def test_edge_contact_at_screen_limit_and_vertical_tangency_are_safe(self):
        spec = replace(ENEMIES[0], left=640, right=640, y=84)
        game = self.grounded_game(spec, 627)
        game.update(RIGHT)
        self.assertEqual(game.state.player.x, 628)
        self.assertIs(game.state.phase, Phase.PLAYING)

        spec = replace(spec, left=100, right=100, y=76, height=8)
        game = Game(enemies=(spec,))
        game.state.player = Player(100, 84.03125, vy=-7.5)
        game.update(IDLE)
        self.assertIs(game.state.phase, Phase.PLAYING)

    def test_contact_only_during_a_step_before_enemy_reflects(self):
        spec = EnemySpec(EnemyKind.REVERSER, 90, 110, 84, 8, 8, 2400)
        game = self.grounded_game(spec, 115)
        game.update(IDLE)
        self.assertIs(game.state.phase, Phase.HIT)
        self.assertAlmostEqual(game.state.enemies[0].x, 107)
        self.assertEqual(game.state.enemies[0].direction, 1)

    def test_contact_after_dasher_begins_moving_in_the_middle_of_a_step(self):
        spec = replace(ENEMIES[1], left=90, right=110, y=84, width=8, speed=2400)
        game = self.grounded_game(spec, 115)
        elapsed = spec.warning_seconds - STEP / 4
        game.state.enemies = (replace(game.state.enemies[0], phase=EnemyPhase.WARNING, elapsed=elapsed),)
        game.update(IDLE)
        self.assertIs(game.state.phase, Phase.HIT)
        enemy = game.state.enemies[0]
        self.assertIs(enemy.phase, EnemyPhase.DASH)
        self.assertAlmostEqual(enemy.x, 107)
        self.assertAlmostEqual(enemy.elapsed, 17 / spec.speed)

    def test_vertical_pass_through_detects_overlap_between_step_endpoints(self):
        spec = replace(ENEMIES[2], left=100, right=100, y=70)
        game = Game(enemies=(spec,))
        game.state.player = Player(100, 30, vy=5000)
        game.update(IDLE)
        self.assertIs(game.state.phase, Phase.HIT)
        self.assertAlmostEqual(game.state.player.y, 54)

    def test_overlaps_on_different_axes_at_different_times_are_safe(self):
        spec = replace(ENEMIES[2], left=100, right=100, y=82, height=3)
        game = Game(enemies=(spec,))
        game.state.player = Player(87, 84, vy=240)
        game.update(RIGHT)
        self.assertIs(game.state.phase, Phase.PLAYING)
        self.assertEqual(game.state.player.x, 89)
        self.assertGreater(game.state.player.y, 85)

    def test_later_part_of_a_step_can_hit_after_landing(self):
        spec = replace(ENEMIES[2], left=123, right=123, y=88)
        game = self.grounded_game(spec, 110)
        game.state.player = Player(110, 83.5, vy=120)
        game.update(RIGHT)
        self.assertIs(game.state.phase, Phase.HIT)
        self.assertEqual(game.state.player, Player(111, 84, ground_id=self.deck.id))

    def test_goal_and_contact_in_one_step_resolve_in_time_order(self):
        goal = replace(self.deck, role=Role.GOAL)
        for left, result in ((122.5, Phase.HIT), (123, Phase.HIT), (123.5, Phase.CLEAR)):
            with self.subTest(left=left):
                spec = replace(ENEMIES[2], left=left, right=left, y=88)
                game = Game((*PLATFORMS, goal), enemies=(spec,))
                game.state.player = Player(110, 82.96875, vy=120)
                game.update(RIGHT)
                self.assertIs(game.state.phase, result)
                if left == 122.5:
                    self.assertIsNone(game.state.player.ground_id)
                else:
                    self.assertEqual(game.state.player, Player(111, 84, ground_id=goal.id))
                self.assertAlmostEqual(game.state.enemies[0].elapsed, (0.5 if left == 122.5 else 1) / 120)

    def test_goal_and_contact_at_step_end_resolve_in_time_order(self):
        goal = replace(self.deck, role=Role.GOAL)
        for vy in (120, 0.1):
            y = 84 - vy * STEP - GRAVITY * STEP**2 / 2
            for left, phase in ((123.99999, Phase.HIT), (124, Phase.HIT), (124.00001, Phase.CLEAR)):
                with self.subTest(vy=vy, left=left):
                    spec = replace(ENEMIES[2], left=left, right=left, y=88)
                    game = Game((*PLATFORMS, goal), enemies=(spec,))
                    game.state.player = Player(110, y, vy=vy)
                    game.update(RIGHT)
                    self.assertIs(game.state.phase, phase)
                    if left < 124:
                        self.assertIsNone(game.state.player.ground_id)
                        self.assertLess(game.state.enemies[0].elapsed, STEP)
                    else:
                        self.assertEqual(game.state.player, Player(112, 84, ground_id=goal.id))
                        self.assertEqual(game.state.enemies[0].elapsed, STEP)

    def test_enemy_turning_away_at_step_end_only_touches_player_at_goal(self):
        goal = replace(self.deck, role=Role.GOAL)
        spec = replace(ENEMIES[2], left=124, right=128, y=88, speed=240)
        game = Game((*PLATFORMS, goal), enemies=(spec,))
        game.state.player = Player(110, 81.875, vy=120)
        game.state.enemies = (replace(game.state.enemies[0], x=128, direction=-1),)
        game.update(RIGHT)
        self.assertIs(game.state.phase, Phase.CLEAR)
        self.assertEqual(game.state.player, Player(112, 84, ground_id=goal.id))
        self.assertEqual(game.state.enemies, (initial_enemy(spec),))

    def test_dasher_starting_at_step_end_enters_stationary_player_at_goal(self):
        goal = replace(self.deck, role=Role.GOAL)
        spec = replace(ENEMIES[1], left=100, right=122, y=88)
        game = Game((*PLATFORMS, goal), enemies=(spec,))
        game.state.player = Player(110, 81.875, vy=120)
        dasher = replace(game.state.enemies[0], x=122, direction=-1, phase=EnemyPhase.WARNING)
        game.state.enemies = (replace(dasher, elapsed=spec.warning_seconds - STEP),)
        game.update(IDLE)
        self.assertIs(game.state.phase, Phase.HIT)
        self.assertEqual(game.state.player, Player(110, 84, ground_id=goal.id))
        self.assertEqual(game.state.enemies, (replace(dasher, phase=EnemyPhase.DASH),))

    def test_player_stopped_at_screen_edge_only_touches_enemy_at_goal(self):
        goal = replace(self.deck, role=Role.GOAL)
        spec = replace(ENEMIES[2], left=640, right=640, y=88)
        game = Game((*PLATFORMS, goal), enemies=(spec,))
        game.state.player = Player(626, 81.875, vy=120)
        game.update(RIGHT)
        self.assertIs(game.state.phase, Phase.CLEAR)
        self.assertEqual(game.state.player, Player(628, 84, ground_id=goal.id))

    def test_each_enemy_freezes_the_game_then_resets_after_thirty_updates(self):
        for index in range(len(ENEMIES)):
            with self.subTest(kind=ENEMIES[index].kind):
                game = Game(enemies=ENEMIES)
                initial = deepcopy(game.state)
                for _ in range(15):
                    game.update(IDLE)
                target = game.state.enemies[index]
                # Begin just above the enemy's top so contact is from above.
                game.state.player = Player(target.x, target.spec.y - 17, vy=120)
                game.state.active_color = Color.BLUE
                game.update(IDLE)
                self.assertIs(game.state.phase, Phase.HIT)
                self.assertAlmostEqual(game.state.player.y, target.spec.y - 16)
                frozen = deepcopy(game.state)
                for step in range(1, FALL_STEPS):
                    self.assertFalse(game.update(InputFrame(left=True, jump_pressed=True)))
                    self.assertEqual(game.state, replace(frozen, fall_steps=step))
                self.assertTrue(game.update(InputFrame(right=True, jump_pressed=True)))
                self.assertEqual(game.state, initial)

    def test_manual_reset_and_clear_retry_return_all_enemies_to_their_initial_state(self):
        game = Game(enemies=ENEMIES)
        initial = deepcopy(game.state)
        for _ in range(40):
            game.update(IDLE)
        self.assertNotEqual(game.state.enemies, initial.enemies)
        self.assertTrue(game.update(InputFrame(reset_pressed=True)))
        self.assertEqual(game.state, initial)

        game.state.player = Player(278, 35, vy=120)
        game.state.active_color = Color.BLUE
        game.update(IDLE)
        self.assertIs(game.state.phase, Phase.CLEAR)
        frozen = deepcopy(game.state)
        game.update(RIGHT)
        self.assertEqual(game.state, frozen)
        self.assertTrue(game.update(IDLE, retry_clicked=True))
        self.assertEqual(game.state, initial)
