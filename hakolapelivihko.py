import json
import math
from pathlib import Path
import random
import sys
import time
import tkinter as tk
from tkinter import messagebox

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    Image = None
    ImageTk = None
    HAS_PIL = False

# Botti ja pikatestitila pois käytöstä
ALLOW_TEST_BOT = False
FAST_TEST_MODE_DEFAULT = False
SPLASH_IMAGE_FILENAME = "latauskuva.jpg"
SCORES_FILENAME = "hakola_pelivihko_tulokset.json"
MAX_RECENT_RESULTS = 5

APP_TITLE = "Hakola Pelivihko"
APP_VERSION = "v0.6.0"

# 2020-luvun tunnelmallinen tumma teema
BG_DARK = "#11141A"
BG_ELEVATED = "#181D26"
BG_CARD = "#1E2430"
BG_TILE_EVEN = "#1A202B"
BG_TILE_ODD = "#161B24"
BG_TILE_SELECT = "#23354A"
BG_TILE_MATCH = "#3A311D"
BORDER_SUBTLE = "#2B3342"
BORDER_ACCENT = "#4E79A7"

TEXT_PRIMARY = "#ECEFF4"
TEXT_SECONDARY = "#9AA5B4"
ACCENT_BLUE = "#5B9BD5"
ACCENT_RED = "#E06C75"
ACCENT_GREEN = "#68B684"
ACCENT_GOLD = "#E5B567"
ACCENT_PURPLE = "#B589D6"
SELECT_RING = "#E06C75"

NORMAL_SWAP_STEPS = 14
NORMAL_SWAP_DELAY_MS = 14
NORMAL_MATCH_PAUSE_MS = 220
NORMAL_DROP_STEPS = 16
NORMAL_DROP_DELAY_MS = 14

FAST_SWAP_STEPS = 3
FAST_SWAP_DELAY_MS = 6
FAST_MATCH_PAUSE_MS = 35
FAST_DROP_STEPS = 4
FAST_DROP_DELAY_MS = 6

MAX_CHAIN_STEPS = 40
HOURGLASS_BONUS_SEC = 5.0
COMPASS_BONUS_MOVES = 1

TIME_MODE_SYMBOLS = [
    "skull",
    "hourglass",
    "bolt",
    "star",
    "eye",
]

MOVES_MODE_SYMBOLS = [
    "skull",
    "compass",
    "bolt",
    "star",
    "eye",
]

EXTRA_SYMBOL = "crown"

DICE_SYMBOLS = [
    "dice_1",
    "dice_2",
    "dice_3",
    "dice_4",
    "dice_5",
    "dice_6",
]

SYMBOL_COLORS = {
    "skull": "#D8DEE9",
    "hourglass": ACCENT_RED,
    "compass": ACCENT_BLUE,
    "bolt": "#61AFEF",
    "star": ACCENT_GOLD,
    "eye": ACCENT_GREEN,
    "crown": ACCENT_PURPLE,
    "dice_1": "#E5E9F0",
    "dice_2": "#61AFEF",
    "dice_3": ACCENT_GREEN,
    "dice_4": ACCENT_GOLD,
    "dice_5": "#D8DEE9",
    "dice_6": ACCENT_RED,
}

# Erikoistyypit: None, "row", "col", "bomb", "all"
# Kivipala: ("stone", None)
Piece = tuple[str, str | None]


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    if t < 0.5:
        return 4.0 * (t ** 3)
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_smooth_drop(t: float) -> float:
    t = max(0.0, min(1.0, t))
    if t < 0.85:
        norm = t / 0.85
        return norm ** 1.7
    bounce_t = (t - 0.85) / 0.15
    return 1.0 - 0.028 * math.sin(bounce_t * math.pi) * (1.0 - bounce_t * 0.5)


def resource_base_dirs() -> list[Path]:
    dirs: list[Path] = []
    if getattr(sys, "frozen", False):
        dirs.append(Path(sys.executable).resolve().parent)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            dirs.append(Path(meipass))
    dirs.append(Path(__file__).resolve().parent)
    dirs.append(Path.cwd())

    unique: list[Path] = []
    for d in dirs:
        if d not in unique:
            unique.append(d)
    return unique


def user_data_dir() -> Path:
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    return base


def scores_file_path() -> Path:
    return user_data_dir() / SCORES_FILENAME


def load_recent_results() -> list[dict]:
    path = scores_file_path()
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
        cleaned: list[dict] = []
        for item in raw[:MAX_RECENT_RESULTS]:
            if isinstance(item, dict):
                cleaned.append({
                    "level": int(item.get("level", 1)),
                    "score": int(item.get("score", 0)),
                    "target": int(item.get("target", 0)),
                    "cleared": bool(item.get("cleared", False)),
                    "reason": str(item.get("reason", "")),
                    "time_str": str(item.get("time_str", "")),
                })
        return cleaned
    except Exception:
        return []


