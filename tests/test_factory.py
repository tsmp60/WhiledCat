"""Factory simulation tests; no Pygame dependency required."""
import unittest
from pathlib import Path

from game.factory import Building, Factory
from settings import BUILD_COSTS, SELL_PRICE, GENERATOR_OUTPUT


class FactoryTests(unittest.TestCase):
    def test_factory_starts_empty(self):
        factory = Factory()
        self.assertEqual(factory.nodes, {})
        self.assertEqual((factory.cols, factory.rows), (12, 8))

    def test_first_tuna_source_and_dock_are_free(self):
        factory = Factory()
        start = factory.cash
        self.assertEqual(factory.placement_cost("tuna_source"), 0)
        self.assertEqual(factory.placement_cost("dock"), 0)
        self.assertTrue(factory.place(1, 2, "tuna_source")[0])
        self.assertTrue(factory.place(10, 6, "dock")[0])
        self.assertEqual(factory.cash, start)
        self.assertEqual(factory.placement_cost("tuna_source"), BUILD_COSTS["tuna_source"])
        self.assertEqual(factory.placement_cost("dock"), BUILD_COSTS["dock"])

    def test_free_tuna_source_and_dock_not_reusable_after_removal(self):
        factory = Factory()
        factory.place(1, 1, "tuna_source")
        factory.remove(1, 1)
        factory.place(4, 1, "dock")
        factory.remove(4, 1)
        self.assertEqual(factory.placement_cost("tuna_source"), BUILD_COSTS["tuna_source"])
        self.assertEqual(factory.placement_cost("dock"), BUILD_COSTS["dock"])

    def test_salmon_source_is_paid(self):
        factory = Factory()
        start = factory.cash
        self.assertEqual(factory.placement_cost("salmon_source"), BUILD_COSTS["salmon_source"])
        self.assertTrue(factory.place(1, 1, "salmon_source")[0])
        self.assertEqual(factory.cash, start - BUILD_COSTS["salmon_source"])
        self.assertEqual(factory.get(1, 1).fish, "salmon")

    def test_additional_tuna_sources_and_docks_cost_money(self):
        factory = Factory()
        factory.place(1, 1, "tuna_source")
        factory.place(10, 1, "dock")
        start = factory.cash
        self.assertTrue(factory.place(1, 5, "tuna_source")[0])
        self.assertTrue(factory.place(10, 5, "dock")[0])
        self.assertEqual(factory.cash, start - BUILD_COSTS["tuna_source"] - BUILD_COSTS["dock"])

    def test_each_finished_can_sells_for_one_dollar(self):
        factory = Factory()
        factory.nodes[(0, 0)] = Building("belt", direction="E", item="tuna_canned")
        factory.nodes[(1, 0)] = Building("dock")
        start = factory.cash
        for _ in range(20):
            factory.update(0.05)
        self.assertEqual(factory.sold, 1)
        self.assertEqual(factory.revenue, 1)
        self.assertEqual(factory.cash, start + 1)
        self.assertEqual(SELL_PRICE, 1)

    def test_conveyor_tiers_cost_four_times_previous_tier(self):
        self.assertEqual(BUILD_COSTS["split3"], BUILD_COSTS["belt"] * 4)
        self.assertEqual(BUILD_COSTS["split4"], BUILD_COSTS["split3"] * 4)

    def test_splitter_output_directions(self):
        three = Building("split3", direction="E")
        four = Building("split4", direction="E")
        straight = Building("belt", direction="E")
        self.assertEqual(set(Factory.output_directions(three)), {"E", "N", "S"})
        self.assertEqual(set(Factory.output_directions(four)), {"E", "N", "S", "W"})
        self.assertEqual(Factory.output_directions(straight), ("E",))
        three.direction = "S"
        self.assertEqual(set(Factory.output_directions(three)), {"E", "S", "W"})

    def test_splitter_routes_items_to_separate_branches(self):
        factory = Factory()
        splitter = Building("split3", direction="E", item="tuna_raw")
        factory.nodes[(2, 2)] = splitter
        factory.nodes[(3, 2)] = Building("belt")
        factory.nodes[(2, 1)] = Building("belt")
        factory.nodes[(2, 3)] = Building("belt")
        for _ in range(18):
            factory.update(0.05)
        self.assertEqual(factory.nodes[(3, 2)].item, "tuna_raw")
        splitter.item = "salmon_raw"
        for _ in range(18):
            factory.update(0.05)
        self.assertIn(factory.nodes[(2, 1)].item, ("salmon_raw", "tuna_raw"))
        self.assertEqual(factory.nodes[(2, 1)].item, "salmon_raw")

    def test_four_way_splitter_routes_to_all_four_exits(self):
        factory = Factory()
        splitter = Building("split4", direction="E", item="tuna_raw")
        factory.nodes[(2, 2)] = splitter
        factory.nodes[(3, 2)] = Building("belt")
        factory.nodes[(2, 3)] = Building("belt")
        factory.nodes[(1, 2)] = Building("belt")
        factory.nodes[(2, 1)] = Building("belt")
        outputs = [(3, 2), (2, 3), (1, 2), (2, 1)]
        items = ["tuna_raw", "salmon_raw", "tuna_chunks", "salmon_chunks"]
        for output, item in zip(outputs, items):
            splitter.item = item
            for _ in range(18):
                factory.update(0.05)
            self.assertEqual(factory.nodes[output].item, item)

    def test_expansion_keeps_all_existing_buildings_at_exact_coordinates(self):
        factory = Factory()
        factory.place(1, 3, "tuna_source")
        factory.place(2, 3, "belt")
        factory.place(3, 3, "split3")
        factory.place(10, 6, "dock")
        before = dict(factory.nodes)
        factory.cash = 75
        self.assertTrue(factory.expand_grid()[0])
        self.assertEqual((factory.cols, factory.rows), (14, 10))
        self.assertEqual(set(factory.nodes), set(before))
        for pos, node in before.items():
            self.assertIs(factory.nodes[pos], node)

    def test_expansion_tiers_unlock_in_order(self):
        factory = Factory()
        for cash, expected in ((75, (16, 12, 200)), (200, (18, 14, 450))):
            factory.cash = cash
            self.assertTrue(factory.expand_grid()[0])
            self.assertEqual(factory.next_upgrade, expected)
        factory.cash = 450
        self.assertTrue(factory.expand_grid()[0])
        self.assertIsNone(factory.next_upgrade)

    def test_starting_cash_covers_one_complete_tuna_line(self):
        factory = Factory()
        placements = [
            (0, 0, "tuna_source"), (1, 0, "belt"), (2, 0, "cutter"),
            (3, 0, "belt"), (4, 0, "cooker"), (5, 0, "belt"),
            (6, 0, "canner"), (7, 0, "belt"), (8, 0, "dock"),
            (10, 0, "generator"),
        ]
        for x, y, kind in placements:
            ok, reason = factory.place(x, y, kind)
            self.assertTrue(ok, reason)
        self.assertEqual(factory.cash, 24)
        self.assertEqual(factory.power_demand, 9)
        self.assertEqual(factory.power_generated, 12)

    def test_power_supply_and_machine_demand(self):
        factory = Factory()
        factory.place(1, 1, "cutter")
        factory.place(2, 1, "cooker")
        factory.place(3, 1, "canner")
        self.assertEqual(factory.power_demand, 9)
        self.assertEqual(factory.power_generated, 0)
        self.assertEqual(factory.power_shortage, 9)
        self.assertEqual(factory.powered_machine_positions(), set())
        factory.place(5, 1, "generator")
        self.assertEqual(factory.power_generated, GENERATOR_OUTPUT)
        self.assertEqual(factory.power_shortage, 0)
        self.assertEqual(len(factory.powered_machine_positions()), 3)

    def test_machine_demand_grows_and_extra_generator_is_required(self):
        factory = Factory()
        factory.cash = 500
        for x, kind in enumerate(("cutter", "cooker", "canner")):
            factory.place(x, 1, kind)
        factory.place(4, 1, "generator")
        factory.place(5, 1, "cutter")
        self.assertEqual(factory.power_demand, 11)
        self.assertEqual(factory.power_shortage, 0)
        factory.place(6, 1, "cooker")
        self.assertEqual(factory.power_demand, 14)
        self.assertEqual(factory.power_shortage, 2)
        self.assertEqual(len(factory.powered_machine_positions()), 4)
        factory.place(7, 1, "generator")
        self.assertEqual(factory.power_shortage, 0)
        self.assertEqual(len(factory.powered_machine_positions()), 5)

    def test_machine_does_not_process_without_power(self):
        factory = Factory()
        node = Building("cutter", item="tuna_raw")
        node.begin_processing()
        factory.nodes[(1, 1)] = node
        initial = node.process_left
        for _ in range(20):
            factory.update(0.05)
        self.assertEqual(node.process_left, initial)
        factory.nodes[(2, 1)] = Building("generator")
        for _ in range(100):
            factory.update(0.05)
        self.assertLess(node.process_left, initial)

    def test_narrator_messages_wait_until_dismissed(self):
        factory = Factory()
        factory.message_queue.clear()
        factory.say("First message")
        factory.say("Second message")
        self.assertEqual(factory.message, "First message")
        factory.dismiss_message()
        self.assertEqual(factory.message, "Second message")
        factory.dismiss_message()
        self.assertFalse(factory.has_message)

    def test_tuna_production_line_runs_with_one_generator(self):
        factory = Factory()
        placements = [
            (0, 0, "tuna_source"), (1, 0, "belt"), (2, 0, "cutter"),
            (3, 0, "belt"), (4, 0, "cooker"), (5, 0, "belt"),
            (6, 0, "canner"), (7, 0, "belt"), (8, 0, "dock"),
            (10, 0, "generator"),
        ]
        for x, y, kind in placements:
            ok, reason = factory.place(x, y, kind)
            self.assertTrue(ok, reason)
        for _ in range(24000):
            factory.update(0.05)
        self.assertGreater(factory.produced, 0)
        self.assertGreater(factory.sold, 0)
        self.assertEqual(factory.revenue, factory.sold * SELL_PRICE)

    def test_salmon_uses_shared_processing_machines_and_can_be_sold(self):
        factory = Factory()
        factory.cash = 300
        placements = [
            (0, 0, "salmon_source"), (1, 0, "belt"), (2, 0, "cutter"),
            (3, 0, "belt"), (4, 0, "cooker"), (5, 0, "belt"),
            (6, 0, "canner"), (7, 0, "belt"), (8, 0, "dock"),
            (10, 0, "generator"),
        ]
        for x, y, kind in placements:
            ok, reason = factory.place(x, y, kind)
            self.assertTrue(ok, reason)
        for _ in range(24000):
            factory.update(0.05)
        self.assertGreater(factory.produced, 0)
        self.assertGreater(factory.sold, 0)

    def test_all_new_sprites_exist_and_are_64px(self):
        root = Path(__file__).resolve().parents[1] / "assets" / "custom"
        required = [
            "salmon_supplier.png", "raw_salmon.png", "salmon_chunks.png",
            "cooked_salmon.png", "salmon_can.png", "power_generator.png",
            "split3.png", "split4.png", "fish_cutter.png", "fish_cooker.png", "can_filler.png",
        ]
        import struct
        for name in required:
            with self.subTest(name=name):
                data = (root / name).read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                width, height = struct.unpack(">II", data[16:24])
                self.assertEqual((width, height), (64, 64))


if __name__ == "__main__":
    unittest.main()
