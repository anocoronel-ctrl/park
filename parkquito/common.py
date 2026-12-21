"""Componentes y utilidades compartidos por todos los roles."""

import re

from kivy.animation import Animation
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import (
    Color,
    Line,
    PopMatrix,
    PushMatrix,
    Rectangle,
    RoundedRectangle,
    Translate,
)
from kivy.metrics import Metrics, dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import FadeTransition, Screen, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.label import MDIcon

from .data import FONT_DIR, FONT_FILES

_EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

for _alias, _filename in FONT_FILES.items():
    _path = FONT_DIR / _filename
    if _path.exists():
        LabelBase.register(name=_alias, fn_regular=str(_path), fn_bold=str(_path))


# --- Helpers internos ---


def _dp_padding(padding):
    """Convierte un valor escalar o tupla/lista de padding a unidades dp."""
    if isinstance(padding, (tuple, list)):
        return tuple(dp(value) for value in padding)
    return dp(padding)


RESPONSIVE_BREAKPOINT_DP = 600
RESPONSIVE_MAX_WIDTH_DP = 920
NAVIGATION_FADE_DURATION = 0.22
NAVIGATION_SLIDE_DURATION = 0.28

_ROLE_MODULES = (
    frozenset({"home", "nearby", "driver_map", "reservations", "vehicles", "profile"}),
    frozenset({"admin", "admin_parkings", "admin_users"}),
    frozenset({"operator", "operator_spaces", "operator_access"}),
)


def is_compact(width=None):
    """Indica si el ancho disponible corresponde a un teléfono compacto."""
    width = Window.width if width is None else width
    return width / Metrics.density < RESPONSIVE_BREAKPOINT_DP


def responsive_value(compact, expanded, width=None):
    """Selecciona un valor según el ancho disponible, expresado en píxeles."""
    return compact if is_compact(width) else expanded


# --- Paleta de colores ---