def save_recent_results(results: list[dict]):
    path = scores_file_path()
    try:
        path.write_text(
            json.dumps(results[:MAX_RECENT_RESULTS], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def find_splash_image_path() -> Path | None:
    for base in resource_base_dirs():
        candidate = base / SPLASH_IMAGE_FILENAME
        if candidate.is_file():
            return candidate
    return None


def level_config(level: int) -> dict:
    if level <= 4:
        grid_size = 6
    elif level <= 9:
        grid_size = 7
    elif level <= 14:
        grid_size = 8
    else:
        grid_size = 9

    mode = "time" if level % 2 == 0 else "moves"

    if level < 12:
        dice_count = 0
    elif level in (12, 13):
        dice_count = 2
    elif level == 14:
        dice_count = 3
    elif level in (15, 16):
        dice_count = 4
    elif level == 17:
        dice_count = 5
    else:
        dice_count = 6

    if level == 1:
        target = 650
        base_moves = 26
    elif level == 2:
        target = 1650
        base_moves = 24
    elif level == 3:
        target = 3150
        base_moves = 22
    else:
        step_growth = (level - 3) * 1450 + max(0, level - 6) * 420 + max(0, level - 10) * 650
        area_bonus = (grid_size - 6) * 320
        dice_bonus = dice_count * 220
        mode_relief = -350 if mode == "time" else 180
        target = max(3150, 3150 + step_growth + area_bonus + dice_bonus + mode_relief)
        base_moves = max(13, 24 - (level - 2))

    mechanic_bonus_moves = 0
    if level == 5:
        mechanic_bonus_moves += 3
    elif level > 5 and level % 5 == 0:
        mechanic_bonus_moves += 1

    if level == 10:
        mechanic_bonus_moves += 3
    if level == 12:
        mechanic_bonus_moves += 3
    if level == 15:
        mechanic_bonus_moves += 2

    mech_bonus_sec = 0
    if level >= 5:
        mech_bonus_sec += 4
    if level >= 10:
        mech_bonus_sec += 6
    if level >= 12:
        mech_bonus_sec += 6
    if level >= 15:
        mech_bonus_sec += 5

    time_limit_sec = 75 + (grid_size - 6) * 10 + mech_bonus_sec

    return {
        "mode": mode,
        "grid_size": grid_size,
        "target_score": target,
        "max_moves": base_moves + mechanic_bonus_moves,
        "time_limit_sec": float(time_limit_sec),
        "reinforced_cells": level >= 5,
        "stone_cells": level >= 10,
        "extra_symbol": level >= 15,
        "dice_count": dice_count,
    }


class HakolaPelivihko:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_TITLE} {APP_VERSION}")
        self.root.configure(bg=BG_DARK)
        self.root.minsize(420, 420)
        try:
            self.root.state("zoomed")
        except tk.TclError:
            self.root.geometry("1200x860")

        self.root.protocol("WM_DELETE_WINDOW", self.on_close_request)

        self.canvas = tk.Canvas(
            root,
            bg=BG_DARK,
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.win_w = self.root.winfo_screenwidth()
        self.win_h = self.root.winfo_screenheight()
        self.cell_size = 84
        self.board_left = 0.0
        self.board_top = 0.0

        self.splash_raw_image = None
        self.splash_photo = None
        self.splash_rendered_size: tuple[int, int] | None = None
        self.start_button_box: tuple[float, float, float, float] | None = None
        self.show_splash = self.load_splash_image()

        self.recent_results: list[dict] = load_recent_results()
        self.run_recorded_for_end = False

        self.level = 1
        self.cfg = level_config(1)
        self.mode = self.cfg["mode"]
        self.grid_size = self.cfg["grid_size"]
        self.target_score = self.cfg["target_score"]
        self.max_moves = self.cfg["max_moves"]
        self.time_limit_sec = self.cfg["time_limit_sec"]
        self.level_start_mono = time.monotonic()
        self.timer_after_id: str | None = None

        self.score = 0
        self.moves = 0
        self.game_over = False
        self.level_cleared = False
        self.game_over_reason = ""
        self.action_box: tuple[float, float, float, float] | None = None
        self.next_level_box: tuple[float, float, float, float] | None = None

        self.fast_test_mode = False
        self.status_banner = ""

        self.selected: tuple[int, int] | None = None
        self.drag_start_cell: tuple[int, int] | None = None
        self.drag_start_pos: tuple[float, float] | None = None
        self.drag_triggered = False

        self.board: list[list[Piece | None]] = []
        self.reinforced: set[tuple[int, int]] = set()
        self.highlighted: set[tuple[int, int]] = set()
        self.match_pulse_phase = 0.0
        self.match_anim_id: str | None = None
        self.sparks: list[tuple[float, float, float, str]] = []
        self.shake_offset: tuple[float, float] = (0.0, 0.0)
        self.animating = False
        self.floating_pieces: list[tuple[Piece, float, float, float]] = []
        self.hidden_cells: set[tuple[int, int]] = set()

        self.setup_level(level=1, keep_score=False)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Configure>", self.on_resize)
        self.root.bind("<Return>", lambda _e: self.on_start_hotkey())
        self.root.bind("<space>", lambda _e: self.on_start_hotkey())
        self.root.bind("<r>", lambda _e: self.on_r_key())
        self.root.bind("<R>", lambda _e: self.on_r_key())
        self.schedule_timer_tick()
        self.draw()

    def on_close_request(self):
        if messagebox.askyesno(f"{APP_TITLE} {APP_VERSION}", "Haluatko varmasti sulkea pelin?"):
            self.root.destroy()

    def record_game_result(self):
        if self.run_recorded_for_end:
            return
        self.run_recorded_for_end = True
        entry = {
            "level": self.level,
            "score": self.score,
            "target": self.target_score,
            "cleared": self.level_cleared,
            "reason": self.game_over_reason or ("Läpäisty" if self.level_cleared else "Päättyi"),
            "time_str": time.strftime("%d.%m %H:%M"),
        }
        self.recent_results.insert(0, entry)
        self.recent_results = self.recent_results[:MAX_RECENT_RESULTS]
        save_recent_results(self.recent_results)

    def load_splash_image(self) -> bool:
        if not HAS_PIL:
            return False
        img_path = find_splash_image_path()
        if not img_path:
            return False
        try:
            with Image.open(img_path) as im:
                self.splash_raw_image = im.convert("RGB")
            return True
        except Exception:
            self.splash_raw_image = None
            return False

    def start_game_from_splash(self):
        if not self.show_splash:
            return
        self.show_splash = False
        self.start_button_box = None
        self.level_start_mono = time.monotonic()
        self.schedule_timer_tick()
        self.draw()

    def on_start_hotkey(self):
        if self.show_splash:
            self.start_game_from_splash()

    def remaining_seconds(self) -> float:
        if self.mode != "time":
            return 0.0
        elapsed = max(0.0, time.monotonic() - self.level_start_mono)
        return max(0.0, self.time_limit_sec - elapsed)

    def apply_mode_bonus(self, clear_set: set[tuple[int, int]]) -> str:
        if self.mode == "time":
            hourglass_count = sum(
                1
                for r, c in clear_set
                if (p := self.board[r][c]) is not None and p[0] == "hourglass"
            )
            if hourglass_count <= 0:
                return ""
            bonus_sec = hourglass_count * HOURGLASS_BONUS_SEC
            self.time_limit_sec += bonus_sec
            return f"+{int(bonus_sec)}s tiimalasista"

        compass_count = sum(
            1
            for r, c in clear_set
            if (p := self.board[r][c]) is not None and p[0] == "compass"
        )
        if compass_count <= 0:
            return ""
        bonus_moves = compass_count * COMPASS_BONUS_MOVES
        self.max_moves += bonus_moves
        return f"+{bonus_moves} siirto kompassista" if bonus_moves == 1 else f"+{bonus_moves} siirtoa kompassista"

    def schedule_timer_tick(self):
        if self.timer_after_id:
            self.root.after_cancel(self.timer_after_id)
            self.timer_after_id = None

        if self.show_splash or self.level_cleared:
            return

        if self.mode == "time" and not self.game_over:
            if self.remaining_seconds() <= 0.0:
                self.check_level_or_end_condition()
                self.draw()
            else:
                self.draw()
                self.timer_after_id = self.root.after(250, self.schedule_timer_tick)

    def swap_timing(self) -> tuple[int, int]:
        return (NORMAL_SWAP_STEPS, NORMAL_SWAP_DELAY_MS)

    def match_pause_ms(self) -> int:
        return NORMAL_MATCH_PAUSE_MS

    def drop_timing(self) -> tuple[int, int]:
        return (NORMAL_DROP_STEPS, NORMAL_DROP_DELAY_MS)

    def update_status_banner(self, extra: str = ""):
        self.status_banner = extra

    def shuffle_board_pieces(self):
        movable_positions: list[tuple[int, int]] = []
        movable_pieces: list[Piece] = []
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                p = self.board[r][c]
                if p is not None and p[0] != "stone":
                    movable_positions.append((r, c))
                    movable_pieces.append(p)

        for _ in range(25):
            random.shuffle(movable_pieces)
            for (r, c), p in zip(movable_positions, movable_pieces):
                self.board[r][c] = p
            if not self.find_match_groups()["matched"] and self.find_all_valid_moves():
                break

        self.update_status_banner("Lauta sekoitettiin")
        self.draw()

    def find_all_valid_moves(self) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        valid: list[tuple[tuple[int, int], tuple[int, int]]] = []
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                if not self.is_swappable(r, c):
                    continue
                for dr, dc in ((0, 1), (1, 0)):
                    nr, nc = r + dr, c + dc
                    if not self.in_bounds(nr, nc) or not self.is_swappable(nr, nc):
                        continue
                    pa = self.board[r][c]
                    pb = self.board[nr][nc]
                    if (pa and pa[1] is not None) and (pb and pb[1] is not None):
                        valid.append(((r, c), (nr, nc)))
                        continue
                    if (pa and pa[1] == "all") or (pb and pb[1] == "all"):
                        valid.append(((r, c), (nr, nc)))
                        continue
                    self.swap_board((r, c), (nr, nc))
                    has_match = bool(self.find_match_groups()["matched"])
                    self.swap_board((r, c), (nr, nc))
                    if has_match:
                        valid.append(((r, c), (nr, nc)))
        return valid

    def out_of_limit(self) -> bool:
        if self.mode == "time":
            return self.remaining_seconds() <= 0.0
        return self.moves >= self.max_moves

    def limit_expired_reason(self) -> str:
        return "Aika loppui" if self.mode == "time" else "Siirrot loppuivat"

    def mark_level_cleared(self):
        if self.game_over or self.level_cleared:
            return
        self.level_cleared = True
        self.selected = None
        self.drag_start_cell = None
        self.drag_start_pos = None
        self.drag_triggered = False
        self.update_status_banner(f"Taso {self.level} tavoite täynnä — paina Seuraava")
        self.schedule_timer_tick()
        self.draw()

    def advance_to_next_level(self):
        if self.animating or self.game_over or not self.level_cleared:
            return
        self.setup_level(self.level + 1, keep_score=True)

    def finish_whole_game(self, reason: str, cleared: bool = False):
        if self.game_over:
            return
        self.game_over = True
        self.level_cleared = cleared
        self.game_over_reason = reason
        self.selected = None
        self.drag_start_cell = None
        self.drag_start_pos = None
        self.drag_triggered = False
        self.record_game_result()
        self.schedule_timer_tick()
        self.draw()

    def handle_no_moves_available(self):
        if self.out_of_limit():
            if self.score >= self.target_score:
                self.mark_level_cleared()
            else:
                self.finish_whole_game(self.limit_expired_reason())
            return

        self.shuffle_board_pieces()
        if not self.find_all_valid_moves():
            if self.score >= self.target_score:
                self.mark_level_cleared()
            else:
                self.finish_whole_game("Ei mahdollisia siirtoja")

    def active_symbols(self) -> list[str]:
        pool = list(TIME_MODE_SYMBOLS if self.mode == "time" else MOVES_MODE_SYMBOLS)
        if self.cfg["extra_symbol"]:
            pool.append(EXTRA_SYMBOL)
        dice_count = self.cfg["dice_count"]
        if dice_count > 0:
            pool.extend(DICE_SYMBOLS[:dice_count])
        return pool

    def on_r_key(self):
        if self.show_splash:
            self.start_game_from_splash()
            return
        if self.level_cleared:
            return
        if self.game_over:
            self.setup_level(1, keep_score=False)
        else:
            self.setup_level(self.level, keep_score=False)

    def setup_level(self, level: int, keep_score: bool = False):
        if self.animating:
            return
        if self.match_anim_id:
            self.root.after_cancel(self.match_anim_id)
            self.match_anim_id = None

        prev_target = self.target_score
        self.level = max(1, level)
        self.cfg = level_config(self.level)
        self.mode = self.cfg["mode"]
        self.grid_size = self.cfg["grid_size"]

        base_target = self.cfg["target_score"]
        if keep_score:
            # Tavoite nousee jatkuvasti jokaisella tasolla ja pysyy aina pisteiden sekä edellisen tavoitteen yläpuolella
            step_inc = 950 + self.level * 480
            min_from_prev = prev_target + step_inc
            min_from_score = self.score + step_inc
            raw_target = max(base_target, min_from_prev, min_from_score)
            self.target_score = ((raw_target + 49) // 50) * 50
        else:
            self.score = 0
            self.target_score = base_target

        self.max_moves = self.cfg["max_moves"]
        self.time_limit_sec = self.cfg["time_limit_sec"]
        self.level_start_mono = time.monotonic()

        self.moves = 0
        self.game_over = False
        self.level_cleared = False
        self.game_over_reason = ""
        self.run_recorded_for_end = False
        self.action_box = None
        self.next_level_box = None
        self.update_status_banner()
        self.selected = None
        self.drag_start_cell = None
        self.drag_start_pos = None
        self.drag_triggered = False
        self.highlighted.clear()
        self.match_pulse_phase = 0.0
        self.sparks.clear()
        self.shake_offset = (0.0, 0.0)
        self.floating_pieces.clear()
        self.hidden_cells.clear()
        self.reinforced.clear()

        self.recompute_layout(self.win_w, self.win_h)

        self.board = [
            [self.random_piece() for _ in range(self.grid_size)]
            for _ in range(self.grid_size)
        ]

        if self.cfg["stone_cells"]:
            stone_count = min(8, 2 + (self.level - 10) // 2)
            placed = 0
            attempts = 0
            while placed < stone_count and attempts < 80:
                r = random.randrange(self.grid_size)
                c = random.randrange(self.grid_size)
                if self.board[r][c] != ("stone", None):
                    self.board[r][c] = ("stone", None)
                    placed += 1
                attempts += 1

        while self.find_match_groups()["matched"]:
            for r, c in self.find_match_groups()["matched"]:
                if self.board[r][c] != ("stone", None):
                    self.board[r][c] = self.random_piece()

        if self.cfg["reinforced_cells"]:
            reinf_count = min(14, 3 + (self.level - 5) * 2)
            while len(self.reinforced) < reinf_count:
                r = random.randrange(self.grid_size)
                c = random.randrange(self.grid_size)
                if self.board[r][c] != ("stone", None):
                    self.reinforced.add((r, c))

        if not self.find_all_valid_moves():
            self.shuffle_board_pieces()

        self.schedule_timer_tick()
        self.draw()

    def recompute_layout(self, width: int, height: int):
        self.win_w = max(320, width)
        self.win_h = max(320, height)
        top_hud = 76
        bottom_margin = 44
        side_margin = min(48, max(16, self.win_w // 24))

        avail_w = max(160, self.win_w - side_margin * 2)
        avail_h = max(160, self.win_h - top_hud - bottom_margin)
        self.cell_size = max(28, min(avail_w // self.grid_size, avail_h // self.grid_size))

        board_px = self.cell_size * self.grid_size
        self.board_left = (self.win_w - board_px) / 2.0
        self.board_top = top_hud + (avail_h - board_px) / 2.0

    def on_resize(self, event: tk.Event):
        if event.width > 1 and event.height > 1:
            self.recompute_layout(event.width, event.height)
            self.draw()

    def random_piece(self) -> Piece:
        return (random.choice(self.active_symbols()), None)

    def is_stone(self, r: int, c: int) -> bool:
        p = self.board[r][c]
        return p is not None and p[0] == "stone"

    def is_swappable(self, r: int, c: int) -> bool:
        p = self.board[r][c]
        return p is not None and p[0] != "stone"

    def check_level_or_end_condition(self):
        if self.game_over or self.level_cleared:
            return
        if self.score >= self.target_score:
            self.mark_level_cleared()
        elif self.out_of_limit():
            self.finish_whole_game(self.limit_expired_reason())
        elif not self.find_all_valid_moves():
            self.handle_no_moves_available()

    def cell_origin(self, r: float, c: float) -> tuple[float, float]:
        return (
            self.board_left + c * self.cell_size,
            self.board_top + r * self.cell_size,
        )

    def pointer_to_cell(self, x: float, y: float) -> tuple[int, int] | None:
        c = int((x - self.board_left) // self.cell_size)
        r = int((y - self.board_top) // self.cell_size)
        if self.in_bounds(r, c):
            return (r, c)
        return None

    def in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.grid_size and 0 <= c < self.grid_size

    def are_adjacent(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        (r1, c1), (r2, c2) = a, b
        return abs(r1 - r2) + abs(c1 - c2) == 1

    def swap_board(self, a: tuple[int, int], b: tuple[int, int]):
        r1, c1 = a
        r2, c2 = b
        self.board[r1][c1], self.board[r2][c2] = self.board[r2][c2], self.board[r1][c1]

    def spawn_sparks_for_cells(self, cells: set[tuple[int, int]], per_cell: int = 4):
        sparks: list[tuple[float, float, float, str]] = []
        for r, c in cells:
            piece = self.board[r][c]
            sym = piece[0] if piece else "star"
            color = SYMBOL_COLORS.get(sym, ACCENT_BLUE)
            x0, y0 = self.cell_origin(r, c)
            cx = x0 + self.cell_size * 0.5
            cy = y0 + self.cell_size * 0.5
            step_ang = (2.0 * math.pi) / max(1, per_cell)
            for k in range(per_cell):
                ang = k * step_ang + ((r * 3 + c * 5) % 7) * 0.25
                dist = self.cell_size * (0.25 + 0.12 * (k % 2))
                sparks.append((
                    cx + math.cos(ang) * dist,
                    cy + math.sin(ang) * dist,
                    max(2.2, self.cell_size * 0.042),
                    color,
                ))
        self.sparks = sparks

    def animate_match_highlight(self, on_done, shake_px: float = 0.0):
        total_ms = self.match_pause_ms()
        steps = 8
        step_delay = max(6, total_ms // steps)

        def tick(idx: int):
            progress = idx / max(1, steps)
            self.match_pulse_phase = math.sin(progress * math.pi)
            if shake_px > 0.0:
                mag = shake_px * (1.0 - progress) * math.sin(progress * math.pi * 5.0)
                self.shake_offset = (mag, -mag * 0.7)
            else:
                self.shake_offset = (0.0, 0.0)
            self.draw()
            if idx < steps:
                self.match_anim_id = self.root.after(step_delay, lambda: tick(idx + 1))
            else:
                self.match_anim_id = None
                self.match_pulse_phase = 0.0
                self.shake_offset = (0.0, 0.0)
                on_done()

        tick(1)

    def animate_swap(self, a: tuple[int, int], b: tuple[int, int], on_done):
        swap_steps, swap_delay = self.swap_timing()
        self.animating = True
        piece_a = self.board[a[0]][a[1]]
        piece_b = self.board[b[0]][b[1]]
        start_a = self.cell_origin(*a)
        start_b = self.cell_origin(*b)

        self.hidden_cells = {a, b}

        def step(i: int):
            t = i / swap_steps
            eased = ease_in_out_cubic(t)
            arc = math.sin(t * math.pi) * (self.cell_size * 0.055)

            ax = start_a[0] + (start_b[0] - start_a[0]) * eased
            ay = start_a[1] + (start_b[1] - start_a[1]) * eased - arc
            bx = start_b[0] + (start_a[0] - start_b[0]) * eased
            by = start_b[1] + (start_a[1] - start_b[1]) * eased + arc
            scale = 1.0 + 0.07 * math.sin(t * math.pi)

            self.floating_pieces = []
            if piece_a:
                self.floating_pieces.append((piece_a, ax, ay, scale))
            if piece_b:
                self.floating_pieces.append((piece_b, bx, by, scale))

            self.draw()

            if i < swap_steps:
                self.root.after(swap_delay, lambda: step(i + 1))
            else:
                self.floating_pieces.clear()
                self.hidden_cells.clear()
                self.animating = False
                on_done()

        step(1)

    def break_adjacent_stones(self, cleared_cells: set[tuple[int, int]]) -> int:
        stones_broken = 0
        stone_targets: set[tuple[int, int]] = set()
        for r, c in cleared_cells:
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if self.in_bounds(nr, nc) and self.is_stone(nr, nc):
                    stone_targets.add((nr, nc))
        for sr, sc in stone_targets:
            self.board[sr][sc] = None
            stones_broken += 1
        return stones_broken

    def activate_special_combo_swap(self, a: tuple[int, int], b: tuple[int, int]):
        """Iso räjäytys kahden erikoisnapin yhdistyessä."""
        self.moves += 1
        pa = self.board[a[0]][a[1]]
        pb = self.board[b[0]][b[1]]
        sa = pa[1] if pa else None
        sb = pb[1] if pb else None

        initial_clear: set[tuple[int, int]] = {a, b}
        banner_msg = "Erikoisräjäytys!"
        shake_mag = max(5.0, self.cell_size * 0.1)

        if sa == "all" and sb == "all":
            for r in range(self.grid_size):
                for c in range(self.grid_size):
                    if not self.is_stone(r, c):
                        initial_clear.add((r, c))
            banner_msg = "Koko ruudun erikoisräjäytys!"
            shake_mag = max(10.0, self.cell_size * 0.18)
        elif sa == "all" or sb == "all":
            other = pb if sa == "all" else pa
            target_sym = other[0] if other else None
            if target_sym:
                for r in range(self.grid_size):
                    for c in range(self.grid_size):
                        piece = self.board[r][c]
                        if piece and piece[0] == target_sym and not self.is_stone(r, c):
                            initial_clear.add((r, c))
            for pos in (a, b):
                pr, pc = pos
                for dr in range(-2, 3):
                    for dc in range(-2, 3):
                        nr, nc = pr + dr, pc + dc
                        if self.in_bounds(nr, nc) and not self.is_stone(nr, nc):
                            initial_clear.add((nr, nc))
            banner_msg = "Suuri erikoisräjäytys!"
            shake_mag = max(8.0, self.cell_size * 0.14)
        else:
            for pos in (a, b):
                pr, pc = pos
                for col in range(self.grid_size):
                    if not self.is_stone(pr, col):
                        initial_clear.add((pr, col))
                for row in range(self.grid_size):
                    if not self.is_stone(row, pc):
                        initial_clear.add((row, pc))
                for dr in range(-2, 3):
                    for dc in range(-2, 3):
                        nr, nc = pr + dr, pc + dc
                        if self.in_bounds(nr, nc) and not self.is_stone(nr, nc):
                            initial_clear.add((nr, nc))
            banner_msg = "Yhdistelmäräjäytys!"
            shake_mag = max(7.0, self.cell_size * 0.12)

        clear_set = self.expand_special_effects(initial_clear)
        self.animating = True
        self.highlighted = set(clear_set)
        self.spawn_sparks_for_cells(clear_set, per_cell=6)
        self.update_status_banner(banner_msg)
        self.draw()

        def after_pause():
            bonus_msg = self.apply_mode_bonus(clear_set)
            reinf_hit = len(clear_set & self.reinforced)
            self.reinforced -= clear_set
            stones_hit = self.break_adjacent_stones(clear_set)
            self.score += int(len(clear_set) * 20 + reinf_hit * 45 + stones_hit * 55)
            self.highlighted.clear()
            self.sparks.clear()
            if bonus_msg:
                self.update_status_banner(f"{banner_msg} · {bonus_msg}")

            for r, c in clear_set:
                if not self.is_stone(r, c):
                    self.board[r][c] = None

            falling = self.plan_drop_and_refill()
            self.draw()

            def after_chain():
                self.check_level_or_end_condition()
                self.schedule_timer_tick()
                self.draw()

            self.animate_drop(
                falling,
                on_done=lambda: self.resolve_chain(
                    combo_count=1,
                    preferred_cells=None,
                    on_complete=after_chain,
                ),
            )

        self.animate_match_highlight(after_pause, shake_px=shake_mag)

    def activate_all_symbol_swap(self, a: tuple[int, int], b: tuple[int, int]):
        self.moves += 1
        pa = self.board[a[0]][a[1]]
        pb = self.board[b[0]][b[1]]

        if pa and pa[1] == "all" and pb and pb[0] != "stone":
            target_sym = pb[0]
            all_pos, other_pos = a, b
        elif pb and pb[1] == "all" and pa and pa[0] != "stone":
            target_sym = pa[0]
            all_pos, other_pos = b, a
        else:
            return

        initial_clear: set[tuple[int, int]] = {all_pos, other_pos}
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                piece = self.board[r][c]
                if piece and piece[0] == target_sym:
                    initial_clear.add((r, c))

        clear_set = self.expand_special_effects(initial_clear)
        self.animating = True
        self.highlighted = set(clear_set)
        self.spawn_sparks_for_cells(clear_set)
        self.draw()

        def after_pause():
            bonus_msg = self.apply_mode_bonus(clear_set)
            reinf_hit = len(clear_set & self.reinforced)
            self.reinforced -= clear_set
            stones_hit = self.break_adjacent_stones(clear_set)
            self.score += int(len(clear_set) * 15 + reinf_hit * 40 + stones_hit * 50)
            self.highlighted.clear()
            self.sparks.clear()
            if bonus_msg:
                self.update_status_banner(bonus_msg)

            for r, c in clear_set:
                self.board[r][c] = None

            falling = self.plan_drop_and_refill()
            self.draw()

            def after_chain():
                self.check_level_or_end_condition()
                self.schedule_timer_tick()
                self.draw()

            self.animate_drop(
                falling,
                on_done=lambda: self.resolve_chain(
                    combo_count=1,
                    preferred_cells=None,
                    on_complete=after_chain,
                ),
            )

        self.animate_match_highlight(after_pause)

    def try_swap_pair(self, a: tuple[int, int], b: tuple[int, int]):
        if self.show_splash or self.game_over or self.level_cleared or not self.are_adjacent(a, b) or self.animating:
            return
        if self.mode == "time" and self.remaining_seconds() <= 0.0:
            self.check_level_or_end_condition()
            self.draw()
            return
        if not self.is_swappable(*a) or not self.is_swappable(*b):
            return

        self.selected = None
        self.drag_start_cell = None
        self.drag_start_pos = None
        self.drag_triggered = False
        self.draw()

        pa = self.board[a[0]][a[1]]
        pb = self.board[b[0]][b[1]]
        both_special = (pa is not None and pa[1] is not None) and (pb is not None and pb[1] is not None)
        has_all = (pa is not None and pa[1] == "all") or (pb is not None and pb[1] == "all")

        if both_special:
            def after_combo_swap():
                self.swap_board(a, b)
                self.activate_special_combo_swap(a, b)

            self.animate_swap(a, b, after_combo_swap)
            return

        if has_all:
            def after_all_swap():
                self.swap_board(a, b)
                self.activate_all_symbol_swap(a, b)

            self.animate_swap(a, b, after_all_swap)
            return

        def after_swap():
            self.swap_board(a, b)
            if self.find_match_groups()["matched"]:
                self.moves += 1

                def after_chain():
                    self.check_level_or_end_condition()
                    self.schedule_timer_tick()
                    self.draw()

                self.resolve_chain(
                    combo_count=0,
                    preferred_cells={a, b},
                    on_complete=after_chain,
                )
            else:
                self.swap_board(a, b)
                self.animate_swap(a, b, self.draw)

        self.animate_swap(a, b, after_swap)

    def find_match_groups(self, preferred_cells: set[tuple[int, int]] | None = None) -> dict:
        h_runs: list[tuple[str, list[tuple[int, int]]]] = []
        v_runs: list[tuple[str, list[tuple[int, int]]]] = []

        for r in range(self.grid_size):
            run_start = 0
            for c in range(1, self.grid_size + 1):
                cur_p = self.board[r][c] if c < self.grid_size else None
                start_p = self.board[r][run_start]
                same = (
                    cur_p is not None
                    and start_p is not None
                    and cur_p[0] != "stone"
                    and start_p[0] != "stone"
                    and cur_p[0] == start_p[0]
                )
                if not same:
                    if start_p is not None and start_p[0] != "stone" and c - run_start >= 3:
                        cells = [(r, k) for k in range(run_start, c)]
                        h_runs.append((start_p[0], cells))
                    run_start = c

        for c in range(self.grid_size):
            run_start = 0
            for r in range(1, self.grid_size + 1):
                cur_p = self.board[r][c] if r < self.grid_size else None
                start_p = self.board[run_start][c]
                same = (
                    cur_p is not None
                    and start_p is not None
                    and cur_p[0] != "stone"
                    and start_p[0] != "stone"
                    and cur_p[0] == start_p[0]
                )
                if not same:
                    if start_p is not None and start_p[0] != "stone" and r - run_start >= 3:
                        cells = [(k, c) for k in range(run_start, r)]
                        v_runs.append((start_p[0], cells))
                    run_start = r

        matched: set[tuple[int, int]] = set()
        for _sym, cells in h_runs:
            matched.update(cells)
        for _sym, cells in v_runs:
            matched.update(cells)

        spawns: list[tuple[int, int, str, str]] = []
        used_spawn_cells: set[tuple[int, int]] = set()
        used_h = [False] * len(h_runs)
        used_v = [False] * len(v_runs)

        def pick_anchor(cells: list[tuple[int, int]]) -> tuple[int, int]:
            if preferred_cells:
                for pos in cells:
                    if pos in preferred_cells and pos not in used_spawn_cells:
                        return pos
            for pos in cells:
                if pos not in used_spawn_cells:
                    return pos
            return cells[len(cells) // 2]

        for i, (sym, cells) in enumerate(h_runs):
            if len(cells) >= 5:
                used_h[i] = True
                r_pos, c_pos = pick_anchor(cells)
                spawns.append((r_pos, c_pos, sym, "all"))
                used_spawn_cells.add((r_pos, c_pos))

        for j, (sym, cells) in enumerate(v_runs):
            if used_v[j]:
                continue
            if len(cells) >= 5:
                used_v[j] = True
                r_pos, c_pos = pick_anchor(cells)
                spawns.append((r_pos, c_pos, sym, "all"))
                used_spawn_cells.add((r_pos, c_pos))

        for i, (h_sym, h_cells) in enumerate(h_runs):
            if used_h[i]:
                continue
            h_set = set(h_cells)
            for j, (v_sym, v_cells) in enumerate(v_runs):
                if used_v[j] or h_sym != v_sym:
                    continue
                overlap = [pos for pos in v_cells if pos in h_set]
                if overlap:
                    used_h[i] = True
                    used_v[j] = True
                    anchor = overlap[0]
                    if preferred_cells:
                        for pos in overlap:
                            if pos in preferred_cells:
                                anchor = pos
                                break
                    spawns.append((anchor[0], anchor[1], h_sym, "bomb"))
                    used_spawn_cells.add(anchor)

        for i, (sym, cells) in enumerate(h_runs):
            if used_h[i]:
                continue
            if len(cells) >= 4:
                r_pos, c_pos = pick_anchor(cells)
                spawns.append((r_pos, c_pos, sym, "row"))
                used_spawn_cells.add((r_pos, c_pos))

        for j, (sym, cells) in enumerate(v_runs):
            if used_v[j]:
                continue
            if len(cells) >= 4:
                r_pos, c_pos = pick_anchor(cells)
                spawns.append((r_pos, c_pos, sym, "col"))
                used_spawn_cells.add((r_pos, c_pos))

        return {"matched": matched, "spawns": spawns}

    def expand_special_effects(self, initial_cells: set[tuple[int, int]]) -> set[tuple[int, int]]:
        to_clear = set(initial_cells)
        queue = list(initial_cells)
        processed: set[tuple[int, int]] = set()

        while queue:
            r, c = queue.pop(0)
            if (r, c) in processed:
                continue
            processed.add((r, c))

            piece = self.board[r][c]
            if not piece or piece[0] == "stone":
                continue
            _sym, special = piece
            if not special:
                continue

            triggered: list[tuple[int, int]] = []
            if special == "row":
                for col in range(self.grid_size):
                    if not self.is_stone(r, col):
                        triggered.append((r, col))
            elif special == "col":
                for row in range(self.grid_size):
                    if not self.is_stone(row, c):
                        triggered.append((row, c))
            elif special == "bomb":
                for dr in range(-1, 2):
                    for dc in range(-1, 2):
                        nr, nc = r + dr, c + dc
                        if self.in_bounds(nr, nc) and not self.is_stone(nr, nc):
                            triggered.append((nr, nc))

            for pos in triggered:
                if pos not in to_clear:
                    to_clear.add(pos)
                    queue.append(pos)

        return to_clear

    def plan_drop_and_refill(self):
        falling: list[tuple[Piece, float, int, int]] = []

        for c in range(self.grid_size):
            write_row = self.grid_size - 1
            for r in range(self.grid_size - 1, -1, -1):
                piece = self.board[r][c]
                if piece is not None and piece[0] == "stone":
                    write_row = r - 1
                    continue
                if piece is not None:
                    while write_row >= 0 and self.is_stone(write_row, c):
                        write_row -= 1
                    if write_row >= 0 and write_row != r:
                        self.board[write_row][c] = piece
                        self.board[r][c] = None
                        falling.append((piece, float(r), write_row, c))
                    write_row -= 1

            spawn_offset = -1
            for r in range(write_row, -1, -1):
                if self.is_stone(r, c):
                    continue
                new_piece = self.random_piece()
                self.board[r][c] = new_piece
                falling.append((new_piece, float(spawn_offset), r, c))
                spawn_offset -= 1

        return falling

    def animate_drop(self, falling: list[tuple[Piece, float, int, int]], on_done):
        if not falling:
            self.floating_pieces.clear()
            self.hidden_cells.clear()
            self.animating = False
            on_done()
            return

        drop_steps, drop_delay = self.drop_timing()
        self.animating = True
        self.hidden_cells = {(end_r, c) for _p, _sr, end_r, c in falling}

        def step(i: int):
            t = i / drop_steps
            eased = ease_out_smooth_drop(t)
            stretch = 1.0 + 0.03 * math.sin(min(1.0, t * 1.1) * math.pi)

            pieces: list[tuple[Piece, float, float, float]] = []
            for piece, start_r, end_r, c in falling:
                cur_r = start_r + (end_r - start_r) * eased
                px, py = self.cell_origin(cur_r, float(c))
                pieces.append((piece, px, py, stretch))

            self.floating_pieces = pieces
            self.draw()

            if i < drop_steps:
                self.root.after(drop_delay, lambda: step(i + 1))
            else:
                self.floating_pieces.clear()
                self.hidden_cells.clear()
                self.animating = False
                on_done()

        step(1)

    def resolve_chain(
        self,
        combo_count: int = 0,
        preferred_cells: set[tuple[int, int]] | None = None,
        on_complete=None,
    ):
        if combo_count >= MAX_CHAIN_STEPS:
            self.highlighted.clear()
            self.sparks.clear()
            self.floating_pieces.clear()
            self.hidden_cells.clear()
            self.animating = False
            self.draw()
            if on_complete:
                on_complete()
            return

        info = self.find_match_groups(preferred_cells if combo_count == 0 else None)
        base_matches = info["matched"]

        if not base_matches:
            self.highlighted.clear()
            self.sparks.clear()
            self.floating_pieces.clear()
            self.hidden_cells.clear()
            self.animating = False
            self.draw()
            if on_complete:
                on_complete()
            return

        full_clear = self.expand_special_effects(base_matches)
        self.animating = True
        self.highlighted = set(full_clear)
        self.spawn_sparks_for_cells(full_clear)
        self.draw()

        def after_pause():
            current_info = self.find_match_groups(preferred_cells if combo_count == 0 else None)
            if not current_info["matched"]:
                self.highlighted.clear()
                self.sparks.clear()
                self.animating = False
                self.draw()
                if on_complete:
                    on_complete()
                return

            clear_set = self.expand_special_effects(current_info["matched"])
            bonus_msg = self.apply_mode_bonus(clear_set)
            reinf_hit = len(clear_set & self.reinforced)
            self.reinforced -= clear_set
            stones_hit = self.break_adjacent_stones(clear_set)

            multiplier = 1 + combo_count * 0.25
            self.score += int((len(clear_set) * 10 + reinf_hit * 35 + stones_hit * 45) * multiplier)
            self.highlighted.clear()
            self.sparks.clear()
            if bonus_msg:
                self.update_status_banner(bonus_msg)

            for r, c in clear_set:
                if not self.is_stone(r, c):
                    self.board[r][c] = None

            for sr, sc, sym, special_type in current_info["spawns"]:
                if not self.is_stone(sr, sc):
                    self.board[sr][sc] = (sym, special_type)

            falling = self.plan_drop_and_refill()
            self.draw()

            self.animate_drop(
                falling,
                on_done=lambda: self.resolve_chain(combo_count + 1, None, on_complete),
            )

        self.animate_match_highlight(after_pause)

    def in_action_box(self, x: float, y: float) -> bool:
        if not self.action_box:
            return False
        bx0, by0, bx1, by1 = self.action_box
        return bx0 <= x <= bx1 and by0 <= y <= by1

    def in_start_button_box(self, x: float, y: float) -> bool:
        if not self.start_button_box:
            return False
        bx0, by0, bx1, by1 = self.start_button_box
        return bx0 <= x <= bx1 and by0 <= y <= by1

    def in_next_level_box(self, x: float, y: float) -> bool:
        if not self.next_level_box:
            return False
        bx0, by0, bx1, by1 = self.next_level_box
        return bx0 <= x <= bx1 and by0 <= y <= by1

    def on_press(self, event: tk.Event):
        if self.animating:
            return

        if self.show_splash:
            if self.in_start_button_box(float(event.x), float(event.y)):
                self.start_game_from_splash()
            return

        if self.game_over:
            if self.in_action_box(float(event.x), float(event.y)):
                self.setup_level(1, keep_score=False)
            return

        if self.level_cleared:
            if self.in_next_level_box(float(event.x), float(event.y)):
                self.advance_to_next_level()
            return

        if self.mode == "time" and self.remaining_seconds() <= 0.0:
            self.check_level_or_end_condition()
            self.draw()
            return

        cell = self.pointer_to_cell(event.x, event.y)
        if not cell or not self.is_swappable(*cell):
            self.selected = None
            self.drag_start_cell = None
            self.drag_start_pos = None
            self.draw()
            return

        self.drag_start_cell = cell
        self.drag_start_pos = (float(event.x), float(event.y))
        self.drag_triggered = False

    def on_drag(self, event: tk.Event):
        if self.show_splash or self.game_over or self.level_cleared or self.animating or self.drag_start_cell is None or self.drag_start_pos is None or self.drag_triggered:
            return

        dx = float(event.x) - self.drag_start_pos[0]
        dy = float(event.y) - self.drag_start_pos[1]
        threshold = max(14.0, self.cell_size * 0.25)

        if abs(dx) < threshold and abs(dy) < threshold:
            return

        r0, c0 = self.drag_start_cell
        if abs(dx) >= abs(dy):
            target = (r0, c0 + (1 if dx > 0 else -1))
        else:
            target = (r0 + (1 if dy > 0 else -1), c0)

        if self.in_bounds(*target) and self.is_swappable(*target):
            self.drag_triggered = True
            self.try_swap_pair((r0, c0), target)

    def on_release(self, event: tk.Event):
        if self.show_splash or self.game_over or self.level_cleared or self.animating:
            self.drag_start_cell = None
            self.drag_start_pos = None
            self.drag_triggered = False
            return

        if self.drag_triggered:
            self.drag_start_cell = None
            self.drag_start_pos = None
            self.drag_triggered = False
            return

        cell = self.pointer_to_cell(event.x, event.y)
        self.drag_start_cell = None
        self.drag_start_pos = None

        if not cell or not self.is_swappable(*cell):
            return

        if self.selected is None:
            self.selected = cell
            self.draw()
        elif self.selected == cell:
            self.selected = None
            self.draw()
        elif self.are_adjacent(self.selected, cell):
            self.try_swap_pair(self.selected, cell)
        else:
            self.selected = cell
            self.draw()

    def draw_rounded_box(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        r: float,
        fill: str,
        outline: str,
        width: float = 1.5,
    ):
        r = max(3.0, min(r, (x1 - x0) * 0.45, (y1 - y0) * 0.45))
        pts = [
            x0 + r, y0,
            x1 - r, y0,
            x1, y0,
            x1, y0 + r,
            x1, y1 - r,
            x1, y1,
            x1 - r, y1,
            x0 + r, y1,
            x0, y1,
            x0, y1 - r,
            x0, y0 + r,
            x0, y0,
        ]
        self.canvas.create_polygon(
            pts,
            smooth=True,
            fill=fill,
            outline=outline,
            width=width,
        )

    def draw_glass_surface(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        r: float = 12.0,
        fill: str = BG_CARD,
        outline: str = BORDER_SUBTLE,
        width: float = 1.4,
    ):
        if x1 <= x0 or y1 <= y0:
            return
        self.draw_rounded_box(x0, y0, x1, y1, r=r, fill=fill, outline=outline, width=width)
        self.canvas.create_line(
            x0 + min(r, 10.0),
            y0 + 1.2,
            x1 - min(r, 10.0),
            y0 + 1.2,
            fill="#384357",
            width=1.0,
            capstyle=tk.ROUND,
        )

    def update_splash_photo(self, max_w: int, max_h: int):
        if not HAS_PIL or self.splash_raw_image is None:
            return
        max_w = max(80, max_w)
        max_h = max(80, max_h)
        orig_w, orig_h = self.splash_raw_image.size
        scale = min(max_w / orig_w, max_h / orig_h)
        target_w = max(1, int(orig_w * scale))
        target_h = max(1, int(orig_h * scale))

        if self.splash_rendered_size != (target_w, target_h) or self.splash_photo is None:
            resized = self.splash_raw_image.resize((target_w, target_h), Image.Resampling.LANCZOS)
            self.splash_photo = ImageTk.PhotoImage(resized)
            self.splash_rendered_size = (target_w, target_h)

    def draw_splash_screen(self):
        self.start_button_box = None
        w = float(self.win_w)
        h = float(self.win_h)
        cx = w / 2.0

        title_sz = max(20, min(32, int(min(w, h) / 23)))
        sub_sz = max(10, min(14, int(min(w, h) / 48)))
        btn_sz = max(11, min(15, int(min(w, h) / 42)))

        top_pad = max(18.0, h * 0.04)
        title_y = top_pad + title_sz * 0.6
        sub_y = title_y + title_sz * 1.15

        btn_w = min(280.0, max(180.0, w * 0.34))
        btn_h = max(40.0, min(50.0, h * 0.072))
        hint_y = h - max(18.0, h * 0.035)
        btn_y1 = hint_y - max(16.0, sub_sz * 1.4)
        btn_y0 = btn_y1 - btn_h

        img_top = sub_y + max(14.0, sub_sz * 1.2)
        img_bottom = btn_y0 - max(14.0, h * 0.025)
        avail_w = max(120, int(w - max(32.0, w * 0.08) * 2))
        avail_h = max(100, int(img_bottom - img_top))

        self.canvas.create_text(
            cx, title_y,
            text=APP_TITLE.upper(),
            fill=TEXT_PRIMARY,
            font=("Segoe UI", title_sz, "bold"),
        )
        self.canvas.create_text(
            cx, sub_y,
            text=f"{APP_VERSION} · Aikatasoilla +5s tiimalasista · Siirtotasoilla +1 siirto kompassista",
            fill=TEXT_SECONDARY,
            font=("Segoe UI", sub_sz),
        )

        self.update_splash_photo(avail_w, avail_h)
        if self.splash_photo is not None and self.splash_rendered_size is not None:
            pw, ph = self.splash_rendered_size
            img_cy = (img_top + img_bottom) / 2.0
            ix0 = cx - pw / 2.0
            iy0 = img_cy - ph / 2.0
            ix1 = cx + pw / 2.0
            iy1 = img_cy + ph / 2.0

            self.draw_glass_surface(
                ix0 - 8, iy0 - 8, ix1 + 8, iy1 + 8,
                r=12.0,
                fill=BG_CARD,
                outline=BORDER_SUBTLE,
                width=1.4,
            )
            self.canvas.create_image(cx, img_cy, image=self.splash_photo, anchor="center")

        bx0 = cx - btn_w / 2.0
        bx1 = cx + btn_w / 2.0
        self.start_button_box = (bx0, btn_y0, bx1, btn_y1)

        self.draw_glass_surface(
            bx0, btn_y0, bx1, btn_y1,
            r=10.0,
            fill="#24384E",
            outline=BORDER_ACCENT,
            width=1.6,
        )
        self.canvas.create_text(
            cx, (btn_y0 + btn_y1) / 2.0,
            text="Aloita peli",
            fill=TEXT_PRIMARY,
            font=("Segoe UI", btn_sz, "bold"),
        )

        self.canvas.create_text(
            cx, hint_y,
            text="Paina Enter tai Väli aloittaaksesi",
            fill=TEXT_SECONDARY,
            font=("Segoe UI", max(9, sub_sz - 1)),
        )

    def format_hud_limit(self) -> str:
        if self.mode == "time":
            sec_left = max(0, int(self.remaining_seconds() + 0.999))
            return f"Aika: {sec_left}s"
        moves_left = max(0, self.max_moves - self.moves)
        return f"Siirtoja: {moves_left}"

    def draw(self):
        self.canvas.delete("all")
        self.action_box = None
        self.next_level_box = None

        if self.show_splash:
            self.draw_splash_screen()
            return

        self.start_button_box = None
        sx, sy = self.shake_offset
        board_px = self.cell_size * self.grid_size
        left = self.board_left + sx
        top = self.board_top + sy
        right = left + board_px
        bottom = top + board_px

        limit_str = self.format_hud_limit()
        hud_font_size = max(10, min(14, int(board_px / 44)))
        hint_font_size = max(9, min(11, int(board_px / 58)))

        if board_px < 460:
            hud_text = f"L{self.level} ({self.grid_size}x{self.grid_size}) · {self.score}/{self.target_score} · {limit_str}"
            hint_text = "[R]"
        elif board_px < 640:
            hud_text = f"Level {self.level} [{self.grid_size}x{self.grid_size}] · {self.score}/{self.target_score} · {limit_str}"
            hint_text = "[R] Uusi"
        else:
            hud_text = f"Level {self.level} ({self.grid_size}×{self.grid_size}) · Pisteet: {self.score}/{self.target_score} · {limit_str}"
            hint_text = "[R] Aloita taso alusta"

        bar_pad_x = max(8.0, self.cell_size * 0.1)
        bar_h = max(32.0, hud_font_size * 2.35)
        bar_y0 = max(8.0, top - bar_h - 10.0)
        bar_y1 = bar_y0 + bar_h
        self.draw_glass_surface(
            left - bar_pad_x,
            bar_y0,
            right + bar_pad_x,
            bar_y1,
            r=10.0,
            fill=BG_ELEVATED,
            outline=BORDER_SUBTLE,
            width=1.3,
        )

        hud_cy = (bar_y0 + bar_y1) / 2.0
        self.canvas.create_text(
            left + 8.0,
            hud_cy,
            anchor="w",
            text=hud_text,
            fill=TEXT_PRIMARY,
            font=("Segoe UI", hud_font_size, "bold"),
        )
        self.canvas.create_text(
            right - 8.0,
            hud_cy,
            anchor="e",
            text=hint_text,
            fill=TEXT_SECONDARY,
            font=("Segoe UI", hint_font_size),
        )

        if self.status_banner:
            banner_y = max(10.0, bar_y0 - 13.0)
            self.canvas.create_text(
                (left + right) / 2.0,
                banner_y,
                anchor="center",
                text=self.status_banner,
                fill=ACCENT_GOLD,
                font=("Segoe UI", max(9, hint_font_size), "bold"),
            )

        pad_frame = max(5.0, self.cell_size * 0.06)
        self.draw_glass_surface(
            left - pad_frame,
            top - pad_frame,
            right + pad_frame,
            bottom + pad_frame,
            r=12.0,
            fill=BG_CARD,
            outline=BORDER_SUBTLE,
            width=1.4,
        )

        for r in range(self.grid_size):
            for c in range(self.grid_size):
                x0 = left + c * self.cell_size
                y0 = top + r * self.cell_size
                x1 = x0 + self.cell_size
                y1 = y0 + self.cell_size

                is_selected = self.selected == (r, c)
                is_matched = (r, c) in self.highlighted
                is_reinf = (r, c) in self.reinforced

                if is_matched:
                    cell_bg = BG_TILE_MATCH
                elif is_selected:
                    cell_bg = BG_TILE_SELECT
                else:
                    cell_bg = BG_TILE_EVEN if (r + c) % 2 == 0 else BG_TILE_ODD

                self.canvas.create_rectangle(
                    x0,
                    y0,
                    x1,
                    y1,
                    fill=cell_bg,
                    outline=BORDER_SUBTLE,
                    width=1,
                )

                if is_reinf:
                    step = max(8.0, self.cell_size * 0.24)
                    offset = 0.0
                    while offset < self.cell_size:
                        lx0 = x0 + offset
                        ly0 = y0
                        lx1 = x0
                        ly1 = y0 + offset
                        if lx0 > x1:
                            ly0 += lx0 - x1
                            lx0 = x1
                        if ly1 > y1:
                            lx1 += ly1 - y1
                            ly1 = y1
                        self.canvas.create_line(
                            lx0, ly0, lx1, ly1,
                            fill="#46566E",
                            width=1.0,
                        )
                        offset += step

                if is_selected:
                    pad = max(3.5, self.cell_size * 0.055)
                    self.draw_rounded_box(
                        x0 + pad, y0 + pad, x1 - pad, y1 - pad,
                        r=8.0,
                        fill="",
                        outline=SELECT_RING,
                        width=2.0,
                    )

        for r in range(self.grid_size):
            for c in range(self.grid_size):
                if (r, c) in self.hidden_cells:
                    continue
                piece = self.board[r][c]
                if not piece:
                    continue
                x0 = left + c * self.cell_size
                y0 = top + r * self.cell_size
                scale = 1.0
                if (r, c) in self.highlighted and self.match_pulse_phase > 0.0:
                    scale = 1.0 + 0.08 * self.match_pulse_phase
                self.draw_piece(piece, x0, y0, x0 + self.cell_size, y0 + self.cell_size, scale=scale)

        for piece, x0, y0, scale in self.floating_pieces:
            self.draw_piece(piece, x0 + sx, y0 + sy, x0 + sx + self.cell_size, y0 + sy + self.cell_size, scale=scale)

        if self.sparks:
            fade = max(0.3, 1.0 - self.match_pulse_phase * 0.6)
            for spark_x, spark_y, sr, scolor in self.sparks:
                rad = max(1.6, sr * fade)
                self.canvas.create_oval(
                    spark_x + sx - rad, spark_y + sy - rad, spark_x + sx + rad, spark_y + sy + rad,
                    fill=scolor, outline="",
                )

        task_h = max(24.0, hint_font_size * 2.05)
        task_y0 = min(float(self.win_h) - task_h - 6.0, bottom + max(8.0, self.cell_size * 0.12))
        task_y1 = task_y0 + task_h
        if task_y1 <= float(self.win_h) - 4.0:
            self.draw_glass_surface(
                left - bar_pad_x,
                task_y0,
                right + bar_pad_x,
                task_y1,
                r=8.0,
                fill=BG_ELEVATED,
                outline=BORDER_SUBTLE,
                width=1.2,
            )
            mode_label = "Aikataso" if self.mode == "time" else "Siirtotaso"
            footer_left = f"{APP_TITLE} {APP_VERSION} · {mode_label}"
            footer_right = f"Tavoite: {self.target_score}"
            task_cy = (task_y0 + task_y1) / 2.0
            self.canvas.create_text(
                left + 8.0, task_cy,
                anchor="w",
                text=footer_left,
                fill=TEXT_SECONDARY,
                font=("Segoe UI", max(8, hint_font_size - 1)),
            )
            self.canvas.create_text(
                right - 8.0, task_cy,
                anchor="e",
                text=footer_right,
                fill=ACCENT_BLUE,
                font=("Segoe UI", max(8, hint_font_size - 1), "bold"),
            )

        if self.level_cleared and not self.game_over:
            self.draw_next_level_button(left, top, right, bottom)

        if self.game_over:
            self.draw_game_over_and_history(left, top, right, bottom)

    def draw_next_level_button(self, left: float, top: float, right: float, bottom: float):
        cx = (left + right) / 2.0
        btn_w = min(220.0, max(130.0, (right - left) * 0.42))
        btn_h = 38.0
        by1 = bottom - 14.0
        by0 = by1 - btn_h
        bx0 = cx - btn_w / 2.0
        bx1 = cx + btn_w / 2.0
        self.next_level_box = (bx0, by0, bx1, by1)

        self.draw_glass_surface(
            bx0, by0, bx1, by1,
            r=9.0,
            fill="#1F3A2D",
            outline=ACCENT_GREEN,
            width=1.6,
        )
        self.canvas.create_text(
            cx, (by0 + by1) / 2.0,
            text="Seuraava",
            fill=TEXT_PRIMARY,
            font=("Segoe UI", 12, "bold"),
        )

    def draw_game_over_and_history(self, left: float, top: float, right: float, bottom: float):
        cx = (left + right) / 2.0
        cy = (top + bottom) / 2.0
        board_w = right - left
        board_h = bottom - top

        box_w = min(500.0, max(280.0, board_w * 0.88))
        box_h = min(380.0, max(240.0, board_h * 0.78))

        bx0 = cx - box_w / 2.0
        by0 = cy - box_h / 2.0
        bx1 = cx + box_w / 2.0
        by1 = cy + box_h / 2.0

        border_col = ACCENT_GREEN if self.level_cleared else ACCENT_RED
        self.draw_glass_surface(
            bx0, by0, bx1, by1,
            r=14.0,
            fill=BG_CARD,
            outline=border_col,
            width=1.8,
        )

        title_sz = max(14, min(21, int(box_w / 23)))
        info_sz = max(9, min(12, int(box_w / 38)))
        btn_sz = max(10, min(13, int(box_w / 36)))

        title = "Peli päättyi"
        title_color = ACCENT_RED
        btn_label = "Aloita uusi peli"

        self.canvas.create_text(
            cx, by0 + 26.0,
            text=title,
            fill=title_color,
            font=("Segoe UI", title_sz, "bold"),
        )

        detail = self.game_over_reason if self.game_over_reason else f"Level {self.level}"
        progress_str = (
            f"Aika: {int(self.time_limit_sec - self.remaining_seconds())}s/{int(self.time_limit_sec)}s"
            if self.mode == "time"
            else f"Siirrot: {self.moves}/{self.max_moves}"
        )
        self.canvas.create_text(
            cx, by0 + 50.0,
            text=f"{detail} · Pisteet: {self.score}/{self.target_score} · {progress_str}",
            fill=TEXT_PRIMARY,
            font=("Segoe UI", info_sz),
        )

        # 5 viimeisen pelin tulokset
        hist_top = by0 + 72.0
        btn_h = max(36.0, min(44.0, box_h * 0.12))
        btn_y1 = by1 - 18.0
        btn_y0 = btn_y1 - btn_h
        hist_bottom = btn_y0 - 14.0

        self.draw_rounded_box(
            bx0 + 18.0, hist_top, bx1 - 18.0, hist_bottom,
            r=10.0,
            fill=BG_ELEVATED,
            outline=BORDER_SUBTLE,
            width=1.1,
        )
        self.canvas.create_text(
            bx0 + 30.0, hist_top + 16.0,
            anchor="w",
            text=f"Viimeisimmät {MAX_RECENT_RESULTS} tulosta",
            fill=ACCENT_GOLD,
            font=("Segoe UI", info_sz, "bold"),
        )

        rows_area_top = hist_top + 32.0
        rows_area_h = max(40.0, hist_bottom - rows_area_top - 8.0)
        row_step = rows_area_h / MAX_RECENT_RESULTS

        if not self.recent_results:
            self.canvas.create_text(
                cx, rows_area_top + rows_area_h * 0.45,
                text="Ei vielä tallennettuja tuloksia.",
                fill=TEXT_SECONDARY,
                font=("Segoe UI", info_sz),
            )
        else:
            for idx, item in enumerate(self.recent_results[:MAX_RECENT_RESULTS]):
                ry = rows_area_top + idx * row_step + row_step * 0.5
                lvl = item.get("level", 1)
                sc = item.get("score", 0)
                t_str = item.get("time_str", "")
                line_txt = f"{idx + 1}. Taso {lvl} · {sc} pistettä"

                self.canvas.create_text(
                    bx0 + 30.0, ry,
                    anchor="w",
                    text=line_txt,
                    fill=TEXT_PRIMARY,
                    font=("Segoe UI", max(9, info_sz - 1)),
                )
                if t_str:
                    self.canvas.create_text(
                        bx1 - 30.0, ry,
                        anchor="e",
                        text=t_str,
                        fill=TEXT_SECONDARY,
                        font=("Segoe UI", max(9, info_sz - 1)),
                    )

        btn_w = min(260.0, box_w * 0.65)
        rx0 = cx - btn_w / 2.0
        rx1 = cx + btn_w / 2.0
        self.action_box = (rx0, btn_y0, rx1, btn_y1)

        self.draw_glass_surface(
            rx0, btn_y0, rx1, btn_y1,
            r=9.0,
            fill="#24384E",
            outline=BORDER_ACCENT,
            width=1.6,
        )
        self.canvas.create_text(
            cx, (btn_y0 + btn_y1) / 2.0,
            text=btn_label,
            fill=TEXT_PRIMARY,
            font=("Segoe UI", btn_sz, "bold"),
        )

    def draw_piece(self, piece: Piece, x0: float, y0: float, x1: float, y1: float, scale: float = 1.0):
        sym, special = piece
        self.draw_symbol(sym, x0, y0, x1, y1, scale=scale)

        if special == "row":
            cy = (y0 + y1) / 2
            self.canvas.create_line(
                x0 + 10, cy, x1 - 10, cy,
                fill=SELECT_RING, width=2.2, capstyle=tk.ROUND,
            )
            self.canvas.create_line(
                x0 + 16, cy - 5, x0 + 10, cy, x0 + 16, cy + 5,
                fill=SELECT_RING, width=2.2, capstyle=tk.ROUND, joinstyle=tk.ROUND,
            )
            self.canvas.create_line(
                x1 - 16, cy - 5, x1 - 10, cy, x1 - 16, cy + 5,
                fill=SELECT_RING, width=2.2, capstyle=tk.ROUND, joinstyle=tk.ROUND,
            )
        elif special == "col":
            cx = (x0 + x1) / 2
            self.canvas.create_line(
                cx, y0 + 10, cx, y1 - 10,
                fill=SELECT_RING, width=2.2, capstyle=tk.ROUND,
            )
            self.canvas.create_line(
                cx - 5, y0 + 16, cx, y0 + 10, cx + 5, y0 + 16,
                fill=SELECT_RING, width=2.2, capstyle=tk.ROUND, joinstyle=tk.ROUND,
            )
            self.canvas.create_line(
                cx - 5, y1 - 16, cx, y1 - 10, cx + 5, y1 - 16,
                fill=SELECT_RING, width=2.2, capstyle=tk.ROUND, joinstyle=tk.ROUND,
            )
        elif special == "bomb":
            self.canvas.create_oval(
                x0 + 10, y0 + 10, x1 - 10, y1 - 10,
                outline=SELECT_RING, width=2.2,
            )
            self.canvas.create_line(x0 + 7, y0 + 7, x0 + 14, y0 + 14, fill=SELECT_RING, width=1.8, capstyle=tk.ROUND)
            self.canvas.create_line(x1 - 7, y0 + 7, x1 - 14, y0 + 14, fill=SELECT_RING, width=1.8, capstyle=tk.ROUND)
            self.canvas.create_line(x0 + 7, y1 - 7, x0 + 14, y1 - 14, fill=SELECT_RING, width=1.8, capstyle=tk.ROUND)
            self.canvas.create_line(x1 - 7, y1 - 7, x1 - 14, y1 - 14, fill=SELECT_RING, width=1.8, capstyle=tk.ROUND)
        elif special == "all":
            cx = (x0 + x1) / 2
            cy = (y0 + y1) / 2
            r_outer = min(x1 - x0, y1 - y0) * 0.43 * scale
            self.canvas.create_oval(
                cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer,
                outline=ACCENT_BLUE, width=2.2,
            )
            self.canvas.create_oval(
                cx - r_outer * 0.8, cy - r_outer * 0.8, cx + r_outer * 0.8, cy + r_outer * 0.8,
                outline=SELECT_RING, width=1.4,
            )

    def draw_dice_face(self, pips: int, cx: float, cy: float, s: float, ink: str, lw: float):
        half = 15.0 * s
        self.draw_rounded_box(
            cx - half, cy - half, cx + half, cy + half,
            r=6.5 * s,
            fill="#232A38",
            outline=ink,
            width=max(1.4, lw * 0.9),
        )

        dot_r = max(2.0, 2.5 * s)
        off = 7.4 * s
        pip_map = {
            1: [(0.0, 0.0)],
            2: [(-off, -off), (off, off)],
            3: [(-off, -off), (0.0, 0.0), (off, off)],
            4: [(-off, -off), (off, -off), (-off, off), (off, off)],
            5: [(-off, -off), (off, -off), (0.0, 0.0), (-off, off), (off, off)],
            6: [
                (-off, -off), (off, -off),
                (-off, 0.0), (off, 0.0),
                (-off, off), (off, off),
            ],
        }
        for px_off, py_off in pip_map.get(pips, []):
            self.canvas.create_oval(
                cx + px_off - dot_r,
                cy + py_off - dot_r,
                cx + px_off + dot_r,
                cy + py_off + dot_r,
                fill=ink,
                outline="",
            )

    def draw_symbol(self, sym: str, x0: float, y0: float, x1: float, y1: float, scale: float = 1.0):
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        s = (self.cell_size / 72.0) * scale
        ink = SYMBOL_COLORS.get(sym, TEXT_PRIMARY)
        lw = max(1.6, 2.05 * s)

        if sym.startswith("dice_"):
            pips = int(sym.split("_")[1])
            self.draw_dice_face(pips, cx, cy, s, ink, lw)
            return

        if sym == "stone":
            pad = max(6.0, self.cell_size * 0.13)
            self.draw_rounded_box(
                x0 + pad, y0 + pad, x1 - pad, y1 - pad,
                r=7.0 * s,
                fill="#2C3444",
                outline="#68768C",
                width=lw,
            )
            self.canvas.create_line(
                x0 + pad + 6 * s, y0 + pad + 8 * s,
                cx, cy + 1 * s,
                x1 - pad - 6 * s, y1 - pad - 7 * s,
                fill="#8896AB",
                width=max(1.2, 1.4 * s),
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            return

        if sym == "skull":
            self.draw_rounded_box(
                cx - 13.5 * s, cy - 16.5 * s, cx + 13.5 * s, cy + 5.5 * s,
                r=11.0 * s,
                fill="#222834",
                outline=ink,
                width=lw,
            )
            self.draw_rounded_box(
                cx - 7.5 * s, cy + 2.5 * s, cx + 7.5 * s, cy + 15.0 * s,
                r=3.5 * s,
                fill="#222834",
                outline=ink,
                width=lw * 0.95,
            )
            self.canvas.create_oval(
                cx - 8.2 * s, cy - 7.5 * s, cx - 2.4 * s, cy - 1.7 * s,
                fill=ink, outline="",
            )
            self.canvas.create_oval(
                cx + 2.4 * s, cy - 7.5 * s, cx + 8.2 * s, cy - 1.7 * s,
                fill=ink, outline="",
            )
            self.canvas.create_line(
                cx, cy - 0.5 * s, cx, cy + 3.8 * s,
                fill=ink, width=max(1.5, 1.8 * s), capstyle=tk.ROUND,
            )
            for hx in (-3.6, 0.0, 3.6):
                self.canvas.create_line(
                    cx + hx * s, cy + 10.2 * s,
                    cx + hx * s, cy + 14.5 * s,
                    fill=ink, width=max(1.2, 1.4 * s), capstyle=tk.ROUND,
                )

        elif sym == "hourglass":
            tx0, ty0 = cx - 12.5 * s, cy - 16.0 * s
            tx1, ty1 = cx + 12.5 * s, cy + 16.0 * s
            self.canvas.create_line(tx0 - 1.0 * s, ty0, tx1 + 1.0 * s, ty0, fill=ink, width=lw * 1.2, capstyle=tk.ROUND)
            self.canvas.create_line(tx0 - 1.0 * s, ty1, tx1 + 1.0 * s, ty1, fill=ink, width=lw * 1.2, capstyle=tk.ROUND)
            self.canvas.create_polygon(
                tx0 + 2 * s, ty0 + 1 * s,
                tx1 - 2 * s, ty0 + 1 * s,
                cx, cy,
                tx0 + 2 * s, ty1 - 1 * s,
                tx1 - 2 * s, ty1 - 1 * s,
                cx, cy,
                fill="#2B1C20", outline=ink, width=lw, joinstyle=tk.ROUND,
            )
            self.canvas.create_polygon(
                cx - 6.0 * s, ty1 - 1.5 * s,
                cx, cy + 8.5 * s,
                cx + 6.0 * s, ty1 - 1.5 * s,
                fill=ink, outline="",
            )

        elif sym == "bolt":
            pts = [
                cx + 4.5 * s, cy - 17.5 * s,
                cx - 9.5 * s, cy + 0.5 * s,
                cx + 0.5 * s, cy + 0.5 * s,
                cx - 5.5 * s, cy + 17.5 * s,
                cx + 10.5 * s, cy - 1.5 * s,
                cx - 0.5 * s, cy - 1.5 * s,
            ]
            self.canvas.create_polygon(pts, outline=ink, fill="#1E354D", width=lw, joinstyle=tk.ROUND)

        elif sym == "star":
            pts = [
                cx, cy - 17.5 * s,
                cx + 5.2 * s, cy - 5.4 * s,
                cx + 17.5 * s, cy - 5.4 * s,
                cx + 7.4 * s, cy + 2.8 * s,
                cx + 11.2 * s, cy + 16.5 * s,
                cx, cy + 8.2 * s,
                cx - 11.2 * s, cy + 16.5 * s,
                cx - 7.4 * s, cy + 2.8 * s,
                cx - 17.5 * s, cy - 5.4 * s,
                cx - 5.2 * s, cy - 5.4 * s,
            ]
            self.canvas.create_polygon(pts, outline=ink, fill="#382E1C", width=lw, joinstyle=tk.ROUND)

        elif sym == "eye":
            self.canvas.create_polygon(
                cx - 17.5 * s, cy,
                cx - 7.5 * s, cy - 10.5 * s,
                cx, cy - 11.5 * s,
                cx + 7.5 * s, cy - 10.5 * s,
                cx + 17.5 * s, cy,
                cx + 7.5 * s, cy + 10.5 * s,
                cx, cy + 11.5 * s,
                cx - 7.5 * s, cy + 10.5 * s,
                smooth=True, fill="#1B332A", outline=ink, width=lw,
            )
            self.canvas.create_oval(
                cx - 6.2 * s, cy - 6.2 * s, cx + 6.2 * s, cy + 6.2 * s,
                fill="#141922", outline=ink, width=lw * 0.9,
            )
            self.canvas.create_oval(
                cx - 2.6 * s, cy - 2.6 * s, cx + 2.6 * s, cy + 2.6 * s,
                fill=ink, outline="",
            )

        elif sym == "compass":
            rad = 15.5 * s
            self.canvas.create_oval(
                cx - rad, cy - rad, cx + rad, cy + rad,
                fill="#192330", outline=ink, width=lw,
            )
            self.canvas.create_polygon(
                cx, cy - rad + 4.0 * s,
                cx + 4.2 * s, cy,
                cx - 4.2 * s, cy,
                fill=ACCENT_RED, outline=ink, width=max(1.0, 1.2 * s), joinstyle=tk.ROUND,
            )
            self.canvas.create_polygon(
                cx, cy + rad - 4.0 * s,
                cx + 4.2 * s, cy,
                cx - 4.2 * s, cy,
                fill="#4C566A", outline=ink, width=max(1.0, 1.2 * s), joinstyle=tk.ROUND,
            )
            self.canvas.create_oval(
                cx - 2.6 * s, cy - 2.6 * s, cx + 2.6 * s, cy + 2.6 * s,
                fill=TEXT_PRIMARY, outline="",
            )

        elif sym == "crown":
            pts = [
                cx - 15.0 * s, cy + 11.5 * s,
                cx - 17.0 * s, cy - 8.5 * s,
                cx - 7.2 * s, cy + 1.2 * s,
                cx, cy - 14.5 * s,
                cx + 7.2 * s, cy + 1.2 * s,
                cx + 17.0 * s, cy - 8.5 * s,
                cx + 15.0 * s, cy + 11.5 * s,
            ]
            self.canvas.create_polygon(pts, outline=ink, fill="#2D213B", width=lw, joinstyle=tk.ROUND)
            self.canvas.create_line(
                cx - 14.0 * s, cy + 8.5 * s, cx + 14.0 * s, cy + 8.5 * s,
                fill=ink, width=max(1.2, 1.4 * s), capstyle=tk.ROUND,
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = HakolaPelivihko(root)
    root.mainloop()