"""Pygame-based graphics engine for E#."""
from typing import Any, Callable, Dict, List, Optional, Tuple

pygame = None  # lazy-loaded


def _import_pygame():
    global pygame
    if pygame is None:
        try:
            import pygame as _pg
            pygame = _pg
        except ImportError:
            raise RuntimeError("pygame is not installed. Run: pip install pygame")
    return pygame

COLOR_MAP = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "lime": (0, 255, 0),
    "blue": (0, 0, 255),
    "navy": (0, 0, 128),
    "yellow": (255, 255, 0),
    "cyan": (0, 255, 255),
    "aqua": (0, 255, 255),
    "magenta": (255, 0, 255),
    "fuchsia": (255, 0, 255),
    "orange": (255, 165, 0),
    "purple": (128, 0, 128),
    "violet": (238, 130, 238),
    "gray": (128, 128, 128),
    "grey": (128, 128, 128),
    "silver": (192, 192, 192),
    "pink": (255, 192, 203),
    "brown": (139, 69, 19),
    "maroon": (128, 0, 0),
    "olive": (128, 128, 0),
    "teal": (0, 128, 128),
    "gold": (255, 215, 0),
}


KEY_ALIASES = {
    "arrow left": "left",
    "arrow right": "right",
    "arrow up": "up",
    "arrow down": "down",
    "left arrow": "left",
    "right arrow": "right",
    "up arrow": "up",
    "down arrow": "down",
}


def normalize_key_name(key: str) -> str:
    return KEY_ALIASES.get(str(key).lower().strip(), str(key).lower().strip())


def resolve_color(name: str) -> Tuple[int, int, int]:
    key = str(name).lower().strip().strip('"').strip("'")
    if key in COLOR_MAP:
        return COLOR_MAP[key]
    if key.startswith("#") and len(key) == 7:
        r = int(key[1:3], 16)
        g = int(key[3:5], 16)
        b = int(key[5:7], 16)
        return (r, g, b)
    try:
        c = _import_pygame().Color(key)
        return (int(c.r), int(c.g), int(c.b))
    except (ValueError, AttributeError):
        pass
    raise ValueError(
        f"Unknown color: {name!r}. Use a name like red, navy, lime, or a hex value like #ff0000."
    )


