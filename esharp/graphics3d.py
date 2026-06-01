"""Simple 3D graphics for E# using pygame + PyOpenGL."""
import math
from typing import Any, Callable, Dict, List, Optional, Tuple

from esharp.graphics import normalize_key_name, resolve_color

pygame = None
gl = None
glu = None


def _import_gl():
    global pygame, gl, glu
    if pygame is None:
        try:
            import pygame as _pg
            from OpenGL import GL as _gl
            from OpenGL import GLU as _glu

            pygame = _pg
            gl = _gl
            glu = _glu
        except ImportError as e:
            raise RuntimeError(
                "3D mode needs PyOpenGL. Run: pip install PyOpenGL PyOpenGL-accelerate"
            ) from e
    return pygame, gl, glu


class Graphics3DEngine:
    def __init__(self):
        self.screen: Any = None
        self.clock: Any = None
        self.width = 800
        self.height = 600
        self.title = "E# 3D"
        self.running = False
        self._initialized = False
        self.key_handlers: Dict[str, List[Callable]] = {}
        self.keys_held: set = set()
        self.cam_x = 0.0
        self.cam_y = 1.6
        self.cam_z = 5.0
        self.cam_yaw = 0.0

    def _ensure_pygame(self):
        pg, _, _ = _import_gl()
        if not self._initialized:
            pg.init()
            self._initialized = True
        return pg

    def open_window(self, title: str, width: int, height: int):
        pg, gl_module, glu_module = _import_gl()
        self.title = str(title)
        self.width = int(width)
        self.height = int(height)
        pg.display.set_mode((self.width, self.height), pg.DOUBLEBUF | pg.OPENGL)
        pg.display.set_caption(self.title)
        self.screen = True
        self.clock = pg.time.Clock()
        self.key_handlers.clear()
        self.keys_held.clear()
        gl_module.glEnable(gl_module.GL_DEPTH_TEST)
        gl_module.glClearColor(0.05, 0.08, 0.15, 1.0)
        glu_module.gluPerspective(70.0, self.width / self.height, 0.1, 200.0)

    def close_window(self):
        if not self.screen:
            return
        pg, _, _ = _import_gl()
        pg.display.quit()
        self.screen = None
        self.clock = None
        self.running = False

    def set_camera(self, x: float, y: float, z: float, yaw_deg: float):
        self.cam_x = float(x)
        self.cam_y = float(y)
        self.cam_z = float(z)
        self.cam_yaw = float(yaw_deg)

    def _apply_camera(self):
        _, gl_module, glu_module = _import_gl()
        gl_module.glLoadIdentity()
        yaw = math.radians(self.cam_yaw)
        look_x = self.cam_x + math.sin(yaw)
        look_z = self.cam_z - math.cos(yaw)
        glu_module.gluLookAt(
            self.cam_x,
            self.cam_y,
            self.cam_z,
            look_x,
            self.cam_y,
            look_z,
            0.0,
            1.0,
            0.0,
        )

    def _draw_colored_cube(self, size: float, rgb: Tuple[int, int, int]):
        _, gl_module, _ = _import_gl()
        s = size / 2.0
        r, g, b = (c / 255.0 for c in rgb)
        gl_module.glColor3f(r, g, b)
        verts = [
            (-s, -s, -s),
            (s, -s, -s),
            (s, s, -s),
            (-s, s, -s),
            (-s, -s, s),
            (s, -s, s),
            (s, s, s),
            (-s, s, s),
        ]
        faces = [
            (0, 1, 2, 3),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (2, 3, 7, 6),
            (0, 3, 7, 4),
            (1, 2, 6, 5),
        ]
        gl_module.glBegin(gl_module.GL_QUADS)
        for face in faces:
            for i in face:
                gl_module.glVertex3f(*verts[i])
        gl_module.glEnd()

    def draw_cube(self, x: float, y: float, z: float, size: float, color: str):
        if not self.screen:
            raise RuntimeError("Cannot draw cube: no 3D window open.")
        _, gl_module, _ = _import_gl()
        rgb = resolve_color(color)
        gl_module.glPushMatrix()
        gl_module.glTranslatef(float(x), float(y), float(z))
        self._draw_colored_cube(float(size), rgb)
        gl_module.glPopMatrix()

    def draw_floor(self, size: float, color: str):
        if not self.screen:
            return
        _, gl_module, _ = _import_gl()
        rgb = resolve_color(color)
        r, g, b = (c / 255.0 for c in rgb)
        s = float(size) / 2.0
        gl_module.glColor3f(r * 0.7, g * 0.7, b * 0.7)
        gl_module.glBegin(gl_module.GL_QUADS)
        gl_module.glVertex3f(-s, 0, -s)
        gl_module.glVertex3f(s, 0, -s)
        gl_module.glVertex3f(s, 0, s)
        gl_module.glVertex3f(-s, 0, s)
        gl_module.glEnd()

    def begin_frame(self):
        _, gl_module, _ = _import_gl()
        gl_module.glClear(gl_module.GL_COLOR_BUFFER_BIT | gl_module.GL_DEPTH_BUFFER_BIT)
        self._apply_camera()

    def refresh(self):
        if not self.screen:
            raise RuntimeError("Cannot refresh: no 3D window open.")
        pg, _, _ = _import_gl()
        pg.display.flip()
        pg.event.pump()

    def is_key_pressed(self, key: str) -> bool:
        return normalize_key_name(key) in self.keys_held

    def register_key_handler(self, key: str, callback: Callable):
        key = normalize_key_name(key)
        self.key_handlers.setdefault(key, []).append(callback)

    def _normalize_key(self, event) -> Optional[str]:
        pg, _, _ = _import_gl()
        if event.type not in (pg.KEYDOWN, pg.KEYUP):
            return None
        try:
            name = pg.key.name(event.key).lower()
        except (ValueError, TypeError):
            return None
        if not name:
            return None
        if name in ("left", "right", "up", "down"):
            return name
        return name

    def _dispatch_key(self, key: str):
        key = normalize_key_name(key)
        for cb in self.key_handlers.get(key, []):
            try:
                cb()
            except Exception as e:
                print(f"Key handler error: {e}", flush=True)

    def _should_close(self, event) -> bool:
        pg, _, _ = _import_gl()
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
        pg, _, _ = _import_gl()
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

    def run_loop(self, frame_callback: Callable[[], None], fps: int = 60):
        if not self.screen:
            raise RuntimeError("Cannot start game loop: no 3D window open.")
        self.running = True
        while self.running:
            if not self.process_events():
                break
            self.begin_frame()
            frame_callback()
            self.refresh()
            if self.clock:
                self.clock.tick(fps)

    def stop_loop(self):
        self.running = False