class C:
    _LIGHT = {
        "NAVY": (0.063, 0.11, 0.173, 1),
        "BLUE": (0.086, 0.467, 1, 1),
        "BLUE_DARK": (0.055, 0.255, 0.6, 1),
        "CYAN": (0.125, 0.788, 0.839, 1),
        "MUTED": (0.412, 0.459, 0.525, 1),
        "LIGHT": (0.918, 0.953, 1, 1),
        "BG": (0.925, 0.941, 0.965, 1),
        "BORDER": (0.898, 0.918, 0.945, 1),
        "GREEN": (0.078, 0.49, 0.341, 1),
        "GREEN_BG": (0.898, 0.961, 0.929, 1),
        "RED": (0.78, 0.22, 0.24, 1),
        "RED_BG": (1, 0.925, 0.925, 1),
        "AMBER": (0.62, 0.37, 0.04, 1),
        "AMBER_BG": (1, 0.953, 0.82, 1),
        "WHITE": (1, 1, 1, 1),
        "PANEL": (0.978, 0.987, 1, 1),
        "HERO_BG": (0.035, 0.09, 0.17, 0.84),
        "SPLASH_BG": (0.063, 0.11, 0.173, 1),
        "ON_PRIMARY": (1, 1, 1, 1),
        "ON_NEON": (0.063, 0.11, 0.173, 1),
        "ON_DANGER": (1, 1, 1, 1),
        "TOAST_BG": (0.063, 0.11, 0.173, 1),
        "MODAL_BG": (0.063, 0.11, 0.173, 1),
        "ADMIN_BG": (0.925, 0.945, 0.985, 1),
        "OPERATOR_BG": (0.91, 0.96, 0.965, 1),
        "ADMIN_ACCENT": (0.20, 0.42, 0.95, 1),
        "OPERATOR_ACCENT": (0.02, 0.62, 0.60, 1),
        "DRIVER_ACCENT": (0.04, 0.50, 0.84, 1),
        "ROLE_ADMIN_ACCENT": (0.43, 0.32, 0.82, 1),
    }
    _DARK = {
        "NAVY": (0.87, 0.96, 0.98, 1),
        "BLUE": (0.16, 0.91, 0.87, 1),
        "BLUE_DARK": (0.23, 0.86, 0.83, 1),
        "CYAN": (0.16, 0.91, 0.87, 1),
        "MUTED": (0.58, 0.72, 0.77, 1),
        "LIGHT": (0.075, 0.16, 0.21, 1),
        "BG": (0.025, 0.065, 0.105, 1),
        "BORDER": (0.14, 0.29, 0.34, 1),
        "GREEN": (0.34, 0.91, 0.66, 1),
        "GREEN_BG": (0.055, 0.20, 0.17, 1),
        "RED": (1, 0.42, 0.45, 1),
        "RED_BG": (0.24, 0.08, 0.11, 1),
        "AMBER": (1, 0.73, 0.31, 1),
        "AMBER_BG": (0.25, 0.17, 0.07, 1),
        "WHITE": (0.045, 0.105, 0.15, 1),
        "PANEL": (0.035, 0.09, 0.17, 1),
        "HERO_BG": (0.035, 0.09, 0.17, 0.92),
        "SPLASH_BG": (0.02, 0.055, 0.09, 1),
        "ON_PRIMARY": (0.025, 0.075, 0.10, 1),
        "ON_NEON": (0.025, 0.075, 0.10, 1),
        "ON_DANGER": (0.08, 0.025, 0.035, 1),
        "TOAST_BG": (0.035, 0.09, 0.17, 1),
        "MODAL_BG": (0.045, 0.105, 0.15, 1),
        "ADMIN_BG": (0.035, 0.06, 0.13, 1),
        "OPERATOR_BG": (0.025, 0.085, 0.10, 1),
        "ADMIN_ACCENT": (0.36, 0.58, 1, 1),
        "OPERATOR_ACCENT": (0.18, 0.9, 0.75, 1),
        "DRIVER_ACCENT": (0.24, 0.70, 1, 1),
        "ROLE_ADMIN_ACCENT": (0.70, 0.60, 1, 1),
    }
    TEXT_LIGHT = (1, 1, 1, 1)
    _dark_mode = False

    @classmethod
    def set_dark_mode(cls, dark_mode):
        cls._dark_mode = bool(dark_mode)
        palette = cls._DARK if cls._dark_mode else cls._LIGHT
        for name, color in palette.items():
            setattr(cls, name, color)

    @classmethod
    def apply_theme(cls, root, dark_mode, previous_dark_mode=None):
        """Actualiza los colores visibles sin reconstruir el árbol de widgets."""
        previous_dark_mode = (
            cls._dark_mode
            if previous_dark_mode is None
            else bool(previous_dark_mode)
        )
        old_palette = cls._DARK if previous_dark_mode else cls._LIGHT
        dark_mode = bool(dark_mode)
        new_palette = cls._DARK if dark_mode else cls._LIGHT
        cls.set_dark_mode(dark_mode)
        if root is None:
            return

        property_roles = {
            "bg_color": (
                "WHITE", "LIGHT", "BG", "PANEL", "HERO_BG", "SPLASH_BG",
                "TOAST_BG", "MODAL_BG", "ADMIN_BG", "OPERATOR_BG",
                "GREEN_BG", "RED_BG", "AMBER_BG", "BLUE", "GREEN", "RED",
                "ADMIN_ACCENT", "OPERATOR_ACCENT", "DRIVER_ACCENT",
                "ROLE_ADMIN_ACCENT",
            ),
            "background_color": (
                "WHITE", "LIGHT", "BG", "PANEL", "HERO_BG", "SPLASH_BG",
                "TOAST_BG", "MODAL_BG", "ADMIN_BG", "OPERATOR_BG",
                "GREEN_BG", "RED_BG", "AMBER_BG", "BLUE", "GREEN", "RED",
                "ADMIN_ACCENT", "OPERATOR_ACCENT", "DRIVER_ACCENT",
                "ROLE_ADMIN_ACCENT",
            ),
            "border_color": (
                "BORDER", "CYAN", "BLUE", "GREEN", "RED", "AMBER", "WHITE",
                "LIGHT", "ADMIN_ACCENT", "OPERATOR_ACCENT", "DRIVER_ACCENT",
                "ROLE_ADMIN_ACCENT",
            ),
            "color": (
                "NAVY", "MUTED", "BLUE", "BLUE_DARK", "CYAN", "GREEN",
                "RED", "AMBER", "ON_PRIMARY", "ON_NEON", "ON_DANGER",
                "ADMIN_ACCENT", "OPERATOR_ACCENT", "DRIVER_ACCENT",
                "ROLE_ADMIN_ACCENT",
            ),
            "text_color": (
                "NAVY", "MUTED", "BLUE", "BLUE_DARK", "CYAN", "GREEN",
                "RED", "AMBER", "ON_PRIMARY", "ON_NEON", "ON_DANGER",
                "ADMIN_ACCENT", "OPERATOR_ACCENT", "DRIVER_ACCENT",
                "ROLE_ADMIN_ACCENT",
            ),
            "foreground_color": ("NAVY",),
            "cursor_color": ("BLUE",),
        }

        def themed_color(value, roles):
            if not isinstance(value, (tuple, list)):
                return None
            for role in roles:
                previous = old_palette.get(role)
                if previous is not None and tuple(value) == tuple(previous):
                    return new_palette[role]
            return None

        def recolor(widget, attribute, roles):
            if attribute in getattr(widget, "_theme_fixed_colors", ()):
                return
            color = themed_color(getattr(widget, attribute, None), roles)
            if color is not None:
                setattr(widget, attribute, color)

        for widget in root.walk():
            for attribute, roles in property_roles.items():
                recolor(widget, attribute, roles)

            for attribute, roles in (
                ("_base_bg_color", property_roles["bg_color"]),
                ("_base_border_color", property_roles["border_color"]),
                ("normal_text_color", property_roles["color"]),
                ("_base_color", property_roles["color"]),
            ):
                color = themed_color(getattr(widget, attribute, None), roles)
                if color is not None:
                    setattr(widget, attribute, list(color))

            if getattr(widget, "_hovered", False):
                neon_color = getattr(widget, "_neon_color", None)
                if neon_color is not None:
                    neon_color.rgba = (*cls.CYAN[:3], 0.24)

            if getattr(widget, "_is_theme_toggle", False):
                widget.label.text = "Oscuro" if dark_mode else "Claro"
                widget.theme_icon.icon = (
                    "moon-waning-crescent" if dark_mode else "weather-sunny"
                )
                widget.theme_icon.text_color = cls.CYAN if dark_mode else cls.BLUE

            apply_widget_theme = getattr(widget, "apply_theme", None)
            if callable(apply_widget_theme):
                apply_widget_theme(dark_mode)


