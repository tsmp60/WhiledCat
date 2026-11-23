"""Factory simulation for Whiled Cat: tuna and salmon cat-food production."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Optional

from settings import (
    GRID_COLS, GRID_ROWS, STARTING_CASH, SELL_PRICE,
    TUNA_SOURCE_INTERVAL, SALMON_SOURCE_INTERVAL, BELT_STEP,
    BUILD_COSTS, MACHINE_TIMES, MACHINE_INPUT_STAGES,
    MACHINE_OUTPUT_STAGES, MACHINE_POWER, GENERATOR_OUTPUT,
    DIR_VECTORS,
)

# (columns, rows, purchase price)
GRID_UPGRADES = (
    (14, 10, 75),
    (16, 12, 200),
    (18, 14, 450),
)


@dataclass
class Building:
    kind: str
    direction: str = "E"
    item: Optional[str] = None
    process_left: float = 0.0
    spawn_left: float = 0.0
    purchase_cost: int = 0
    route_cursor: int = 0
    process_output: Optional[str] = None

    @property
    def cost(self) -> int:
        return self.purchase_cost

    @property
    def is_machine(self) -> bool:
        return self.kind in MACHINE_TIMES

    @property
    def is_conveyor(self) -> bool:
        return self.kind in ("belt", "split3", "split4")

    @property
    def is_supplier(self) -> bool:
        return self.kind in ("tuna_source", "salmon_source")

    @property
    def fish(self) -> Optional[str]:
        if self.kind == "tuna_source":
            return "tuna"
        if self.kind == "salmon_source":
            return "salmon"
        return None

    def can_accept(self, item: str, incoming_direction: str) -> bool:
        if self.item is not None:
            return False
        if self.is_conveyor:
            return True
        if self.is_machine:
            stage = item.rsplit("_", 1)[-1]
            wanted = MACHINE_INPUT_STAGES[self.kind]
            return stage == wanted and incoming_direction == self.direction
        return False

    def begin_processing(self) -> None:
        if self.kind not in MACHINE_TIMES or not self.item:
            return
        fish = self.item.split("_", 1)[0]
        output_stage = MACHINE_OUTPUT_STAGES[self.kind]
        self.process_output = f"{fish}_{output_stage}"
        self.process_left = MACHINE_TIMES[self.kind]


class Factory:
    def __init__(self):
        self.cols = GRID_COLS
        self.rows = GRID_ROWS
        self.nodes: dict[tuple[int, int], Building] = {}
        self.cash = STARTING_CASH
        self.sold = 0
        self.revenue = 0
        self.produced = 0
        self.flow_clock = 0.0
        self.paused = False
        self.first_tuna_source_claimed = False
        self.first_dock_claimed = False
        self.message_queue: deque[str] = deque()
        self.reset()

    def reset(self) -> None:
        self.cols, self.rows = GRID_COLS, GRID_ROWS
        self.nodes = {}
        self.cash = STARTING_CASH
        self.sold = self.revenue = self.produced = 0
        self.flow_clock = 0.0
        self.paused = False
        self.first_tuna_source_claimed = False
        self.first_dock_claimed = False
        self.message_queue.clear()
        self.say("Welcome! Start with a fish source, a sales dock and a generator.")

    @property
    def message(self) -> str:
        return self.message_queue[0] if self.message_queue else ""

    @property
    def has_message(self) -> bool:
        return bool(self.message_queue)

    def say(self, text: str) -> None:
        if text:
            self.message_queue.append(str(text))

    def dismiss_message(self) -> None:
        if self.message_queue:
            self.message_queue.popleft()

    @property
    def next_upgrade(self) -> Optional[tuple[int, int, int]]:
        for cols, rows, price in GRID_UPGRADES:
            if cols > self.cols or rows > self.rows:
                return cols, rows, price
        return None

    def placement_cost(self, kind: str) -> Optional[int]:
        if kind not in BUILD_COSTS:
            return None
        if kind == "tuna_source" and not self.first_tuna_source_claimed:
            return 0
        if kind == "dock" and not self.first_dock_claimed:
            return 0
        return BUILD_COSTS[kind]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.cols and 0 <= y < self.rows

    def get(self, x: int, y: int) -> Optional[Building]:
        return self.nodes.get((x, y))

    @property
    def power_generated(self) -> int:
        return sum(GENERATOR_OUTPUT for node in self.nodes.values() if node.kind == "generator")

    @property
    def power_demand(self) -> int:
        return sum(MACHINE_POWER.get(node.kind, 0) for node in self.nodes.values())

    @property
    def power_shortage(self) -> int:
        return max(0, self.power_demand - self.power_generated)

    def powered_machine_positions(self) -> set[tuple[int, int]]:
        """Allocate available power in stable row-major order.

        Machines reserve their operating draw whenever they are installed. If
        supply is short, the first machines in row-major order stay powered;
        later machines remain paused until capacity is added.
        """
        available = self.power_generated
        powered: set[tuple[int, int]] = set()
        for pos in sorted(self.nodes, key=lambda p: (p[1], p[0])):
            node = self.nodes[pos]
            draw = MACHINE_POWER.get(node.kind, 0)
            if draw and draw <= available:
                powered.add(pos)
                available -= draw
        return powered

    def is_powered(self, x: int, y: int) -> bool:
        return (x, y) in self.powered_machine_positions()

    def place(self, x: int, y: int, kind: str, direction: str = "E") -> tuple[bool, str]:
        if not self.in_bounds(x, y):
            return False, "That tile is outside the factory floor."
        if (x, y) in self.nodes:
            return False, "That tile is already occupied."
        cost = self.placement_cost(kind)
        if cost is None:
            return False, "That building is not available."
        if self.cash < cost:
            self.say(f"You need ${cost} to place that building.")
            return False, f"Not enough cash. {kind.replace('_', ' ').title()} costs ${cost}."

        shortage_before = self.power_shortage
        direction = direction if direction in DIR_VECTORS else "E"
        node = Building(kind, direction, purchase_cost=cost)
        if kind == "tuna_source":
            node.spawn_left = TUNA_SOURCE_INTERVAL
        elif kind == "salmon_source":
            node.spawn_left = SALMON_SOURCE_INTERVAL
        self.nodes[(x, y)] = node
        self.cash -= cost

        if kind == "tuna_source":
            self.first_tuna_source_claimed = True
            self.say("Tuna source placed. Connect it to the fish cutter.")
        elif kind == "salmon_source":
            self.say("Salmon source placed. Fish machines can process tuna or salmon.")
        elif kind == "dock":
            self.first_dock_claimed = True
            self.say("Sales dock placed. Each finished can earns $1.")
        elif kind == "generator":
            if shortage_before > 0 and self.power_shortage == 0:
                self.say(f"Generator online: +{GENERATOR_OUTPUT} power. All machines are powered again.")
            else:
                self.say(f"Generator online: +{GENERATOR_OUTPUT} power.")
        elif kind in MACHINE_POWER and shortage_before == 0 and self.power_shortage > 0:
            self.say("Power is short. Place another generator to run every machine.")
        return True, "Placed."

    def remove(self, x: int, y: int) -> tuple[bool, str]:
        node = self.nodes.get((x, y))
        if node is None:
            return False, "There is nothing to remove here."
        shortage_before = self.power_shortage
        refund = node.purchase_cost // 2
        del self.nodes[(x, y)]
        self.cash += refund
        if self.power_shortage > shortage_before:
            self.say("Power is short. Place another generator to run every machine.")
        return True, f"Refunded ${refund}."

    def rotate(self, x: int, y: int) -> tuple[bool, str]:
        node = self.nodes.get((x, y))
        if node is None:
            return False, "Select a placed building to rotate."
        directions = ["E", "S", "W", "N"]
        node.direction = directions[(directions.index(node.direction) + 1) % 4]
        node.route_cursor = 0
        return True, "Rotated."

    def expand_grid(self) -> tuple[bool, str]:
        upgrade = self.next_upgrade
        if upgrade is None:
            return False, "Your factory floor is already at its maximum size."
        new_cols, new_rows, price = upgrade
        if self.cash < price:
            self.say(f"The next floor expansion costs ${price}. Keep shipping cans to save up.")
            return False, f"Not enough cash. Expansion costs ${price}."
        before = set(self.nodes)
        self.cols, self.rows = new_cols, new_rows
        self.cash -= price
        assert set(self.nodes) == before
        self.say(f"Floor expanded to {self.cols} × {self.rows}. Every building stayed in place.")
        return True, "Factory expanded."

    @staticmethod
    def output_directions(node: Building) -> tuple[str, ...]:
        directions = ["E", "S", "W", "N"]
        index = directions.index(node.direction)
        if node.kind == "split3":
            return (directions[index], directions[(index - 1) % 4], directions[(index + 1) % 4])
        if node.kind == "split4":
            return tuple(directions[(index + offset) % 4] for offset in range(4))
        return (node.direction,)

    @staticmethod
    def _step(x: int, y: int, direction: str) -> tuple[int, int]:
        dx, dy = DIR_VECTORS[direction]
        return x + dx, y + dy

    def _spawn_from_suppliers(self, dt: float) -> None:
        for (sx, sy), source in list(self.nodes.items()):
            if not source.is_supplier:
                continue
            source.spawn_left -= dt
            if source.spawn_left > 0:
                continue
            tx, ty = self._step(sx, sy, source.direction)
            target = self.nodes.get((tx, ty))
            item = f"{source.fish}_raw"
            if target is not None and target.can_accept(item, source.direction):
                target.item = item
                target.begin_processing()
                source.spawn_left = TUNA_SOURCE_INTERVAL if source.fish == "tuna" else SALMON_SOURCE_INTERVAL
            else:
                source.spawn_left = 0.0

    def _move_items(self) -> None:
        candidates: list[tuple[tuple[int, int], tuple[int, int], str]] = []
        for (x, y), node in list(self.nodes.items()):
            if node.item is None:
                continue
            if node.is_machine and node.process_left > 0:
                continue
            directions = list(self.output_directions(node))
            if len(directions) > 1:
                cursor = node.route_cursor % len(directions)
                directions = directions[cursor:] + directions[:cursor]
            for output_index, direction in enumerate(directions):
                tx, ty = self._step(x, y, direction)
                if not self.in_bounds(tx, ty):
                    continue
                target = self.nodes.get((tx, ty))
                if target is None:
                    continue
                if target.kind == "dock":
                    if node.item.endswith("_canned") or node.item == "canned":
                        candidates.append(((x, y), (tx, ty), "sale"))
                        if len(directions) > 1:
                            node.route_cursor = (node.route_cursor + output_index + 1) % len(directions)
                        break
                elif target.can_accept(node.item, direction):
                    candidates.append(((x, y), (tx, ty), "move"))
                    if len(directions) > 1:
                        node.route_cursor = (node.route_cursor + output_index + 1) % len(directions)
                    break

        reserved: set[tuple[int, int]] = set()
        moved: set[tuple[int, int]] = set()
        for source_pos, target_pos, action in candidates:
            if target_pos in reserved or source_pos in moved:
                continue
            source = self.nodes.get(source_pos)
            if source is None or source.item is None:
                continue
            if action == "move":
                target = self.nodes.get(target_pos)
                if target is None or target.item is not None:
                    continue
                target.item = source.item
                target.process_left = 0.0
                target.process_output = None
                target.begin_processing()
                source.item = None
                source.process_left = 0.0
                source.process_output = None
            else:
                self.sold += 1
                self.revenue += SELL_PRICE
                self.cash += SELL_PRICE
                source.item = None
                source.process_left = 0.0
                source.process_output = None
                if self.sold == 1:
                    self.say("First sale! Your first fish can earned $1.")
                elif self.sold in (25, 100, 250, 500):
                    self.say(f"{self.sold} fish cans shipped. The factory is growing!")
            moved.add(source_pos)
            reserved.add(target_pos)

    def update(self, dt: float) -> None:
        if self.paused:
            return
        dt = max(0.0, min(float(dt), 0.05))
        powered = self.powered_machine_positions()
        for pos, node in list(self.nodes.items()):
            if node.is_machine and pos in powered and node.item is not None and node.process_left > 0:
                node.process_left -= dt
                if node.process_left <= 0:
                    node.process_left = 0.0
                    if node.process_output:
                        node.item = node.process_output
                        node.process_output = None
                        if node.kind == "canner":
                            self.produced += 1
        self._spawn_from_suppliers(dt)
        self.flow_clock += dt
        if self.flow_clock >= BELT_STEP:
            self.flow_clock %= BELT_STEP
            self._move_items()

    def has_complete_line(self) -> bool:
        kinds = {node.kind for node in self.nodes.values()}
        return bool(
            ("tuna_source" in kinds or "salmon_source" in kinds)
            and "dock" in kinds
            and {"cutter", "cooker", "canner", "generator"}.issubset(kinds)
        )
