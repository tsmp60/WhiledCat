"""Whiled Cat — a small top-down tuna factory game.

Desktop:  python main.py
Browser:  python -m pygbag .
"""
from __future__ import annotations

import asyncio
from pathlib import Path
import pygame

from settings import (
    SCREEN_W, SCREEN_H, FPS, TITLE, DIR_LABELS,
    ITEM_SPRITES, CUSTOM_ASSET_DIR, PACK_ASSET_DIR, AUDIO_DIR, SELL_PRICE, MACHINE_TIMES,
    BOARD_AREA, PANEL_RECT,
)
from game.factory import Factory


# ---------------------------------------------------------------------------
# Display, typography and palette
# ---------------------------------------------------------------------------
pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=2048)
pygame.init()
pygame.display.set_caption(TITLE)
window = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE)
canvas = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
clock = pygame.time.Clock()

FONT_PATH = (
    pygame.font.match_font("inter")
    or pygame.font.match_font("noto sans")
    or pygame.font.match_font("dejavusans")
    or pygame.font.match_font("liberationsans")
)


def make_font(size: int, bold: bool = False) -> pygame.font.Font:
    font = pygame.font.Font(FONT_PATH, size) if FONT_PATH else pygame.font.Font(None, size)
    font.set_bold(bold)
    return font


FONT_XS = make_font(10)
FONT_SM = make_font(12)
FONT = make_font(15)
FONT_MED = make_font(18, True)
FONT_SECTION = make_font(21, True)
FONT_TITLE = make_font(38, True)
FONT_HERO = make_font(48, True)

C = {
    "background": (8, 9, 11),
    "header": (13, 14, 16),
    "panel": (17, 19, 22),
    "panel_inner": (27, 29, 32),
    "panel_inner_2": (35, 38, 41),
    "panel_light": (35, 38, 41),
    "panel_edge": (54, 58, 62),
    "cream": (236, 237, 233),
    "muted": (153, 157, 159),
    "mint": (154, 194, 164),
    "gold": (202, 169, 119),
    "coral": (188, 126, 111),
    "red": (190, 91, 85),
    "white": (255, 255, 255),
}

factory = Factory()
game_started = False
selected_tool = "belt"
selected_direction = "E"
music_available = False
music_enabled = True

TOOL_ROWS = [
    ("tuna_source", "Tuna source"),
    ("salmon_source", "Salmon source"),
    ("dock", "Sales dock"),
    ("belt", "Conveyor"),
    ("split3", "3-way splitter"),
    ("split4", "4-way splitter"),
    ("cutter", "Fish cutter"),
    ("cooker", "Fish cooker"),
    ("canner", "Can filler"),
    ("generator", "Generator"),
]
BOARD_AREA_RECT = pygame.Rect(*BOARD_AREA)
PANEL_RECT = pygame.Rect(*PANEL_RECT)
PAUSE_BUTTON_RECT = pygame.Rect(1155, 14, 100, 44)
DIALOGUE_RECT = pygame.Rect(42, 650, 850, 120)
DIALOGUE_CONTINUE_RECT = pygame.Rect(0, 0, 0, 0)

TOOL_RECTS: dict[str, pygame.Rect] = {}
ERASE_RECT = pygame.Rect(0, 0, 0, 0)
ROTATE_RECT = pygame.Rect(0, 0, 0, 0)
EXPAND_BUTTON_RECT = pygame.Rect(0, 0, 0, 0)
START_BUTTON_RECT = pygame.Rect(0, 0, 0, 0)
START_SOUND_RECT = pygame.Rect(0, 0, 0, 0)
START_QUIT_RECT = pygame.Rect(0, 0, 0, 0)
RESUME_RECT = pygame.Rect(0, 0, 0, 0)
RESTART_RECT = pygame.Rect(0, 0, 0, 0)
MAIN_MENU_RECT = pygame.Rect(0, 0, 0, 0)
PAUSE_SOUND_RECT = pygame.Rect(0, 0, 0, 0)


# ---------------------------------------------------------------------------
# Assets and cached transforms
# ---------------------------------------------------------------------------
def load_png(folder: Path, filename: str) -> pygame.Surface:
    path = folder / filename
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, FileNotFoundError) as exc:
        print(f"Could not load asset {path}: {exc}")
        fallback = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.rect(fallback, C["coral"], (5, 5, 54, 54), border_radius=8)
        pygame.draw.line(fallback, C["white"], (12, 12), (52, 52), 4)
        pygame.draw.line(fallback, C["white"], (52, 12), (12, 52), 4)
        return fallback