C.set_dark_mode(False)
Window.clearcolor = C.BG


# --- Componentes base ---


class ToastBanner(FloatLayout):
    def __init__(self, message, success=False, error=False, **kwargs):
        super().__init__(**kwargs)
        self._success = success
        self._error = error
        self.size_hint = (None, None)
        self.width = dp(320)
        self.height = dp(82)
        self.opacity = 0
        self.bind(parent=self._sync_window_binding)
        self._sync_window_layout()

        if success:
            accent, title, icon_name = C.GREEN, "Operación completada", "check-circle"
        elif error:
            accent, title, icon_name = C.RED, "Necesita atención", "alert-circle-outline"
        else:
            accent, title, icon_name = C.CYAN, "Aviso del sistema", "information-outline"

        with self.canvas.before:
            self._shadow_color = Color(0.02, 0.05, 0.12, 0.28)
            self._shadow = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])
            self._color = Color(*C.TOAST_BG)
            self._background = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])
        with self.canvas.after:
            self._border_color = Color(*accent)
            self._border = Line(rounded_rectangle=(*self.pos, *self.size, dp(18)), width=dp(1.2))

        self.bind(pos=self._sync_background, size=self._sync_background)

        badge = Surface(
            orientation="horizontal",
            bg_color=(*accent[:3], 0.18),
            border_color=(*accent[:3], 0.45),
            radius=dp(14),
            size_hint=(None, None),
            size=(dp(44), dp(44)),
            padding=dp(10),
        )
        self._badge = badge
        self._icon = icon(icon_name, accent, 23)
        badge.add_widget(self._icon)

        copy = column(spacing=0)
        self._title_label = txt(title, 11, accent, True, height=21)
        copy.add_widget(self._title_label)
        copy.add_widget(txt(message, 10.5, C.TEXT_LIGHT, height=42, valign="top"))

        content = row(spacing=12, padding=(14, 0))
        content.add_widget(badge)
        content.add_widget(copy)
        self.add_widget(content)

    def _sync_window_binding(self, _widget, parent):
        if parent:
            Window.bind(size=self._sync_window_layout)
            self._sync_window_layout()
        else:
            Window.unbind(size=self._sync_window_layout)

    def _sync_window_layout(self, *_):
        safe_area = getattr(Window, "safe_area", None)
        if isinstance(safe_area, (tuple, list)) and len(safe_area) == 4:
            safe_x, safe_y, safe_width, safe_height = safe_area
        else:
            safe_x, safe_y = 0, 0
            safe_width, safe_height = Window.size

        horizontal_margin = min(dp(16), safe_width / 2)
        self.width = min(dp(520), max(dp(1), safe_width - 2 * horizontal_margin))
        self.x = safe_x + (safe_width - self.width) / 2
        bottom_clearance = safe_y + dp(100)
        lowest_y = safe_y + dp(16)
        highest_y = safe_y + safe_height - self.height - dp(16)
        self.y = max(lowest_y, min(bottom_clearance, highest_y))

    def apply_theme(self, dark_mode):
        if self._success:
            accent = C.GREEN
        elif self._error:
            accent = C.RED
        else:
            accent = C.CYAN
        self._color.rgba = C.TOAST_BG
        self._border_color.rgba = accent
        self._title_label.color = accent
        self._icon.text_color = accent
        self._badge.bg_color = (*accent[:3], 0.18)
        self._badge.border_color = (*accent[:3], 0.45)

    def _sync_background(self, *_):
        self._shadow.pos = (self.x, self.y - dp(2))
        self._shadow.size = self.size
        self._background.pos = self.pos
        self._background.size = self.size
        self._border.rounded_rectangle = (*self.pos, *self.size, dp(18))