class GraphicsEngine:
    def __init__(self):
        self.screen: Any = None
        self.clock: Any = None
        self.width = 800
        self.height = 600
        self.title = "E# Window"
        self.background = (0, 0, 0)
        self.sprites: Dict[str, Any] = {}
        self.key_handlers: Dict[str, List[Callable]] = {}
        self.keys_held: set = set()
        self._font_cache: Dict[int, Any] = {}
        self.running = False
        self._initialized = False

    def _ensure_pygame(self):
        pg = _import_pygame()
        if not self._initialized:
            pg.init()
            self._initialized = True
        return pg

    def _ensure_display(self):
        pg = self._ensure_pygame()
        if not pg.display.get_init():
            pg.display.init()
        return pg

    def _require_screen(self, operation: str):
        if not self.screen:
            raise RuntimeError(
                f"Cannot {operation}: no window is open. Add 'open window' before drawing."
            )

    def open_window(self, title: str, width: int, height: int):
        pg = self._ensure_display()
        self.title = str(title)
        self.width = int(width)
        self.height = int(height)
        self.screen = pg.display.set_mode((self.width, self.height))
        pg.display.set_caption(self.title)
        self.clock = pg.time.Clock()
        self.key_handlers.clear()
        self.keys_held.clear()

    def close_window(self):
        if not self.screen:
            return
        pg = _import_pygame()
        pg.display.quit()
        self.screen = None
        self.clock = None
        self.running = False

    def set_background(self, color: str):
        self.background = resolve_color(color)

    def _clear(self):
        if self.screen:
            self.screen.fill(self.background)

    def draw_circle(self, x: float, y: float, radius: float, color: str):
        self._require_screen("draw circle")
        _import_pygame().draw.circle(
            self.screen,
            resolve_color(color),
            (int(x), int(y)),
            int(radius),
        )

    def draw_rectangle(self, x: float, y: float, w: float, h: float, color: str):
        self._require_screen("draw rectangle")
        _import_pygame().draw.rect(
            self.screen,
            resolve_color(color),
            (int(x), int(y), int(w), int(h)),
        )

    def draw_line(self, x1: float, y1: float, x2: float, y2: float, color: str):
        self._require_screen("draw line")
        _import_pygame().draw.line(
            self.screen,
            resolve_color(color),
            (int(x1), int(y1)),
            (int(x2), int(y2)),
            2,
        )

    def _get_font(self, size: int):
        if size not in self._font_cache:
            self._font_cache[size] = _import_pygame().font.SysFont(None, size)
        return self._font_cache[size]

    def draw_text(self, text: str, x: float, y: float, color: str, size: int = 24):
        self._require_screen("draw text")
        font = self._get_font(int(size))
        surf = font.render(str(text), True, resolve_color(color))
        self.screen.blit(surf, (int(x), int(y)))

    def load_image(self, path: str, name: str):
        self.sprites[name] = self._ensure_pygame().image.load(path).convert_alpha()

    def draw_sprite(self, name: str, x: float, y: float):
        if not self.screen or name not in self.sprites:
            return
        self.screen.blit(self.sprites[name], (int(x), int(y)))

    def refresh(self):
        self._require_screen("refresh screen")
        pg = _import_pygame()
        pg.display.flip()
        pg.event.pump()

    def register_key_handler(self, key: str, callback: Callable):
        key = normalize_key_name(key)
        self.key_handlers.setdefault(key, []).append(callback)

    def is_key_pressed(self, key: str) -> bool:
        return normalize_key_name(key) in self.keys_held

    def _normalize_key(self, event) -> Optional[str]:
        pg = _import_pygame()
        if event.type not in (pg.KEYDOWN, pg.KEYUP):
            return None
        try:
            name = pg.key.name(event.key).lower()
        except (ValueError, TypeError):
            return None
        if not name:
            return None
        aliases = {
            "return": "enter",
            "escape": "escape",
            "space": "space",
        }
        # Arrow keys: pygame may report as "left", "right", etc.
        if name in ("left", "right", "up", "down"):
            return name
        return aliases.get(name, name)

    def _dispatch_key(self, key: str):
        key = normalize_key_name(key)
        for cb in self.key_handlers.get(key, []):
            try:
                cb()
            except Exception as e:
                print(f"Key handler error: {e}", flush=True)

    def _should_close(self, event) -> bool:
        pg = _import_pygame()
        if event.type == pg.QUIT:
            return True
        if hasattr(pg, "WINDOWCLOSE") and event.type == pg.WINDOWCLOSE:
            return True
        windowevent = getattr(pg, "WINDOWEVENT", None)
        windowevent_close = getattr(pg, "WINDOWEVENT_CLOSE", None)
        if (
            windowevent is not None
            and windowevent_close is not None
            and event.type == windowevent
            and getattr(event, "event", None) == windowevent_close
        ):
            return True
        return False

    def process_events(self) -> bool:
        """Process pygame events. Returns False if window should close."""
        pg = _import_pygame()
        for event in pg.event.get():
            if self._should_close(event):
                return False
            if event.type == pg.KEYDOWN:
                key = self._normalize_key(event)
                if key:
                    self.keys_held.add(key)
                    self._dispatch_key(key)
            elif event.type == pg.KEYUP:
                key = self._normalize_key(event)
                if key:
                    self.keys_held.discard(key)
        return True

    def wait_for_key(self):
        pg = self._ensure_pygame()
        self._require_screen("wait for key press")
        waiting = True
        while waiting:
            for event in pg.event.get():
                if self._should_close(event):
                    waiting = False
                    break
                if event.type == pg.KEYDOWN:
                    key = self._normalize_key(event)
                    if key in ("escape", "enter", "return", "space"):
                        waiting = False
                        break
            pg.display.flip()
            pg.event.pump()
            if self.clock:
                self.clock.tick(60)

    def run_loop(self, frame_callback: Callable[[], None], fps: int = 60):
        self._require_screen("start game loop")
        self.running = True
        while self.running:
            if not self.process_events():
                break
            self._clear()
            frame_callback()
            self.refresh()
            if self.clock:
                self.clock.tick(fps)

    def stop_loop(self):
        self.running = False