ASSETS = {}
for filename in [
    "floor_tile.png", "conveyor.png", "raw_tuna.png", "tuna_chunks.png",
    "cooked_tuna.png", "tuna_can.png", "cat_food_box.png", "fish_cutter.png",
    "fish_cooker.png", "can_filler.png", "tuna_supplier.png", "salmon_supplier.png",
    "shipping_dock.png", "cat_mascot.png", "fish_badge.png", "favicon.png",
    "raw_salmon.png", "salmon_chunks.png", "cooked_salmon.png", "salmon_can.png",
    "power_generator.png", "split3.png", "split4.png",
]:
    ASSETS[filename] = load_png(CUSTOM_ASSET_DIR, filename)

PACK = {}
for filename in ["shelf.png", "workbench.png", "control_panel.png", "storage_rack.png"]:
    PACK[filename] = load_png(PACK_ASSET_DIR, filename)

ITEM_IMAGES = {stage: ASSETS[filename] for stage, filename in ITEM_SPRITES.items()}
BUILDING_IMAGES = {
    "tuna_source": ASSETS["tuna_supplier.png"],
    "salmon_source": ASSETS["salmon_supplier.png"],
    "dock": ASSETS["shipping_dock.png"],
    "belt": ASSETS["conveyor.png"],
    "split3": ASSETS["split3.png"],
    "split4": ASSETS["split4.png"],
    "cutter": ASSETS["fish_cutter.png"],
    "cooker": ASSETS["fish_cooker.png"],
    "canner": ASSETS["can_filler.png"],
    "generator": ASSETS["power_generator.png"],
}
CAT_PORTRAIT = pygame.transform.smoothscale(ASSETS["cat_mascot.png"], (78, 78))

SPRITE_CACHE: dict[tuple[str, str, int], pygame.Surface] = {}
ITEM_CACHE: dict[tuple[str, int], pygame.Surface] = {}
FLOOR_CACHE: dict[tuple[int, int], pygame.Surface] = {}
TOOL_ICON_CACHE: dict[tuple[str, int], pygame.Surface] = {}
SCALED_BUFFER: pygame.Surface | None = None
SCALED_BUFFER_SIZE: tuple[int, int] | None = None
PAUSE_VEIL = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
PAUSE_VEIL.fill((5, 9, 13, 205))


def get_sprite(kind: str, direction: str, size: int) -> pygame.Surface:
    key = (kind, direction, size)
    if key not in SPRITE_CACHE:
        image = pygame.transform.scale(BUILDING_IMAGES[kind], (size, size))
        angle = {"E": 0, "S": -90, "W": 180, "N": 90}[direction]
        if angle:
            image = pygame.transform.rotate(image, angle)
        SPRITE_CACHE[key] = image
    return SPRITE_CACHE[key]


def get_item_sprite(stage: str, size: int) -> pygame.Surface:
    key = (stage, size)
    if key not in ITEM_CACHE:
        ITEM_CACHE[key] = pygame.transform.smoothscale(ITEM_IMAGES[stage], (size, size))
    return ITEM_CACHE[key]


def get_floor_tile(size: int, variant: int) -> pygame.Surface:
    # The original soft-white factory tile is kept bright; the alternating
    # index is deliberately ignored to avoid dark checkerboard tiles.
    key = (size, 0)
    if key not in FLOOR_CACHE:
        FLOOR_CACHE[key] = pygame.transform.smoothscale(ASSETS["floor_tile.png"], (size, size))
    return FLOOR_CACHE[key]

def get_tool_icon(kind: str, size: int) -> pygame.Surface:
    key = (kind, size)
    if key not in TOOL_ICON_CACHE:
        TOOL_ICON_CACHE[key] = pygame.transform.smoothscale(BUILDING_IMAGES[kind], (size, size))
    return TOOL_ICON_CACHE[key]


# ---------------------------------------------------------------------------
# Drawing helpers and board geometry
# ---------------------------------------------------------------------------
def rounded(surface, rect, color, radius=10, border=None, width=1):
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surface, border, rect, width, border_radius=radius)