class Surface(BoxLayout):
    bg_color = ListProperty()
    border_color = ListProperty((0, 0, 0, 0))
    radius = NumericProperty(dp(16))
    border_width = NumericProperty(dp(1))

    def __init__(self, **kwargs):
        kwargs.setdefault("bg_color", C.WHITE)
        super().__init__(**kwargs)
        with self.canvas.before:
            self._bg = Color(*self.bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        with self.canvas.after:
            self._bc = Color(*self.border_color)
            self._line = Line(
                rounded_rectangle=(*self.pos, *self.size, self.radius),
                width=self.border_width,
            )
        self.bind(
            pos=self._sync_canvas,
            size=self._sync_canvas,
            bg_color=self._sync_canvas,
            border_color=self._sync_canvas,
            border_width=self._sync_canvas,
            radius=self._sync_canvas,
        )

    def _sync_canvas(self, *_):
        self._bg.rgba = self.bg_color
        self._bc.rgba = self.border_color
        self._rect.pos, self._rect.size = self.pos, self.size
        self._rect.radius = [self.radius]
        self._line.rounded_rectangle = (*self.pos, *self.size, self.radius)
        self._line.width = self.border_width


class ClickSurface(ButtonBehavior, Surface):
    def __init__(self, neon_fill=False, **kwargs):
        super().__init__(**kwargs)
        self.neon_fill = neon_fill
        self._base_bg_color = list(self.bg_color)
        self._base_border_color = list(self.border_color)
        self._base_border_width = self.border_width
        self._hovered = False
        self._mouse_inside = False
        self._window_bound = False
        self.canvas.before.insert(0, PushMatrix())
        self._press_translation = Translate(0, 0, 0)
        self.canvas.before.insert(1, self._press_translation)

        with self.canvas.after:
            self._neon_color = Color(0, 0, 0, 0)
            self._neon_line = Line(
                rounded_rectangle=(*self.pos, *self.size, self.radius),
                width=dp(1),
            )
        self.canvas.after.add(PopMatrix())
        self.bind(
            parent=self._sync_hover_binding,
            pos=self._sync_neon_geometry,
            size=self._sync_neon_geometry,
            radius=self._sync_neon_geometry,
        )

    def _sync_hover_binding(self, _widget, parent):
        if parent and not self._window_bound:
            Window.bind(mouse_pos=self._on_mouse_pos)
            self._window_bound = True
        elif not parent and self._window_bound:
            Window.unbind(mouse_pos=self._on_mouse_pos)
            Animation.cancel_all(self, "bg_color", "border_color", "border_width", "opacity")
            self._window_bound = False
            self._mouse_inside = False
            self._set_hovered(False)

    def _on_mouse_pos(self, _window, position):
        local_position = self.to_widget(*position)
        inside = not self.disabled and self.collide_point(*local_position)
        if inside != self._mouse_inside:
            self._mouse_inside = inside
            self._set_hovered(inside or self.state == "down")

    def _sync_neon_geometry(self, *_):
        self._neon_line.rounded_rectangle = (*self.pos, *self.size, self.radius)

    def set_normal_style(self, bg_color, border_color, border_width):
        self._base_bg_color = list(bg_color)
        self._base_border_color = list(border_color)
        self._base_border_width = border_width
        if not self._hovered:
            Animation.cancel_all(self, "bg_color", "border_color", "border_width")
            Animation(
                bg_color=bg_color,
                border_color=border_color,
                border_width=border_width,
                duration=0.2,
                t="out_cubic",
            ).start(self)

    def _set_hovered(self, hovered):
        if self.disabled:
            hovered = False
        self._hovered = hovered
        Animation.cancel_all(self, "bg_color", "border_color", "border_width")
        properties = {
            "border_color": C.CYAN if hovered else self._base_border_color,
            "border_width": dp(1.5) if hovered else self._base_border_width,
        }
        if self.neon_fill:
            properties["bg_color"] = C.CYAN if hovered else self._base_bg_color
        Animation(duration=0.16, t="out_cubic", **properties).start(self)

        self._neon_color.rgba = (*C.CYAN[:3], 0.24 if hovered else 0)
        self._neon_line.width = dp(2.5) if hovered else dp(1)

        label = getattr(self, "label", None)
        if label:
            if hovered and self.neon_fill:
                label.color = C.ON_NEON
            elif not hovered:
                label.color = getattr(self, "normal_text_color", label.color)

    def on_state(self, *_):
        pressed = self.state == "down"
        self._set_hovered(pressed or self._mouse_inside)
        Animation.cancel_all(self, "opacity")
        Animation.cancel_all(self._press_translation, "y")
        Animation(
            opacity=0.94 if pressed else 1,
            duration=0.12,
            t="out_cubic",
        ).start(self)
        Animation(
            y=-dp(2) if pressed else 0,
            duration=0.12,
            t="out_cubic",
        ).start(self._press_translation)


class TapLabel(ButtonBehavior, Label):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._base_color = list(self.color)
        self._mouse_inside = False
        self._window_bound = False
        self.bind(parent=self._sync_hover_binding)

    def _sync_hover_binding(self, _widget, parent):
        if parent and not self._window_bound:
            Window.bind(mouse_pos=self._on_mouse_pos)
            self._window_bound = True
        elif not parent and self._window_bound:
            Window.unbind(mouse_pos=self._on_mouse_pos)
            Animation.cancel_all(self, "color")
            self._window_bound = False
            self._mouse_inside = False
            self._set_text_color(self._base_color)

    def _on_mouse_pos(self, _window, position):
        local_position = self.to_widget(*position)
        inside = not self.disabled and self.collide_point(*local_position)
        if inside != self._mouse_inside:
            self._mouse_inside = inside
            self._set_text_color(C.CYAN if inside else self._base_color)

    def _set_text_color(self, color):
        Animation.cancel_all(self, "color")
        Animation(color=color, duration=0.16, t="out_cubic").start(self)

    def on_state(self, *_):
        if self.state == "down":
            self._set_text_color(C.CYAN)
        else:
            self._set_text_color(C.CYAN if self._mouse_inside else self._base_color)


class RoundedPhoto(Widget):
    source = StringProperty("")
    radius = NumericProperty(dp(18))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas:
            self._color = Color(1, 1, 1, 1)
            self._rect = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[self.radius], source=self.source
            )
        self.bind(pos=self._sync, size=self._sync, source=self._sync)

    def _sync(self, *_):
        self._rect.pos, self._rect.size = self.pos, self.size
        self._rect.radius = [self.radius]
        self._rect.source = self.source
        texture = self._rect.texture
        if texture and texture.width > 0 and texture.height > 0 and self.width > 0 and self.height > 0:
            image_ratio = texture.width / texture.height
            frame_ratio = self.width / self.height
            if image_ratio > frame_ratio:
                visible_width = frame_ratio / image_ratio
                left = (1 - visible_width) / 2
                self._rect.tex_coords = (
                    left, 0, left + visible_width, 0,
                    left + visible_width, 1, left, 1,
                )
            else:
                visible_height = image_ratio / frame_ratio
                bottom = (1 - visible_height) / 2
                self._rect.tex_coords = (
                    0, bottom, 1, bottom,
                    1, bottom + visible_height, 0, bottom + visible_height,
                )


