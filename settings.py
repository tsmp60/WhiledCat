"""Shared settings for Whiled Cat."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSET_DIR = ROOT / "assets"
CUSTOM_ASSET_DIR = ASSET_DIR / "custom"
PACK_ASSET_DIR = ASSET_DIR / "pack"
AUDIO_DIR = ASSET_DIR / "audio"

SCREEN_W = 1280
SCREEN_H = 800
FPS = 60
TITLE = "Whiled Cat"

GRID_COLS = 12
GRID_ROWS = 8
BOARD_AREA = (20, 104, 900, 672)
PANEL_RECT = (936, 92, 326, 686)

STARTING_CASH = 200
SELL_PRICE = 1
TUNA_SOURCE_INTERVAL = 8.5
SALMON_SOURCE_INTERVAL = 10.5
BELT_STEP = 0.9

DIRECTIONS = ["E", "S", "W", "N"]
DIR_VECTORS = {
    "E": (1, 0),
    "S": (0, 1),
    "W": (-1, 0),
    "N": (0, -1),
}
DIR_LABELS = {"E": "EAST", "S": "SOUTH", "W": "WEST", "N": "NORTH"}

# One starter tuna source and one starter sales dock are free exactly once.
# Each additional source/dock, and all processing equipment, has a price.
BUILD_COSTS = {
    "tuna_source": 45,
    "salmon_source": 65,
    "dock": 60,
    "belt": 4,
    "split3": 16,
    "split4": 64,
    "cutter": 25,
    "cooker": 35,
    "canner": 45,
    "generator": 55,
}

MACHINE_TIMES = {
    "cutter": 4.0,
    "cooker": 4.8,
    "canner": 5.2,
}
MACHINE_INPUT_STAGES = {
    "cutter": "raw",
    "cooker": "chunks",
    "canner": "cooked",
}
MACHINE_OUTPUT_STAGES = {
    "cutter": "chunks",
    "cooker": "cooked",
    "canner": "canned",
}

# A generator supplies 12 power units. Installed machines reserve power even
# while idle, so players must add generators as they add processing equipment.
GENERATOR_OUTPUT = 12
MACHINE_POWER = {
    "cutter": 2,
    "cooker": 3,
    "canner": 4,
}

ITEM_LABELS = {
    "tuna_raw": "Raw tuna",
    "tuna_chunks": "Tuna chunks",
    "tuna_cooked": "Cooked tuna",
    "tuna_canned": "Tuna can",
    "salmon_raw": "Raw salmon",
    "salmon_chunks": "Salmon chunks",
    "salmon_cooked": "Cooked salmon",
    "salmon_canned": "Salmon can",
}
ITEM_SPRITES = {
    "tuna_raw": "raw_tuna.png",
    "tuna_chunks": "tuna_chunks.png",
    "tuna_cooked": "cooked_tuna.png",
    "tuna_canned": "tuna_can.png",
    "salmon_raw": "raw_salmon.png",
    "salmon_chunks": "salmon_chunks.png",
    "salmon_cooked": "cooked_salmon.png",
    "salmon_canned": "salmon_can.png",
}

# A deliberately restrained near-black interface, with the factory floor kept
# bright and neutral so buildings and moving products remain easy to read.
COLORS = {
    "bg": (9, 10, 12),
    "bg_deep": (6, 7, 9),
    "panel": (17, 19, 22),
    "panel_light": (27, 30, 34),
    "panel_edge": (48, 53, 58),
    "cream": (235, 236, 232),
    "muted": (151, 156, 159),
    "mint": (151, 190, 160),
    "mint_dark": (42, 66, 49),
    "gold": (197, 163, 112),
    "salmon": (189, 126, 111),
    "red": (190, 91, 85),
    "ink": (9, 10, 12),
    "black": (4, 5, 6),
}