def draw_text(surface, content, pos, font=FONT, color=None, anchor="topleft"):
    image = font.render(str(content), True, color or C["cream"])
    rect = image.get_rect()
    setattr(rect, anchor, pos)
    surface.blit(image, rect)
    return rect


def board_layout() -> tuple[pygame.Rect, int]:
    area = BOARD_AREA_RECT
    tile = max(34, min(76, area.w // factory.cols, area.h // factory.rows))
    width, height = factory.cols * tile, factory.rows * tile
    rect = pygame.Rect(0, 0, width, height)
    rect.center = area.center
    return rect, tile


def grid_rect(x: int, y: int, board: pygame.Rect, tile: int) -> pygame.Rect:
    return pygame.Rect(board.x + x * tile, board.y + y * tile, tile, tile)


def mouse_to_grid(pos) -> tuple[int, int] | None:
    board, tile = board_layout()
    if not board.collidepoint(pos):
        return None
    gx = (pos[0] - board.x) // tile
    gy = (pos[1] - board.y) // tile
    if 0 <= gx < factory.cols and 0 <= gy < factory.rows:
        return int(gx), int(gy)
    return None


def screen_viewport() -> tuple[pygame.Rect, float]:
    ww, wh = window.get_size()
    scale = min(ww / SCREEN_W, wh / SCREEN_H)
    width, height = max(1, int(SCREEN_W * scale)), max(1, int(SCREEN_H * scale))
    return pygame.Rect((ww - width) // 2, (wh - height) // 2, width, height), scale


def screen_to_internal(pos):
    viewport, scale = screen_viewport()
    if scale <= 0:
        return (0, 0)
    return (int((pos[0] - viewport.x) / scale), int((pos[1] - viewport.y) / scale))




# ---------------------------------------------------------------------------
# Main game rendering
# ---------------------------------------------------------------------------
def draw_header(surface):
    surface.fill(C["background"])
    pygame.draw.rect(surface, C["header"], (0, 0, SCREEN_W, 72))
    pygame.draw.line(surface, (37, 51, 60), (0, 71), (SCREEN_W, 71), 1)

    logo = pygame.transform.smoothscale(ASSETS["favicon.png"], (42, 42))
    surface.blit(logo, (22, 15))
    draw_text(surface, "Whiled Cat", (78, 17), FONT_TITLE, C["cream"])

    cash_rect = pygame.Rect(800, 12, 160, 48)
    shipped_rect = pygame.Rect(974, 12, 160, 48)
    rounded(surface, cash_rect, C["panel_inner"], 5, C["panel_edge"])
    rounded(surface, shipped_rect, C["panel_inner"], 5, C["panel_edge"])
    draw_text(surface, "CASH", (cash_rect.x + 12, cash_rect.y + 6), FONT_XS, C["muted"])
    draw_text(surface, f"${factory.cash:,}", (cash_rect.x + 12, cash_rect.y + 21), FONT_MED, C["gold"])
    draw_text(surface, "CANS SHIPPED", (shipped_rect.x + 12, shipped_rect.y + 6), FONT_XS, C["muted"])
    draw_text(surface, f"{factory.sold:,}", (shipped_rect.x + 12, shipped_rect.y + 21), FONT_MED, C["mint"])

    rounded(surface, PAUSE_BUTTON_RECT, C["panel_inner_2"], 8, C["panel_edge"])
    draw_text(surface, "PAUSE", PAUSE_BUTTON_RECT.center, FONT_SM, C["cream"], "center")


def draw_floor(surface, mouse_pos):
    board, tile = board_layout()
    outer = board.inflate(14, 14)
    rounded(surface, outer, (13, 22, 28), 12, C["panel_edge"], 2)

    for y in range(factory.rows):
        for x in range(factory.cols):
            rect = grid_rect(x, y, board, tile)
            surface.blit(get_floor_tile(tile, (x + y) % 2), rect)

    hover = mouse_to_grid(mouse_pos)
    if hover:
        rect = grid_rect(*hover, board, tile)
        pygame.draw.rect(surface, (113, 185, 158), rect, 2)
        if factory.get(*hover) is None and selected_tool in BUILDING_IMAGES:
            cost = factory.placement_cost(selected_tool)
            if cost is not None and (cost == 0 or factory.cash >= cost):
                ghost = get_sprite(selected_tool, selected_direction, tile).copy()
                ghost.set_alpha(105)
                surface.blit(ghost, rect)

    for (x, y), node in factory.nodes.items():
        rect = grid_rect(x, y, board, tile)
        surface.blit(get_sprite(node.kind, node.direction, tile), rect)
        if node.is_machine:
            powered = factory.is_powered(x, y)
            indicator_color = C["mint"] if powered else C["red"]
            pygame.draw.circle(surface, (18, 22, 24), (rect.right - 7, rect.y + 7), max(4, tile // 13))
            pygame.draw.circle(surface, indicator_color, (rect.right - 7, rect.y + 7), max(3, tile // 18))

        if node.item:
            item_size = max(18, int(tile * 0.39))
            item_image = get_item_sprite(node.item, item_size)
            item_rect = item_image.get_rect(center=rect.center)
            surface.blit(item_image, item_rect)

        if node.is_machine and node.item and node.process_left > 0:
            duration = MACHINE_TIMES[node.kind]
            progress = max(0.0, min(1.0, 1.0 - node.process_left / duration))
            bar_w = int(tile * 0.68)
            bar = pygame.Rect(rect.centerx - bar_w // 2, rect.bottom - 7, bar_w, 3)
            pygame.draw.rect(surface, (8, 14, 18), bar, border_radius=2)
            pygame.draw.rect(surface, C["mint"], (bar.x, bar.y, int(bar.w * progress), bar.h), border_radius=2)

    # A restrained size indicator, rather than tutorial copy around the board.
    size_badge = pygame.Rect(outer.right - 84, outer.y - 20, 84, 18)
    rounded(surface, size_badge, C["panel"], 6, C["panel_edge"])
    draw_text(surface, f"{factory.cols} × {factory.rows}", size_badge.center, FONT_XS, C["muted"], "center")


def tool_card_layout() -> dict[str, pygame.Rect]:
    card_w, card_h = 145, 46
    left = PANEL_RECT.x + 14
    right = left + card_w + 6
    top = PANEL_RECT.y + 48
    row_step = 51
    return {
        kind: pygame.Rect(left if index % 2 == 0 else right,
                          top + (index // 2) * row_step, card_w, card_h)
        for index, (kind, _label) in enumerate(TOOL_ROWS)
    }

def tool_price_label(kind: str) -> str:
    cost = factory.placement_cost(kind)
    return "FREE" if cost == 0 else f"${cost:,}"


def draw_tool_card(surface, kind, label, rect):
    selected = selected_tool == kind
    fill = C["panel_light"] if selected else C["panel_inner"]
    border = C["mint"] if selected else C["panel_edge"]
    rounded(surface, rect, fill, 5, border, 2 if selected else 1)
    icon_rect = pygame.Rect(rect.x + 6, rect.y + 6, 34, 34)
    rounded(surface, icon_rect, (12, 13, 15), 4)
    icon = get_tool_icon(kind, 30)
    surface.blit(icon, icon.get_rect(center=icon_rect.center))
    draw_text(surface, label, (rect.x + 49, rect.y + 10), FONT_SM, C["cream"])

    cost_label = tool_price_label(kind)
    cost_color = C["mint"] if cost_label == "FREE" else C["muted"]
    draw_text(surface, cost_label, (rect.x + 49, rect.y + 31), FONT_XS, cost_color)
    if selected:
        pygame.draw.circle(surface, C["mint"], (rect.right - 9, rect.y + 9), 3)


def draw_sidebar(surface):
    global EXPAND_BUTTON_RECT
    rounded(surface, PANEL_RECT, C["panel"], 7, C["panel_edge"], 1)
    draw_text(surface, "BUILD", (PANEL_RECT.x + 16, PANEL_RECT.y + 12), FONT_SECTION, C["cream"])

    rects = tool_card_layout()
    TOOL_RECTS.clear()
    for kind, label in TOOL_ROWS:
        TOOL_RECTS[kind] = rects[kind]
        draw_tool_card(surface, kind, label, rects[kind])

    ERASE_RECT.update(PANEL_RECT.x + 14, PANEL_RECT.y + 312, PANEL_RECT.w - 28, 32)
    rounded(surface, ERASE_RECT, C["panel_inner"], 5,
            C["coral"] if selected_tool == "erase" else C["panel_edge"],
            2 if selected_tool == "erase" else 1)
    pygame.draw.line(surface, C["coral"], (ERASE_RECT.x + 13, ERASE_RECT.centery - 5),
                     (ERASE_RECT.x + 23, ERASE_RECT.centery + 5), 2)
    pygame.draw.line(surface, C["coral"], (ERASE_RECT.x + 23, ERASE_RECT.centery - 5),
                     (ERASE_RECT.x + 13, ERASE_RECT.centery + 5), 2)
    draw_text(surface, "Remove building", (ERASE_RECT.x + 36, ERASE_RECT.centery), FONT_SM, C["cream"], "midleft")

    ROTATE_RECT.update(PANEL_RECT.x + 14, PANEL_RECT.y + 350, PANEL_RECT.w - 28, 32)
    rounded(surface, ROTATE_RECT, C["panel_inner"], 5, C["panel_edge"])
    draw_text(surface, "ROTATE", (ROTATE_RECT.x + 11, ROTATE_RECT.centery), FONT_XS, C["muted"], "midleft")
    draw_text(surface, DIR_LABELS[selected_direction], (ROTATE_RECT.right - 11, ROTATE_RECT.centery), FONT_SM, C["mint"], "midright")

    expand_rect = pygame.Rect(PANEL_RECT.x + 14, PANEL_RECT.y + 388, PANEL_RECT.w - 28, 92)
    rounded(surface, expand_rect, C["panel_inner"], 5, C["panel_edge"], 1)
    draw_text(surface, "FLOOR SIZE", (expand_rect.x + 11, expand_rect.y + 8), FONT_XS, C["muted"])
    upgrade = factory.next_upgrade
    if upgrade:
        new_cols, new_rows, price = upgrade
        draw_text(surface, f"{new_cols} × {new_rows}", (expand_rect.x + 11, expand_rect.y + 25), FONT_MED, C["cream"])
        draw_text(surface, f"${price:,}", (expand_rect.right - 11, expand_rect.y + 25), FONT_MED, C["gold"], "topright")
        EXPAND_BUTTON_RECT = pygame.Rect(expand_rect.x + 9, expand_rect.y + 57, expand_rect.w - 18, 26)
        affordable = factory.cash >= price
        rounded(surface, EXPAND_BUTTON_RECT,
                C["panel_light"] if affordable else C["panel_inner"], 4,
                C["mint"] if affordable else C["panel_edge"], 1)
        draw_text(surface, "EXPAND FLOOR", EXPAND_BUTTON_RECT.center, FONT_XS,
                  C["cream"] if affordable else C["muted"], "center")
    else:
        EXPAND_BUTTON_RECT = pygame.Rect(0, 0, 0, 0)
        draw_text(surface, "MAXIMUM SIZE", (expand_rect.x + 11, expand_rect.y + 42), FONT_SM, C["muted"])

    # Power supply and machine demand are visible at all times.
    power_rect = pygame.Rect(PANEL_RECT.x + 14, PANEL_RECT.y + 486, PANEL_RECT.w - 28, 56)
    rounded(surface, power_rect, C["panel_inner"], 5, C["panel_edge"], 1)
    generated, demand = factory.power_generated, factory.power_demand
    enough = generated >= demand
    power_color = C["mint"] if enough else C["red"]
    draw_text(surface, "POWER", (power_rect.x + 10, power_rect.y + 8), FONT_XS, C["muted"])
    draw_text(surface, f"{generated} SUPPLY  /  {demand} USED", (power_rect.right - 10, power_rect.y + 8),
              FONT_SM, power_color, "topright")
    bar = pygame.Rect(power_rect.x + 10, power_rect.y + 32, power_rect.w - 20, 7)
    pygame.draw.rect(surface, (45, 48, 51), bar, border_radius=3)
    ratio = 1.0 if demand <= 0 else min(1.0, generated / demand)
    if ratio > 0:
        pygame.draw.rect(surface, power_color, (bar.x, bar.y, int(bar.w * ratio), bar.h), border_radius=3)

    stat_y = PANEL_RECT.y + 550
    stat_w, stat_h = 143, 62
    stat1 = pygame.Rect(PANEL_RECT.x + 14, stat_y, stat_w, stat_h)
    stat2 = pygame.Rect(PANEL_RECT.x + 169, stat_y, stat_w, stat_h)
    rounded(surface, stat1, C["panel_inner"], 5)
    rounded(surface, stat2, C["panel_inner"], 5)
    draw_text(surface, "PRODUCED", (stat1.x + 10, stat1.y + 8), FONT_XS, C["muted"])
    draw_text(surface, f"{factory.produced:,}", (stat1.x + 10, stat1.y + 27), FONT_MED, C["cream"])
    draw_text(surface, "REVENUE", (stat2.x + 10, stat2.y + 8), FONT_XS, C["muted"])
    draw_text(surface, f"${factory.revenue:,}", (stat2.x + 10, stat2.y + 27), FONT_MED, C["gold"])
    draw_text(surface, f"${SELL_PRICE} per fish can", (PANEL_RECT.x + 16, PANEL_RECT.bottom - 19), FONT_XS, C["muted"])
    draw_text(surface, "R rotate  ·  Right-click remove", (PANEL_RECT.right - 14, PANEL_RECT.bottom - 19),
              FONT_XS, C["muted"], "topright")

def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else current + " " + word
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_narrator(surface):
    """Draw the queued RPG dialogue; it stays until the player clicks it."""
    if not factory.has_message:
        return

    shadow = DIALOGUE_RECT.move(0, 4)
    rounded(surface, shadow, (5, 9, 13), 12)
    rounded(surface, DIALOGUE_RECT, (17, 19, 22), 8, C["panel_edge"], 1)

    portrait_rect = pygame.Rect(DIALOGUE_RECT.x + 12, DIALOGUE_RECT.y + 14, 88, 88)
    rounded(surface, portrait_rect, (31, 34, 37), 6, C["panel_edge"], 1)
    surface.blit(CAT_PORTRAIT, CAT_PORTRAIT.get_rect(center=portrait_rect.center))

    global DIALOGUE_CONTINUE_RECT
    bubble = pygame.Rect(DIALOGUE_RECT.x + 113, DIALOGUE_RECT.y + 12, DIALOGUE_RECT.w - 127, 96)
    rounded(surface, bubble, (25, 28, 31), 5, C["panel_edge"], 1)
    draw_text(surface, "THE FACTORY CAT", (bubble.x + 13, bubble.y + 9), FONT_XS, C["mint"])
    lines = wrap_text(factory.message, FONT, bubble.w - 150)
    for index, line in enumerate(lines[:2]):
        draw_text(surface, line, (bubble.x + 13, bubble.y + 31 + index * 21), FONT, C["cream"])
    DIALOGUE_CONTINUE_RECT = pygame.Rect(bubble.right - 116, bubble.bottom - 24, 104, 17)
    rounded(surface, DIALOGUE_CONTINUE_RECT, C["panel_light"], 3, C["panel_edge"], 1)
    draw_text(surface, "CONTINUE  ›", DIALOGUE_CONTINUE_RECT.center, FONT_XS, C["cream"], "center")


def draw_button(surface, rect, label, active=False, secondary=False):
    fill = C["panel_light"] if not active else (39, 55, 44)
    border = C["mint"] if active else C["panel_edge"]
    if secondary:
        fill = C["panel_inner"]
        border = C["panel_edge"]
    rounded(surface, rect, fill, 5, border, 1)
    draw_text(surface, label, rect.center, FONT_MED if active else FONT_SM,
              C["cream"] if active else C["muted"], "center")

def draw_start_menu(surface):
    surface.blit(PAUSE_VEIL, (0, 0))
    panel = pygame.Rect(380, 166, 520, 468)
    rounded(surface, panel, (16, 18, 21), 8, C["panel_edge"], 1)

    logo = pygame.transform.smoothscale(ASSETS["favicon.png"], (92, 92))
    surface.blit(logo, logo.get_rect(center=(panel.centerx, panel.y + 104)))
    draw_text(surface, "Whiled Cat", (panel.centerx, panel.y + 174), FONT_HERO, C["cream"], "center")
    draw_text(surface, "A little factory for very hungry cats.",
              (panel.centerx, panel.y + 224), FONT, C["muted"], "center")

    START_BUTTON_RECT.update(panel.x + 70, panel.y + 278, panel.w - 140, 54)
    START_SOUND_RECT.update(panel.x + 70, panel.y + 347, 180, 42)
    START_QUIT_RECT.update(panel.x + 270, panel.y + 347, 180, 42)
    draw_button(surface, START_BUTTON_RECT, "START FACTORY", active=True)
    draw_button(surface, START_SOUND_RECT, "MUSIC  ON" if music_enabled else "MUSIC  OFF", secondary=True)
    draw_button(surface, START_QUIT_RECT, "QUIT GAME", secondary=True)
    draw_text(surface, "Place every machine. Build your own production line.",
              (panel.centerx, panel.bottom - 25), FONT_XS, C["muted"], "center")


def draw_pause_menu(surface):
    surface.blit(PAUSE_VEIL, (0, 0))
    panel = pygame.Rect(420, 198, 440, 410)
    rounded(surface, panel, (16, 18, 21), 8, C["panel_edge"], 1)
    draw_text(surface, "PAUSED", (panel.centerx, panel.y + 58), FONT_HERO, C["cream"], "center")
    draw_text(surface, "Your factory is taking a break.",
              (panel.centerx, panel.y + 103), FONT, C["muted"], "center")

    RESUME_RECT.update(panel.x + 45, panel.y + 146, panel.w - 90, 48)
    RESTART_RECT.update(panel.x + 45, panel.y + 206, panel.w - 90, 44)
    MAIN_MENU_RECT.update(panel.x + 45, panel.y + 262, panel.w - 90, 44)
    PAUSE_SOUND_RECT.update(panel.x + 45, panel.y + 320, panel.w - 90, 38)
    draw_button(surface, RESUME_RECT, "RESUME", active=True)
    draw_button(surface, RESTART_RECT, "RESTART FACTORY", secondary=True)
    draw_button(surface, MAIN_MENU_RECT, "MAIN MENU", secondary=True)
    draw_button(surface, PAUSE_SOUND_RECT, "MUSIC  ON" if music_enabled else "MUSIC  OFF", secondary=True)


def draw_screen(mouse_pos):
    global SCALED_BUFFER, SCALED_BUFFER_SIZE
    draw_header(canvas)
    draw_floor(canvas, mouse_pos)
    draw_sidebar(canvas)

    if game_started:
        draw_narrator(canvas)
        if factory.paused:
            draw_pause_menu(canvas)
    else:
        draw_start_menu(canvas)

    # Use a cached resize target so maximize/restore does not allocate a new
    # surface on every frame. The internal canvas remains fixed at 1280×800.
    window.fill(C["background"])
    viewport, _ = screen_viewport()
    if viewport.w > 0 and viewport.h > 0:
        if SCALED_BUFFER is None or SCALED_BUFFER_SIZE != viewport.size:
            SCALED_BUFFER = pygame.Surface(viewport.size).convert()
            SCALED_BUFFER_SIZE = viewport.size
        pygame.transform.scale(canvas, viewport.size, SCALED_BUFFER)
        window.blit(SCALED_BUFFER, viewport.topleft)
    pygame.display.flip()


# ---------------------------------------------------------------------------
# Input and menu actions
# ---------------------------------------------------------------------------
def rotate_selected():
    global selected_direction
    directions = ["E", "S", "W", "N"]
    selected_direction = directions[(directions.index(selected_direction) + 1) % 4]


def toggle_music():
    global music_enabled
    if not music_available:
        return
    music_enabled = not music_enabled
    if music_enabled:
        pygame.mixer.music.play(-1, fade_ms=500)
    else:
        pygame.mixer.music.fadeout(400)


def start_game():
    global game_started
    game_started = True
    factory.paused = False


def return_to_menu():
    global game_started, selected_tool, selected_direction
    factory.reset()
    game_started = False
    selected_tool = "belt"
    selected_direction = "E"


def handle_click(pos, button):
    global selected_tool, selected_direction, game_started, window, running

    # The narrator is non-modal. Only its small Continue button advances the
    # queue; all other clicks still reach the factory, including tiles behind
    # the lower dialogue panel.
    if game_started and factory.has_message and button == 1 and DIALOGUE_CONTINUE_RECT.collidepoint(pos):
        factory.dismiss_message()
        return

    if not game_started:
        if button == 1:
            if START_BUTTON_RECT.collidepoint(pos):
                start_game()
            elif START_SOUND_RECT.collidepoint(pos):
                toggle_music()
            elif START_QUIT_RECT.collidepoint(pos):
                running = False
        return

    if factory.paused:
        if button == 1:
            if RESUME_RECT.collidepoint(pos):
                factory.paused = False
            elif RESTART_RECT.collidepoint(pos):
                factory.reset()
                selected_tool = "belt"
                selected_direction = "E"
            elif MAIN_MENU_RECT.collidepoint(pos):
                return_to_menu()
            elif PAUSE_SOUND_RECT.collidepoint(pos):
                toggle_music()
        return

    if button == 1:
        if PAUSE_BUTTON_RECT.collidepoint(pos):
            factory.paused = True
            return
        for kind, rect in TOOL_RECTS.items():
            if rect.collidepoint(pos):
                selected_tool = kind
                return
        if ERASE_RECT.collidepoint(pos):
            selected_tool = "erase"
            return
        if ROTATE_RECT.collidepoint(pos):
            rotate_selected()
            return
        if EXPAND_BUTTON_RECT.collidepoint(pos):
            factory.expand_grid()
            return

    cell = mouse_to_grid(pos)
    if cell is None:
        return
    gx, gy = cell

    if button == 3 or (button == 1 and selected_tool == "erase"):
        factory.remove(gx, gy)
    elif button == 1 and selected_tool in BUILDING_IMAGES:
        factory.place(gx, gy, selected_tool, selected_direction)


def handle_key(key):
    global selected_tool
    if not game_started:
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            start_game()
        return

    if factory.paused:
        if key in (pygame.K_ESCAPE, pygame.K_SPACE):
            factory.paused = False
        return

    if key in (pygame.K_ESCAPE, pygame.K_SPACE):
        factory.paused = True
    elif key == pygame.K_r:
        rotate_selected()
    elif key in (pygame.K_BACKSPACE, pygame.K_DELETE):
        selected_tool = "erase"
    else:
        number_tools = {
            pygame.K_1: "tuna_source", pygame.K_2: "salmon_source",
            pygame.K_3: "dock", pygame.K_4: "belt",
            pygame.K_5: "split3", pygame.K_6: "split4",
            pygame.K_7: "cutter", pygame.K_8: "cooker",
            pygame.K_9: "canner", pygame.K_0: "generator",
        }
        if key in number_tools:
            selected_tool = number_tools[key]


# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------
def initialize_music():
    global music_available
    music_path = AUDIO_DIR / "soft_factory_theme.ogg"
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
        pygame.mixer.music.load(str(music_path))
        pygame.mixer.music.set_volume(0.18)
        pygame.mixer.music.play(-1, fade_ms=1800)
        music_available = True
    except (pygame.error, FileNotFoundError) as exc:
        music_available = False
        print(f"Background music unavailable: {exc}")

# ---------------------------------------------------------------------------
# Main loop — bounded delta and no rendering while minimized
# ---------------------------------------------------------------------------
running = True


async def main():
    global window, SCALED_BUFFER, SCALED_BUFFER_SIZE, running
    minimized = False
    initialize_music()

    while running:
        frame_ms = clock.tick(FPS)
        dt = min(frame_ms / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == getattr(pygame, "WINDOWMINIMIZED", -999):
                minimized = True
            elif event.type == getattr(pygame, "WINDOWRESTORED", -998):
                minimized = False
                clock.tick()  # discard the first restore frame
                SCALED_BUFFER = None
                SCALED_BUFFER_SIZE = None
            elif event.type in (pygame.VIDEORESIZE, getattr(pygame, "WINDOWSIZECHANGED", -997)):
                # SDL/Pygame can report a resize more than once during maximize.
                # Reacquire the existing display surface rather than recreating
                # it repeatedly, and rebuild the scaled target only if needed.
                current = pygame.display.get_surface()
                if current is not None:
                    window = current
                SCALED_BUFFER = None
                SCALED_BUFFER_SIZE = None
                clock.tick()
            elif event.type == pygame.KEYDOWN:
                handle_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                handle_click(screen_to_internal(event.pos), event.button)

        if minimized or window.get_width() <= 0 or window.get_height() <= 0:
            await asyncio.sleep(0.08)
            clock.tick(15)
            continue

        # Inactive/minimized windows don't advance the factory, preventing a
        # large simulation catch-up spike when restored.
        if not pygame.display.get_active():
            await asyncio.sleep(0.04)
            clock.tick(20)
            continue

        if game_started and not factory.paused:
            factory.update(dt)

        mouse_pos = screen_to_internal(pygame.mouse.get_pos())
        draw_screen(mouse_pos)
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pygame.quit()