# --- Constructores de UI y utilidades ---


def txt(
    text,
    font_size=13,
    color=None,
    bold=False,
    height=None,
    halign="left",
    valign="middle",
    theme_fixed=None,
    **kwargs,
):
    label = Label(
        text=text,
        color=C.NAVY if color is None else color,
        font_name="InterBold" if bold else "Inter",
        font_size=sp(font_size),
        halign=halign,
        valign=valign,
        size_hint_y=None,
        height=dp(height or max(font_size * 1.55, 18)),
        **kwargs,
    )
    if theme_fixed is True or (theme_fixed is None and color == C.TEXT_LIGHT):
        label._theme_fixed_colors = {"color"}
    label.bind(size=lambda w, _: setattr(w, "text_size", (w.width, None)))
    return label


def valid_email(value):
    return bool(_EMAIL_RE.fullmatch(value.strip()))


def icon(name, color=None, size=20):
    return MDIcon(
        icon=name,
        theme_text_color="Custom",
        text_color=C.MUTED if color is None else color,
        font_size=sp(size),
        size_hint=(None, None),
        size=(dp(size + 4), dp(size + 4)),
    )


def row(height=None, spacing=8, padding=0):
    return BoxLayout(
        orientation="horizontal",
        spacing=dp(spacing),
        padding=_dp_padding(padding),
        size_hint_y=None if height else 1,
        height=dp(height) if height else 100,
    )


def column(spacing=10, padding=0, height=None):
    return BoxLayout(
        orientation="vertical",
        spacing=dp(spacing),
        padding=_dp_padding(padding),
        size_hint_y=None if height is not None else 1,
        height=dp(height or 100),
    )


def auto_column(spacing=10, padding=0):
    box = column(spacing=spacing, padding=padding, height=1)
    box.bind(minimum_height=box.setter("height"))
    return box


def pill(text, active=True, green=False):
    bg = C.GREEN_BG if green else (C.LIGHT if active else C.BG)
    fg = C.GREEN if green else (C.BLUE if active else C.MUTED)
    chip = Surface(
        orientation="horizontal",
        bg_color=bg,
        radius=dp(50),
        size_hint=(None, None),
        width=dp(max(58, len(text) * 7.5 + 24)),
        height=dp(26),
        padding=(dp(9), 0),
    )
    chip.add_widget(txt(text, 10.5, fg, bold=True, halign="center"))
    return chip


def pill_button(text, callback, active=True):
    chip = ClickSurface(
        orientation="horizontal",
        bg_color=C.LIGHT if active else C.BG,
        radius=dp(50),
        size_hint=(None, None),
        width=dp(max(54, len(text) * 6.5 + 18)),
        height=dp(26),
        padding=(dp(9), 0),
        neon_fill=True,
    )
    chip.label = txt(
        text,
        10.5,
        C.BLUE if active else C.MUTED,
        bold=True,
        halign="center",
    )
    chip.normal_text_color = chip.label.color
    chip.add_widget(chip.label)
    chip.bind(on_release=lambda *_: callback())
    return chip


def primary_button(text, callback, light=False, height=50, danger=False):
    if danger:
        background_color = C.RED_BG if light else C.RED
        label_color = C.RED if light else C.ON_DANGER
    else:
        background_color = C.LIGHT if light else C.BLUE
        label_color = C.BLUE if light else C.ON_PRIMARY
    button = ClickSurface(
        orientation="horizontal",
        bg_color=background_color,
        radius=dp(16),
        size_hint_y=None,
        height=dp(height),
        padding=(dp(12), 0),
        neon_fill=not danger,
    )
    button.label = txt(
        text,
        14,
        label_color,
        True,
        halign="center",
        theme_fixed=False,
    )
    button.normal_text_color = label_color
    button.add_widget(button.label)
    button.bind(on_release=lambda *_: callback())
    return button


def input_field(label, value, icon_name, password=False, active=False):
    wrap = column(spacing=6, height=72)
    wrap.add_widget(txt(label, 12, C.NAVY, True, height=18))
    box = Surface(
        orientation="horizontal",
        spacing=dp(8),
        padding=(dp(12), 0),
        bg_color=C.WHITE,
        border_color=C.BLUE if active else C.BORDER,
        border_width=dp(2 if active else 1),
        radius=dp(10),
        size_hint_y=None,
        height=dp(48),
    )
    box.add_widget(icon(icon_name, C.MUTED, 18))
    field = TextInput(
        text=value,
        password=password,
        multiline=False,
        background_color=(0, 0, 0, 0),
        foreground_color=C.NAVY,
        cursor_color=C.BLUE,
        font_name="Inter",
        font_size=sp(13),
        padding=(0, dp(14), 0, dp(12)),
    )
    box.add_widget(field)
    wrap.field = field
    wrap.input_box = box
    wrap._field_active = active
    if password:
        eye = ClickSurface(
            orientation="horizontal",
            bg_color=(0, 0, 0, 0),
            size_hint=(None, None),
            size=(dp(48), dp(48)),
        )
        eye_icon = icon("eye-outline", C.MUTED, 18)
        eye.add_widget(eye_icon)

        def toggle_password(*_):
            field.password = not field.password
            eye_icon.icon = "eye-off-outline" if field.password else "eye-outline"

        eye.bind(on_release=toggle_password)
        box.add_widget(eye)
    wrap.add_widget(box)
    error_label = txt("", 10, C.RED, height=0)
    error_label.opacity = 0
    wrap.error_label = error_label
    wrap.add_widget(error_label)
    return wrap


def set_field_error(field_wrap, message=""):
    """Show or clear field validation feedback without rebuilding the form."""
    message = str(message)
    field_wrap.error_label.text = message
    field_wrap.error_label.height = dp(16) if message else 0
    field_wrap.error_label.opacity = 1 if message else 0
    field_wrap.height = dp(94 if message else 72)
    field_wrap.input_box.border_color = C.RED if message else (
        C.BLUE if field_wrap._field_active else C.BORDER
    )


def bind_field_error_clear(field_wrap):
    field_wrap.field.bind(
        text=lambda *_: set_field_error(field_wrap),
    )


def notice(title, body, icon_name="information-outline"):
    card = Surface(
        orientation="horizontal",
        spacing=dp(9),
        padding=dp(10),
        bg_color=C.LIGHT,
        border_color=(*C.CYAN[:3], 0.22),
        radius=dp(13),
        size_hint_y=None,
        height=dp(90),
    )
    badge = Surface(
        orientation="horizontal",
        bg_color=C.WHITE,
        radius=dp(11),
        size_hint=(None, None),
        size=(dp(36), dp(36)),
        padding=dp(8),
    )
    badge.add_widget(icon(icon_name, C.BLUE, 19))
    card.add_widget(badge)
    copy = column(spacing=2)
    copy.add_widget(txt(title, 12, C.BLUE_DARK, True, height=24))
    copy.add_widget(txt(body, 10.5, C.MUTED, height=42, valign="top"))
    card.add_widget(copy)
    return card


def confirm_action(
    title,
    message,
    callback,
    confirm_label="Eliminar",
    danger=True,
):
    popup = Popup(
        title=title,
        title_size=sp(16),
        title_color=C.CYAN,
        title_font="InterSemiBold",
        separator_color=C.CYAN,
        background_color=C.MODAL_BG,
        size_hint=(0.9, None),
        height=dp(220),
        auto_dismiss=False,
    )
    content = column(spacing=10, padding=(16, 8, 16, 12))
    content.add_widget(notice("Confirma esta acción", message, "alert-circle-outline"))
    actions = row(height=52, spacing=8)
    actions.add_widget(primary_button("Cancelar", popup.dismiss, light=True, height=48))

    def confirm():
        popup.dismiss()
        callback()

    actions.add_widget(
        primary_button(
            confirm_label,
            confirm,
            height=48,
            danger=danger,
        )
    )
    content.add_widget(actions)
    popup.content = content
    popup.open()
    return popup


def theme_toggle():
    app = MDApp.get_running_app()
    dark_mode = app.dark_mode
    toggle = ClickSurface(
        orientation="horizontal",
        spacing=dp(5),
        padding=(dp(7), 0),
        bg_color=C.LIGHT,
        border_color=(*C.CYAN[:3], 0.35),
        border_width=dp(1),
        radius=dp(15),
        size_hint=(None, None),
        size=(dp(88), dp(48)),
    )
    toggle._is_theme_toggle = True
    toggle.theme_icon = icon(
        "moon-waning-crescent" if dark_mode else "weather-sunny",
        C.CYAN if dark_mode else C.BLUE,
        15,
    )
    toggle.add_widget(toggle.theme_icon)
    label = txt("Oscuro" if dark_mode else "Claro", 9.5, C.NAVY, True, halign="center")
    toggle.label = label
    toggle.normal_text_color = C.NAVY
    toggle.add_widget(label)
    toggle.bind(on_release=lambda *_: app.set_dark_mode(not app.dark_mode))
    return toggle


def context_header(
    title,
    subtitle="",
    access=True,
    back=None,
    role="CONDUCTOR",
    accent=None,
    surface_color=None,
    logout=False,
):
    accent_color = accent or C.BLUE
    box = Surface(
        orientation="vertical",
        spacing=dp(8),
        padding=(dp(16), dp(8), dp(16), dp(10)),
        bg_color=surface_color or C.WHITE,
        border_color=(*accent_color[:3], 0.28) if accent else C.BORDER,
        border_width=dp(0.5),
        radius=0,
        size_hint_y=None,
        height=dp(170 if subtitle else 130),
    )
    top = row(height=48)
    top.add_widget(txt("00 / ACCESO" if access else f"01 / {role}", 9, accent_color, True))
    top.add_widget(theme_toggle())
    if logout:
        button = ClickSurface(
            orientation="horizontal",
            spacing=dp(4),
            padding=(dp(7), 0),
            bg_color=C.RED_BG,
            border_color=(*C.RED[:3], 0.35),
            radius=dp(12),
            size_hint=(None, None),
            size=(dp(72), dp(48)),
        )
        button.add_widget(icon("logout", C.RED, 14))
        button.label = txt("Salir", 9, C.RED, True, halign="center")
        button.normal_text_color = C.RED
        button.add_widget(button.label)
        button.bind(on_release=lambda *_: MDApp.get_running_app().logout())
        top.add_widget(button)
    box.add_widget(top)

    title_row = row(height=56, spacing=8)
    if back:
        arrow = TapLabel(
            text="‹",
            color=C.NAVY,
            font_name="Inter",
            font_size=sp(34),
            size_hint_x=None,
            width=dp(48),
        )
        arrow.bind(on_release=lambda *_: back())
        title_row.add_widget(arrow)
    title_row.add_widget(txt(title, 23, C.NAVY, True, height=56))
    box.add_widget(title_row)

    if subtitle:
        box.add_widget(txt(subtitle, 12, C.MUTED, height=32, valign="top"))
    return box


def scroll_content(padding=(20, 0, 20, 16), spacing=12):
    scroll = ScrollView(do_scroll_x=False, bar_width=dp(2))
    content = auto_column(spacing=spacing, padding=padding)
    scroll.add_widget(content)
    return scroll, content


class ParkScreen(Screen):
    bg_color = ListProperty()
    compact = BooleanProperty(True)

    def __init__(self, **kwargs):
        kwargs.setdefault("bg_color", C.BG)
        super().__init__(**kwargs)
        with self.canvas.before:
            self._color = Color(*self.bg_color)
            self._background = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg, bg_color=self._sync_bg)
        self.bind(size=self._update_responsive_layout, children=self._update_responsive_layout)
        self._update_responsive_layout()

    def _sync_bg(self, *_):
        self._color.rgba = self.bg_color
        self._background.pos, self._background.size = self.pos, self.size

    def _update_responsive_layout(self, *_):
        self.compact = is_compact(self.width)
        max_width = dp(RESPONSIVE_MAX_WIDTH_DP)
        for child in self.children:
            child.size_hint = (None, None)
            child.width = (
                self.width
                if self.compact
                else min(self.width, max_width)
            )
            child.height = self.height
            child.x = (self.width - child.width) / 2
            child.y = 0

    def go(self, name, direction="left"):
        app = MDApp.get_running_app()
        manager = app.root
        if (
            manager.disabled
            or manager.transition.is_active
            or manager.current == name
        ):
            return

        source = manager.current
        same_role_module = any(
            source in module and name in module for module in _ROLE_MODULES
        )
        use_fade = same_role_module or (source == "splash" and name == "welcome")
        if use_fade:
            transition = FadeTransition(duration=NAVIGATION_FADE_DURATION)
        else:
            transition = SlideTransition(
                direction=direction,
                duration=NAVIGATION_SLIDE_DURATION,
            )
        transition.bind(
            on_complete=lambda *_: setattr(manager, "disabled", False)
        )
        manager.transition = transition
        manager.disabled = True
        manager.current = name