"""Pantallas y navegación del rol Conductor."""

import math
import re
from datetime import datetime
from importlib import import_module

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.slider import Slider
from kivy.uix.switch import Switch
from kivy.uix.widget import Widget
from kivy.utils import platform
from kivy_garden.mapview import MapMarker, MapSource, MapView
from kivymd.app import MDApp

from .common import (
    C, ClickSurface, ParkScreen, RoundedPhoto, Surface, TapLabel, auto_column,
    bind_field_error_clear, column, confirm_action, context_header, icon,
    input_field, pill, primary_button, row, scroll_content, set_field_error,
    theme_toggle, txt,
)
from .data import ASSETS, PARKINGS
from .pagos import show_payment_options
from .parking_logic import (
    CANCELLED,
    COMPLETED,
    INSIDE,
    RESERVED,
    find_free_spot_id,
)
from .storage import hash_password_change

# Rol Conductor: búsqueda, filtros y detalle de parqueaderos.

_STATUS_STYLES = {
    "loading": ("BLUE", "LIGHT", "crosshairs-gps"),
    "success": ("GREEN", "GREEN_BG", "map-marker-check"),
    "error": ("RED", "RED_BG", "map-marker-alert"),
    "info": ("MUTED", "LIGHT", "information-outline"),
}


def parking_card(
    name,
    address,
    available,
    price,
    distance,
    selected=False,
    callback=None,
    rating="4.9",
    covered=True,
    electric=False,
    image=None,
    sector=None,
):
    card = ClickSurface(
        orientation="vertical",
        spacing=dp(6),
        padding=dp(12),
        bg_color=C.WHITE,
        border_color=C.BLUE if selected else C.BORDER,
        border_width=dp(2 if selected else 1),
        radius=dp(16),
        size_hint_y=None,
        height=dp(160),
    )
    identity = row(height=56, spacing=10)
    logo = RoundedPhoto(
        source=str(ASSETS / image) if image else "",
        radius=dp(12),
        size_hint=(None, None),
        size=(dp(48), dp(48)),
    )
    identity.add_widget(logo)
    copy = column(spacing=1)
    copy.add_widget(txt(name, 13, C.NAVY, True, height=34))
    location = f"{sector or address} · {distance or 'Distancia no disponible'}"
    copy.add_widget(txt(location, 10, C.MUTED, height=19))
    identity.add_widget(copy)
    rating_label = txt(f"★ {rating}", 11, C.NAVY, True, halign="right")
    rating_label.size_hint_x = None
    rating_label.width = dp(50)
    identity.add_widget(rating_label)
    card.add_widget(identity)
    availability = row(height=34)
    availability.add_widget(availability_badge(available))
    availability.add_widget(txt(f"${price:.2f} / h", 16, C.NAVY, True, halign="right"))
    card.add_widget(availability)
    feature_strip = Surface(
        orientation="horizontal",
        spacing=dp(8),
        padding=(dp(8), dp(3)),
        bg_color=C.LIGHT,
        border_color=(*C.CYAN[:3], 0.22),
        radius=dp(9),
        size_hint_y=None,
        height=dp(32),
    )
    features = ["Techado" if covered else "A cielo abierto"]
    if electric:
        features.append("Carga eléctrica")
    feature_strip.add_widget(
        txt("  ·  ".join(features), 10, C.BLUE_DARK, True, height=24)
    )
    card.add_widget(feature_strip)
    if callback:
        card.bind(on_release=lambda *_: callback())
    return card


def availability_badge(available):
    if available <= 0:
        label, foreground, background = "Sin espacios", C.RED, C.RED_BG
    elif available <= 3:
        label = f"Últimos {available}"
        foreground, background = C.AMBER, C.AMBER_BG
    else:
        label = f"{available} disponibles"
        foreground, background = C.GREEN, C.GREEN_BG
    badge = Surface(
        orientation="horizontal",
        padding=(dp(10), 0),
        bg_color=background,
        radius=dp(50),
        size_hint=(None, None),
        height=dp(30),
        width=dp(max(90, len(label) * 6.5 + 20)),
    )
    badge.add_widget(txt(label, 10, foreground, True, halign="center"))
    return badge


def empty_state(title, message, icon_name, action_text=None, action=None):
    state = Surface(
        orientation="vertical",
        spacing=dp(8),
        padding=dp(16),
        bg_color=C.WHITE,
        border_color=C.BORDER,
        radius=dp(16),
        size_hint_y=None,
        height=dp(200 if action else 144),
    )
    state.add_widget(icon(icon_name, C.BLUE, 26))
    state.add_widget(txt(title, 14, C.NAVY, True, halign="center", height=24))
    state.add_widget(
        txt(message, 11, C.MUTED, halign="center", height=36, valign="top")
    )
    if action and action_text:
        state.add_widget(primary_button(action_text, action, light=True, height=48))
    return state


def status_banner(message, state="info"):
    foreground_name, background_name, icon_name = _STATUS_STYLES[state]
    foreground = getattr(C, foreground_name)
    background = getattr(C, background_name)
    banner = Surface(
        orientation="horizontal",
        spacing=dp(8),
        padding=(dp(12), dp(6)),
        bg_color=background,
        border_color=(*foreground[:3], 0.22),
        radius=dp(12),
        size_hint_y=None,
        height=dp(52),
    )
    banner.status_icon = icon(icon_name, foreground, 18)
    banner.status_label = txt(message, 10, foreground, True, height=38, valign="middle")
    banner.add_widget(banner.status_icon)
    banner.add_widget(banner.status_label)
    banner.set_status = lambda text, status: _update_status_banner(
        banner,
        text,
        status,
    )
    return banner


def _update_status_banner(banner, message, state):
    foreground_name, background_name, icon_name = _STATUS_STYLES[state]
    foreground = getattr(C, foreground_name)
    background = getattr(C, background_name)
    banner.bg_color = background
    banner.border_color = (*foreground[:3], 0.22)
    banner.status_icon.icon = icon_name
    banner.status_icon.text_color = foreground
    banner.status_label.color = foreground
    banner.status_label.text = message


def active_filters_bar(on_clear):
    app = MDApp.get_running_app()
    bar = Surface(
        orientation="horizontal",
        spacing=dp(8),
        padding=(dp(10), dp(5)),
        bg_color=C.LIGHT,
        border_color=C.BORDER,
        radius=dp(12),
        size_hint_y=None,
        height=dp(0),
    )
    summary = txt("", 10, C.NAVY, True, height=44, valign="middle")
    summary.size_hint_x = 1
    clear_button = primary_button("Limpiar", on_clear, light=True, height=48)
    clear_button.size_hint_x = None
    clear_button.width = dp(88)
    bar.summary = summary
    bar.clear_button = clear_button
    bar.add_widget(summary)
    bar.add_widget(clear_button)

    def refresh():
        active = []
        if app.search_query.strip():
            query = app.search_query.strip()
            active.append(f"“{query[:18]}{'…' if len(query) > 18 else ''}”")
        if app.max_price < 5:
            active.append(f"≤ ${app.max_price:.2f}/h")
        if app.only_covered:
            active.append("Techados")
        summary.text = "Activos · " + " · ".join(active) if active else ""
        bar.height = dp(58 if active else 0)
        clear_button.disabled = not active
        clear_button.opacity = 1 if active else 0

    bar.refresh = refresh
    refresh()
    return bar


def clear_driver_filters():
    app = MDApp.get_running_app()
    app.search_query = ""
    app.max_price = 5.0
    app.only_covered = False
    if app.root:
        for screen_name in ("home", "nearby", "driver_map"):
            field = getattr(app.root.get_screen(screen_name), "search_field", None)
            if field:
                field.text = ""
        filters = app.root.get_screen("filters")
        filters.price_slider.value = 5
        filters.covered_switch.active = False
    app.refresh_results()


def bottom_nav(screen):
    accent = C.DRIVER_ACCENT
    nav = Surface(
        orientation="horizontal",
        padding=(dp(12), dp(6)),
        bg_color=C.WHITE,
        border_color=(*accent[:3], 0.24),
        border_width=dp(1),
        radius=0,
        size_hint_y=None,
        height=dp(64),
    )
    for name, icon_name, target in (
        ("Explorar", "map-outline", "home"),
        ("Reservas", "ticket-confirmation-outline", "reservations"),
        ("Vehículos", "car-outline", "vehicles"),
        ("Perfil", "account-outline", "profile"),
    ):
        active = screen.name == target
        item = ClickSurface(
            orientation="vertical",
            spacing=dp(1),
            padding=(dp(4), dp(2)),
            bg_color=(*accent[:3], 0.10) if active else (0, 0, 0, 0),
            border_color=(*accent[:3], 0.18) if active else (0, 0, 0, 0),
            border_width=dp(1),
            radius=dp(12),
            size_hint_y=1,
        )
        item.add_widget(icon(icon_name, accent if active else C.MUTED, 21))
        item.add_widget(
            txt(name, 9.5, accent if active else C.MUTED, active, halign="center")
        )
        if target in {"home", "reservations", "vehicles"}:
            item.bind(
                on_release=lambda *_,
                destination=target: screen.go(destination),
            )
        else:
            item.bind(on_release=lambda *_: screen.open_profile())
        nav.add_widget(item)
    return nav


class MapPanel(MapView):
    def __init__(self, **kwargs):
        super().__init__(
            lat=-0.180,
            lon=-78.484,
            zoom=13,
            map_source=MapSource(
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
                cache_key="osm",
                image_ext="png",
                attribution="© OpenStreetMap contributors",
            ),
            **kwargs,
        )
        self.size_hint_y = None
        self.height = dp(285)
        self.markers = []
        self.user_marker = None
        self._parking_coordinates = []
        self.bind(size=self._fit_to_parkings)

    def set_parkings(self, parkings, on_select):
        for marker in self.markers:
            self.remove_marker(marker)
        self.markers.clear()
        coordinates = []
        for parking in parkings:
            latitude = parking.get("latitude")
            longitude = parking.get("longitude")
            if (
                not isinstance(latitude, (int, float))
                or not isinstance(longitude, (int, float))
                or not math.isfinite(latitude)
                or not math.isfinite(longitude)
                or not -90 <= latitude <= 90
                or not -180 <= longitude <= 180
            ):
                continue
            marker = MapMarker(lat=latitude, lon=longitude)
            marker.color = C.GREEN
            marker.bind(on_release=lambda *_args, item=parking: on_select(item))
            self.add_marker(marker)
            self.markers.append(marker)
            coordinates.append((latitude, longitude))
        self._parking_coordinates = coordinates
        self._fit_to_parkings()

    def _fit_to_parkings(self, *_):
        if not self._parking_coordinates:
            return
        latitudes = [latitude for latitude, _ in self._parking_coordinates]
        longitudes = [longitude for _, longitude in self._parking_coordinates]
        center_latitude = (min(latitudes) + max(latitudes)) / 2
        center_longitude = (min(longitudes) + max(longitudes)) / 2
        self.center_on(center_latitude, center_longitude)

        latitude_span = (max(latitudes) - min(latitudes)) * 111.32
        longitude_span = (
            (max(longitudes) - min(longitudes))
            * 111.32
            * math.cos(math.radians(center_latitude))
        )
        span = max(latitude_span, longitude_span, 0.5)
        viewport = max(1, min(self.width, self.height))
        zoom = math.floor(math.log2(viewport * 156.543 / (span * 1.35)))
        self.zoom = max(8, min(15, zoom))

    def set_user_location(self, latitude, longitude, center=True):
        if self.user_marker:
            self.remove_marker(self.user_marker)
        self.user_marker = MapMarker(lat=latitude, lon=longitude)
        self.user_marker.color = C.BLUE
        self.add_marker(self.user_marker)
        if center:
            self.center_on(latitude, longitude)
            self.zoom = max(self.zoom, 16)


class DriverShell(ParkScreen):
    def shell(self, header, body):
        root = column(spacing=0)
        root.add_widget(header)
        root.add_widget(body)
        root.add_widget(bottom_nav(self))
        self.add_widget(root)

    def open_profile(self):
        app = MDApp.get_running_app()
        if not app.current_email:
            app.toast("Inicia sesión para consultar tu perfil.", error=True)
            self.go("login")
            return
        self.go("profile")


class HomeHero(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(218)
        self.sources = (
            str(ASSETS / "3a277.png"),
            str(ASSETS / "f13f8.png"),
        )
        self.slides = (
            ("PARKQUITO · QUITO", "Tu ciudad se mueve.\nEncuentra tu espacio."),
            ("RESERVA EN MINUTOS", "Un lugar para ti.\nSin vueltas."),
        )
        self.image_index = 0
        self.photo = RoundedPhoto(
            source=self.sources[self.image_index],
            radius=dp(20),
            size_hint=(1, 1),
        )
        self.add_widget(self.photo)

        caption = Surface(
            orientation="horizontal",
            spacing=dp(8),
            padding=(dp(15), dp(9)),
            bg_color=C.HERO_BG,
            radius=dp(16),
            size_hint=(0.94, None),
            height=dp(88),
            pos_hint={"x": 0.03, "y": 0.035},
        )
        copy = column(spacing=1)
        self.caption_eyebrow = txt(
            self.slides[0][0],
            9,
            C.CYAN,
            True,
            height=17,
        )
        self.caption_title = txt(
            self.slides[0][1],
            15,
            C.TEXT_LIGHT,
            True,
            height=46,
        )
        copy.add_widget(self.caption_eyebrow)
        copy.add_widget(self.caption_title)
        caption.add_widget(copy)
        self.add_widget(caption)

        self.previous_button = self._arrow_button("chevron-left", -1)
        self.previous_button.pos_hint = {"x": 0.035, "center_y": 0.53}
        self.add_widget(self.previous_button)
        self.next_button = self._arrow_button("chevron-right", 1)
        self.next_button.pos_hint = {"right": 0.965, "center_y": 0.53}
        self.add_widget(self.next_button)

        self.counter = Surface(
            orientation="horizontal",
            padding=(dp(9), 0),
            bg_color=C.WHITE,
            radius=dp(12),
            size_hint=(None, None),
            size=(dp(82), dp(30)),
            pos_hint={"right": 0.96, "top": 0.94},
        )
        self.counter.add_widget(
            txt("01 / 02", 9, C.BLUE_DARK, True, halign="center")
        )
        self.counter_label = self.counter.children[0]
        self.add_widget(self.counter)

    def _arrow_button(self, icon_name, direction):
        button = ClickSurface(
            orientation="horizontal",
            bg_color=(0.035, 0.09, 0.17, 0.72),
            border_color=(1, 1, 1, 0.38),
            border_width=dp(1),
            radius=dp(24),
            size_hint=(None, None),
            size=(dp(48), dp(48)),
            padding=dp(6),
        )
        button.add_widget(icon(icon_name, C.TEXT_LIGHT, 22))
        button.bind(on_release=lambda *_: self.advance(direction=direction))
        return button

    def advance(self, *_event_args, direction=1):
        direction = -1 if direction < 0 else 1
        self.image_index = (self.image_index + direction) % len(self.sources)
        Animation.cancel_all(self.photo, "opacity", "x")
        self.photo.x = self.x + dp(18 * direction)
        self.photo.opacity = 0
        self.photo.source = self.sources[self.image_index]
        self.caption_eyebrow.text, self.caption_title.text = self.slides[
            self.image_index
        ]
        self.counter_label.text = (
            f"{self.image_index + 1:02d} / {len(self.sources):02d}"
        )
        Animation(
            x=self.x,
            opacity=1,
            duration=0.42,
            t="out_cubic",
        ).start(self.photo)


class HomeScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        app = MDApp.get_running_app()
        top = Surface(
            orientation="horizontal",
            spacing=dp(6),
            padding=(dp(12), 0),
            bg_color=C.WHITE,
            border_color=C.BORDER,
            radius=0,
            size_hint_y=None,
            height=dp(62),
        )
        brand_mark = Surface(
            orientation="horizontal",
            bg_color=C.BLUE,
            radius=dp(12),
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            padding=dp(8),
        )
        brand_mark.add_widget(icon("parking", C.ON_PRIMARY, 19))
        top.add_widget(brand_mark)
        brand_copy = column(spacing=0)
        brand_copy.size_hint_x = None
        brand_copy.width = dp(104)
        brand_copy.add_widget(txt("PARKQUITO", 13, C.NAVY, True, height=19))
        brand_copy.add_widget(txt("PRO · MOVILIDAD", 8.5, C.MUTED, True, height=15))
        top.add_widget(brand_copy)
        top.add_widget(Widget())
        location = Surface(
            orientation="horizontal",
            spacing=dp(4),
            padding=(dp(8), 0),
            bg_color=C.LIGHT,
            radius=dp(12),
            size_hint=(None, None),
            size=(dp(72), dp(32)),
        )
        location.add_widget(icon("map-marker-outline", C.BLUE, 15))
        location.add_widget(
            txt("Quito", 10, C.BLUE_DARK, True, height=24)
        )
        top.add_widget(location)
        top.add_widget(theme_toggle())

        actions = row(height=48, spacing=8, padding=(20, 0))
        self.login_action = TapLabel(
            text=(
                f"Hola, {app.current_user.split()[0]}"
                if app.current_user
                else "Iniciar sesión"
            ),
            color=C.NAVY,
            font_name="Inter",
            font_size=sp(11.5),
            halign="left",
        )
        self.login_action.bind(on_release=lambda *_: self.go("login"))
        reservations_action = TapLabel(
            text="Mis reservas ›",
            color=C.BLUE,
            font_name="Inter",
            font_size=sp(11.5),
            halign="right",
        )
        reservations_action.bind(
            on_release=lambda *_: self.go("reservations")
        )
        actions.add_widget(self.login_action)
        actions.add_widget(reservations_action)

        scroll, body = scroll_content((20, 12, 20, 16), 12)
        body.add_widget(
            txt(
                "Estaciona mejor.\nDisfruta tu día.",
                27,
                C.NAVY,
                True,
                height=70,
                valign="top",
            )
        )
        body.add_widget(
            txt(
                "Encuentra espacios seguros cerca de tu destino.",
                12,
                C.MUTED,
                height=24,
                valign="top",
            )
        )
        self.hero = HomeHero()
        body.add_widget(self.hero)
        search = input_field("¿A dónde vas?", "", "map-marker-outline")
        search.field.hint_text = "Lugar, dirección o sector"
        search.field.bind(on_text_validate=lambda *_: self.submit_search())
        self.search_field = search.field
        body.add_widget(search)
        search_actions = row(height=48, spacing=8)
        search_actions.add_widget(
            primary_button("Buscar parqueaderos", self.submit_search, height=48)
        )
        when = TapLabel(
            text="Ahora",
            color=C.BLUE,
            font_name="Inter",
            font_size=sp(11),
            halign="center",
            size_hint_x=None,
            width=dp(64),
        )
        when.bind(on_release=lambda *_: app.toast("Mostrando disponibilidad para hoy"))
        search_actions.add_widget(when)
        body.add_widget(search_actions)
        body.add_widget(
            txt(
                "✓ Espacios disponibles en tu zona     ✓ Reserva fácil y segura",
                10,
                C.BLUE,
                True,
                height=26,
            )
        )
        self.map_panel = MapPanel()
        body.add_widget(self.map_panel)
        body.add_widget(
            txt(
                "© OpenStreetMap contributors",
                8,
                C.MUTED,
                height=18,
                halign="right",
            )
        )
        section = column(spacing=4, height=80)
        section.add_widget(txt("Parqueaderos cerca de ti", 15, C.NAVY, True, height=28))
        section_actions = row(height=48, spacing=8)
        section_actions.add_widget(
            primary_button(
                "Mapa GPS",
                lambda: self.go("driver_map"),
                light=True,
                height=48,
            )
        )
        section_actions.add_widget(
            primary_button(
                "Filtros",
                lambda: self.go("filters"),
                light=True,
                height=48,
            )
        )
        section.add_widget(section_actions)
        body.add_widget(section)
        self.filter_bar = active_filters_bar(clear_driver_filters)
        body.add_widget(self.filter_bar)
        self.results = auto_column(spacing=10)
        body.add_widget(self.results)

        root = column(spacing=0)
        root.add_widget(top)
        root.add_widget(actions)
        root.add_widget(scroll)
        root.add_widget(bottom_nav(self))
        self.add_widget(root)
        self.refresh_results()

    def on_enter(self, *_):
        if not getattr(self, "_hero_event", None):
            self._hero_event = Clock.schedule_interval(self.hero.advance, 5)

    def on_leave(self, *_):
        event = getattr(self, "_hero_event", None)
        if event:
            event.cancel()
            self._hero_event = None

    def on_pre_enter(self, *_):
        app = MDApp.get_running_app()
        self.login_action.text = (
            f"Hola, {app.current_user.split()[0]}"
            if app.current_user
            else "Iniciar sesión"
        )

    def submit_search(self):
        app = MDApp.get_running_app()
        app.search_query = self.search_field.text.strip()
        app.refresh_results()

    def refresh_results(self):
        self.filter_bar.refresh()
        self.results.clear_widgets()
        visible = MDApp.get_running_app().visible_parkings()
        available = [
            parking
            for parking in visible
            if parking.get("active", True) and parking.get("available", 0) > 0
        ]
        self.map_panel.set_parkings(available, self.open_parking)
        for parking in visible:
            self.results.add_widget(
                parking_card(
                    parking["name"],
                    parking["address"],
                    parking["available"],
                    parking["price"],
                    parking["distance"],
                    callback=lambda item=parking: self.open_parking(item),
                    rating=parking["rating"],
                    covered=parking["covered"],
                    electric=parking["electric"],
                    image=parking["image"],
                    sector=parking.get("sector"),
                )
            )
        if not visible:
            self.results.add_widget(
                empty_state(
                    "Sin resultados",
                    "Prueba otra zona o ajusta los filtros de búsqueda.",
                    "map-search-outline",
                    "Ajustar filtros",
                    lambda: self.go("filters"),
                )
            )

    def open_parking(self, parking):
        app = MDApp.get_running_app()
        app.selected_parking = parking
        self.go("detail")


class NearbyScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        header = context_header(
            "Espacios cerca de ti",
            "La Carolina, Quito",
            access=False,
            back=lambda: self.go("home", "right"),
        )
        scroll, body = scroll_content((20, 0, 20, 14), 12)
        search = input_field("Tu destino", "", "magnify")
        search.field.hint_text = "Lugar, dirección o sector"
        search.field.bind(on_text_validate=lambda *_: self.submit_search())
        self.search_field = search.field
        body.add_widget(search)
        body.add_widget(primary_button("Buscar", self.submit_search, height=48))
        self.filter_bar = active_filters_bar(clear_driver_filters)
        body.add_widget(self.filter_bar)
        controls = row(height=48)
        self.result_count = txt("0 resultados", 11, C.MUTED)
        controls.add_widget(self.result_count)
        controls.add_widget(
            primary_button(
                "Filtros",
                lambda: self.go("filters"),
                light=True,
                height=48,
            )
        )
        body.add_widget(controls)
        self.results = auto_column(spacing=12)
        body.add_widget(self.results)
        self.shell(header, scroll)
        self.refresh_results()

    def on_pre_enter(self, *_):
        self.search_field.text = MDApp.get_running_app().search_query
        self.refresh_results()

    def submit_search(self):
        app = MDApp.get_running_app()
        app.search_query = self.search_field.text.strip()
        app.refresh_results()

    def refresh_results(self):
        app = MDApp.get_running_app()
        self.filter_bar.refresh()
        visible = app.visible_parkings()
        self.result_count.text = f"{len(visible)} resultados"
        self.results.clear_widgets()
        for parking in visible:
            card = parking_card(
                parking["name"],
                parking["address"],
                parking["available"],
                parking["price"],
                parking["distance"],
                callback=lambda item=parking: self.open_parking(item),
                rating=parking["rating"],
                covered=parking["covered"],
                electric=parking["electric"],
                image=parking["image"],
                sector=parking.get("sector"),
            )
            self.results.add_widget(card)
        if not visible:
            self.results.add_widget(
                empty_state(
                    "Sin resultados",
                    "No hay parqueaderos que coincidan. Cambia la búsqueda o limpia filtros.",
                    "map-search-outline",
                    "Limpiar filtros",
                    clear_driver_filters,
                )
            )

    def open_parking(self, parking):
        app = MDApp.get_running_app()
        app.selected_parking = parking
        self.go("detail")


class DriverMapScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._gps_started = False
        self._permission_pending = False
        self._location_permission_granted = False
        self._follow_location = False
        self._last_location = None
        header = context_header(
            "Mapa de parqueaderos",
            "Ubica espacios disponibles por sector.",
            access=False,
            back=lambda: self.go("home", "right"),
        )
        scroll, body = scroll_content((16, 0, 16, 14), 8)
        search = input_field("Buscar por sector o dirección", "", "magnify")
        search.field.hint_text = "Iñaquito, La Carolina..."
        search.field.bind(text=self._on_map_search_change)
        self.search_field = search.field
        body.add_widget(search)
        self.filter_bar = active_filters_bar(clear_driver_filters)
        body.add_widget(self.filter_bar)

        controls = row(height=48, spacing=8)
        self.result_count = txt("0 zonas disponibles", 10, C.MUTED)
        controls.add_widget(self.result_count)
        controls.add_widget(
            primary_button(
                "Mi ubicación",
                self.center_on_user,
                light=True,
                height=48,
            )
        )
        body.add_widget(controls)
        self.location_status = status_banner(
            "GPS opcional; también puedes buscar por sector.",
            "info",
        )
        body.add_widget(self.location_status)
        body.add_widget(
            txt(
                "Pines verdes: parqueaderos · Pin azul: tu ubicación",
                9,
                C.MUTED,
                height=18,
            )
        )

        self.map_panel = MapPanel()
        self.map_panel.height = dp(360)
        body.add_widget(self.map_panel)
        body.add_widget(
            txt(
                "© OpenStreetMap contributors",
                8,
                C.MUTED,
                height=18,
                halign="right",
            )
        )
        self.coordinate_notice = txt("", 9.5, C.MUTED, height=28)
        body.add_widget(self.coordinate_notice)
        body.add_widget(txt("Espacios encontrados", 14, C.NAVY, True, height=24))
        self.parking_list = auto_column(spacing=10)
        body.add_widget(self.parking_list)
        self.shell(header, scroll)

    def on_pre_enter(self, *_):
        self.search_field.text = MDApp.get_running_app().search_query
        self.refresh_map()
        self._follow_location = True
        self._request_location()

    def on_leave(self, *_):
        if self._gps_started:
            from plyer import gps

            gps.stop()
            self._gps_started = False

    def refresh_map(self):
        app = MDApp.get_running_app()
        self.filter_bar.refresh()
        available = [
            parking
            for parking in app.visible_parkings()
            if parking.get("active", True)
            and parking.get("available", 0) > 0
        ]
        self.result_count.text = f"{len(available)} zonas disponibles"
        self.map_panel.set_parkings(available, self.open_parking)
        self.parking_list.clear_widgets()
        missing_coordinates = 0
        approximate_coordinates = 0
        for parking in available:
            latitude = parking.get("latitude")
            longitude = parking.get("longitude")
            if (
                not isinstance(latitude, (int, float))
                or not isinstance(longitude, (int, float))
                or not math.isfinite(latitude)
                or not math.isfinite(longitude)
                or not -90 <= latitude <= 90
                or not -180 <= longitude <= 180
            ):
                missing_coordinates += 1
            elif parking.get("coordinates_approximate", False):
                approximate_coordinates += 1
            self.parking_list.add_widget(
                parking_card(
                    parking["name"],
                    parking.get("address", "Dirección no registrada"),
                    parking["available"],
                    parking["price"],
                    parking.get("distance", ""),
                    callback=lambda item=parking: self.open_parking(item),
                    rating=parking.get("rating", "—"),
                    covered=parking.get("covered", False),
                    electric=parking.get("electric", False),
                    image=parking.get("image"),
                    sector=parking.get("sector"),
                )
            )
        if not available:
            self.parking_list.add_widget(
                empty_state(
                    "Sin resultados en el mapa",
                    "No hay espacios disponibles con la búsqueda y filtros actuales.",
                    "map-search-outline",
                    "Limpiar filtros",
                    clear_driver_filters,
                )
            )
        notices = []
        if missing_coordinates:
            notices.append(
                f"{missing_coordinates} ubicación(es) sin coordenadas; "
                "el administrador debe completarlas."
            )
        if approximate_coordinates:
            notices.append(
                f"{approximate_coordinates} ubicación(es) de demostración "
                "son aproximadas; confirma el punto exacto."
            )
        self.coordinate_notice.text = " ".join(notices)

    def _on_map_search_change(self, _field, value):
        app = MDApp.get_running_app()
        app.search_query = value.strip()
        self.refresh_map()

    def _set_location_status(self, message, state="info"):
        self.location_status.set_status(message, state)

    def open_parking(self, parking):
        app = MDApp.get_running_app()
        app.selected_parking = parking
        self.go("detail")

    def center_on_user(self):
        if self._last_location:
            self.map_panel.set_user_location(*self._last_location)
            self._set_location_status("Mostrando tu ubicación actual.", "success")
            return
        self._follow_location = True
        self._request_location()

    def _request_location(self):
        if platform != "android":
            self._set_location_status(
                "GPS no disponible en este dispositivo; busca por sector.",
                "error",
            )
            return
        if self._gps_started or self._permission_pending:
            return
        if self._location_permission_granted:
            self._start_gps()
            return
        self._permission_pending = True
        self._set_location_status(
            "Solicitando permiso para acceder a tu ubicación...",
            "loading",
        )
        android_permissions = import_module("android.permissions")
        android_permissions.request_permissions(
            [
                android_permissions.Permission.ACCESS_FINE_LOCATION,
                android_permissions.Permission.ACCESS_COARSE_LOCATION,
            ],
            self._on_location_permission,
        )

    def _on_location_permission(self, _permissions, grants):
        self._permission_pending = False
        self._location_permission_granted = bool(grants) and all(grants)
        if not self._location_permission_granted:
            self._set_location_status(
                "Permiso GPS denegado; puedes buscar por sector.",
                "error",
            )
            return
        self._start_gps()

    def _start_gps(self):
        from plyer import gps

        try:
            gps.configure(
                on_location=self._on_location,
                on_status=self._on_gps_status,
            )
            gps.start(minTime=3000, minDistance=5)
        except (NotImplementedError, PermissionError, RuntimeError) as error:
            self._set_location_status(f"No se pudo iniciar el GPS: {error}", "error")
            return
        self._gps_started = True
        self._set_location_status("Buscando tu ubicación...", "loading")

    def _on_location(self, **location):
        latitude = float(location["lat"])
        longitude = float(location["lon"])
        Clock.schedule_once(
            lambda *_: self._update_location(latitude, longitude),
            0,
        )

    def _update_location(self, latitude, longitude):
        self._last_location = (latitude, longitude)
        self.map_panel.set_user_location(
            latitude,
            longitude,
            center=self._follow_location,
        )
        self._set_location_status(
            f"Ubicación actual · {latitude:.5f}, {longitude:.5f}",
            "success",
        )
        self._follow_location = False

    def _on_gps_status(self, message, status):
        Clock.schedule_once(
            lambda *_: self._set_location_status(
                f"GPS · {status}",
                "info",
            ),
            0,
        )


class FiltersScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root_body = column(spacing=0)
        scroll, body = scroll_content((20, 0, 20, 14), 11)
        body.add_widget(txt("Personaliza tu búsqueda", 15, C.NAVY, True, height=28))
        self.filter_bar = active_filters_bar(clear_driver_filters)
        body.add_widget(self.filter_bar)
        price = Surface(
            orientation="vertical",
            spacing=dp(8),
            padding=dp(14),
            bg_color=C.WHITE,
            radius=dp(16),
            size_hint_y=None,
            height=dp(140),
        )
        price_row = row(height=24)
        price_row.add_widget(txt("Precio máx. / hora", 12, C.MUTED))
        app = MDApp.get_running_app()
        self.price_label = txt(f"${app.max_price:.2f}", 16, C.BLUE, True, halign="right")
        price_row.add_widget(self.price_label)
        price.add_widget(price_row)
        self.price_slider = Slider(
            min=1,
            max=5,
            value=app.max_price,
            step=0.25,
            cursor_size=(dp(20), dp(20)),
            size_hint_y=None,
            height=dp(48),
        )
        self.price_slider.bind(
            value=lambda _, value: setattr(self.price_label, "text", f"${value:.2f}")
        )
        price.add_widget(self.price_slider)
        limits = row(height=20)
        limits.add_widget(txt("$1.00", 11, C.MUTED))
        limits.add_widget(txt("$5.00+", 11, C.NAVY, True, halign="right"))
        price.add_widget(limits)
        body.add_widget(price)
        service = Surface(
            orientation="horizontal",
            spacing=dp(10),
            padding=dp(14),
            bg_color=C.WHITE,
            radius=dp(16),
            size_hint_y=None,
            height=dp(76),
        )
        service.add_widget(
            txt(
                "Solo parqueaderos cubiertos",
                12,
                C.NAVY,
                True,
            )
        )
        self.covered_switch = Switch(
            active=app.only_covered,
            size_hint=(None, None),
            size=(dp(48), dp(48)),
        )
        service.add_widget(self.covered_switch)
        body.add_widget(service)
        body.add_widget(txt("Tipo de vehículo", 15, C.NAVY, True, height=28))
        body.add_widget(pill("Auto", True))
        body.add_widget(txt("Moto y bicicleta estarán disponibles próximamente.", 10, C.MUTED))
        root_body.add_widget(scroll)
        actions = column(spacing=4, padding=(20, 6, 20, 8), height=116)
        actions.add_widget(
            primary_button("Aplicar filtros", self.apply_filters, height=50)
        )
        actions.add_widget(
            primary_button(
                "Restablecer",
                self.reset_filters,
                light=True,
                height=48,
            )
        )
        root_body.add_widget(actions)
        header = context_header(
            "Filtros",
            "Personaliza tu búsqueda en Quito.",
            access=False,
            back=lambda: self.go("home", "right"),
        )
        self.shell(header, root_body)

    def apply_filters(self):
        app = MDApp.get_running_app()
        app.max_price = self.price_slider.value
        app.only_covered = self.covered_switch.active
        self.filter_bar.refresh()
        app.refresh_results()
        self.go("nearby")

    def reset_filters(self):
        clear_driver_filters()
        self.go("nearby")


class DetailScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_content()

    def on_pre_enter(self, *_):
        self.clear_widgets()
        self.build_content()

    def build_content(self):
        app = MDApp.get_running_app()
        parking = app.selected_parking or PARKINGS[0]
        header = context_header(
            parking["name"],
            "Parqueadero destacado",
            access=False,
            back=lambda: self.go("nearby", "right"),
        )
        content_holder = column(spacing=0)
        scroll, body = scroll_content((20, 0, 20, 12), 11)
        body.add_widget(
            RoundedPhoto(
                source=str(ASSETS / parking["image"]),
                radius=dp(16),
                size_hint_y=None,
                height=dp(155),
            )
        )
        availability = row(height=36)
        availability.add_widget(availability_badge(parking.get("available", 0)))
        availability.add_widget(txt(f"★ {parking['rating']}", 11, C.MUTED, halign="right"))
        body.add_widget(availability)
        body.add_widget(
            txt(
                f"{parking['address']}, {parking.get('sector', 'Quito')} · "
                f"A {parking['distance']} de ti",
                12,
                C.MUTED,
                height=42,
                valign="top",
            )
        )
        services = Surface(
            orientation="horizontal",
            spacing=dp(6),
            padding=(dp(7), dp(6)),
            bg_color=C.LIGHT,
            border_color=(*C.CYAN[:3], 0.22),
            radius=dp(12),
            size_hint_y=None,
            height=dp(42),
        )

        def add_service(label):
            tag = pill(label)
            tag.bg_color = C.WHITE
            services.add_widget(tag)

        add_service("Techado" if parking.get("covered") else "A cielo abierto")
        if parking["electric"]:
            add_service("Carga eléctrica")
        body.add_widget(services)
        rates = Surface(
            orientation="vertical",
            spacing=dp(4),
            padding=dp(14),
            bg_color=C.WHITE,
            radius=dp(16),
            size_hint_y=None,
            height=dp(132),
        )
        data = row(height=24)
        data.add_widget(txt("Tarifa desde", 12, C.MUTED))
        data.add_widget(
            txt(f"${parking['price']:.2f} / hora", 17, C.BLUE, True, halign="right")
        )
        rates.add_widget(data)
        body.add_widget(rates)
        body.add_widget(
            txt(
                "Información, disponibilidad y tarifas de ejemplo para esta demostración. La reserva no genera cobros.",
                11,
                C.MUTED,
                height=40,
                valign="top",
            )
        )
        content_holder.add_widget(scroll)
        action = column(spacing=4, padding=(20, 10, 20, 8), height=92)
        if parking.get("available", 0) > 0:
            action.add_widget(primary_button("Reservar espacio", self.reserve, height=48))
        else:
            action.add_widget(
                primary_button(
                    "Ver otros parqueaderos",
                    lambda: self.go("nearby"),
                    light=True,
                    height=48,
                )
            )
        action.add_widget(txt("Cancelación sin costo hasta 15 min antes.", 11, C.MUTED, halign="center"))
        content_holder.add_widget(action)
        self.shell(header, content_holder)

    def reserve(self):
        app = MDApp.get_running_app()
        if not app.current_email:
            app.toast("Inicia sesión para reservar un espacio.", error=True)
            self.go("login")
            return

        vehicle = next(
            (
                item
                for item in app.vehicles
                if item["owner_email"] == app.current_email
                and item.get("is_default", False)
            ),
            None,
        )
        if not vehicle:
            app.toast("Agrega un vehículo para poder reservar.", error=True)
            self.go("vehicles")
            return

        selected = app.selected_parking or PARKINGS[0]
        parking = next(
            (item for item in app.parkings if item["name"] == selected["name"]),
            None,
        )
        if not parking or not parking.get("active", True):
            app.toast("Este parqueadero no está disponible.", error=True)
            return
        if parking["available"] <= 0:
            app.toast(
                "No quedan espacios disponibles en este parqueadero.",
                error=True,
            )
            return
        existing = next(
            (
                reservation
                for reservation in app.operator_reservations
                if reservation["plate"] == vehicle["plate"]
                and reservation["status"] in (RESERVED, INSIDE)
            ),
            None,
        )
        if existing:
            app.toast("Este vehículo ya tiene una reserva activa.", error=True)
            self.go("reservations")
            return
        spot_id = find_free_spot_id(app.operator_reservations, parking)
        if not spot_id:
            app.toast(
                "No se encontró un espacio disponible para reservar.",
                error=True,
            )
            return

        reservation = {
            "id": f"R-{app.next_reservation_number:03d}",
            "parking": parking["name"],
            "plate": vehicle["plate"],
            "driver": app.current_user,
            "driver_email": app.current_email,
            "vehicle_id": vehicle["id"],
            "price": parking["price"],
            "status": RESERVED,
            "entry_time": "",
            "exit_time": "",
            "spot_id": spot_id,
            "created_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
        }
        app.next_reservation_number += 1
        app.operator_reservations.append(reservation)
        parking["available"] -= 1
        app.save_data()
        app.refresh_results()
        app.refresh_operator_views()
        app.refresh_driver_views()
        self.go("reservations")
        app.toast(f"Reserva {reservation['id']} confirmada para {vehicle['plate']}.", success=True)


class ReservationsScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        header = context_header(
            "Mis reservas",
            "Consulta y administra tus espacios.",
            access=False,
        )
        scroll, body = scroll_content((20, 0, 20, 16), 10)
        self.reservation_list = auto_column(spacing=10)
        body.add_widget(self.reservation_list)
        self.shell(header, scroll)

    def on_pre_enter(self, *_):
        self.refresh_reservations()

    def refresh_reservations(self):
        app = MDApp.get_running_app()
        self.reservation_list.clear_widgets()
        if not app.current_email:
            self.reservation_list.add_widget(
                empty_state(
                    "Inicia sesión",
                    "Accede para consultar y administrar tus reservas.",
                    "account-lock-outline",
                    "Iniciar sesión",
                    lambda: self.go("login"),
                )
            )
            return

        reservations = [
            reservation
            for reservation in app.operator_reservations
            if reservation["driver_email"] == app.current_email
        ]
        if not reservations:
            self.reservation_list.add_widget(
                empty_state(
                    "Aún no tienes reservas",
                    "Busca un espacio y reserva cerca de tu destino.",
                    "ticket-outline",
                    "Explorar parqueaderos",
                    lambda: self.go("home"),
                )
            )
            return

        status_labels = {
            RESERVED: ("CONFIRMADA", True),
            INSIDE: ("EN CURSO", True),
            COMPLETED: ("FINALIZADA", False),
            CANCELLED: ("CANCELADA", False),
        }
        for reservation in reversed(reservations):
            status, is_active = status_labels[reservation["status"]]
            card = Surface(
                orientation="vertical",
                spacing=dp(5),
                padding=dp(12),
                bg_color=C.WHITE,
                radius=dp(14),
                size_hint_y=None,
                height=dp(160 if reservation["status"] in (RESERVED, INSIDE) else 126),
            )
            heading = row(height=25, spacing=8)
            heading.add_widget(txt(reservation["parking"], 12, C.NAVY, True))
            heading.add_widget(
                pill(status, green=is_active, active=is_active)
            )
            card.add_widget(heading)
            vehicle = next(
                (
                    item
                    for item in app.vehicles
                    if item["id"] == reservation["vehicle_id"]
                ),
                None,
            )
            description = (
                f"{reservation['plate']} · {vehicle['make']} {vehicle['model']}"
                if vehicle
                else reservation["plate"]
            )
            card.add_widget(txt(description, 10, C.MUTED, height=19))
            card.add_widget(
                txt(
                    f"Reserva {reservation['id']} · "
                    f"${reservation['price']:.2f}/h · "
                    f"{reservation.get('created_at', 'Datos de prueba')}",
                    9,
                    C.MUTED,
                    height=18,
                )
            )
            if reservation["status"] == RESERVED:
                card.add_widget(
                    primary_button(
                        "Cancelar reserva",
                        lambda item=reservation: self.cancel_reservation(item),
                        light=True,
                        height=48,
                    )
                )
            elif reservation["status"] == INSIDE:
                if reservation.get("payment_status") == "paid":
                    card.height = dp(155)
                    card.add_widget(
                        txt(
                            f"Pago confirmado · ${reservation['payment_amount']:.2f}",
                            10,
                            C.GREEN,
                            True,
                            height=24,
                            halign="center",
                        )
                    )
                    card.add_widget(
                        txt(
                            f"Método: {reservation.get('payment_method', '—')}",
                            9.5,
                            C.MUTED,
                            height=18,
                            halign="center",
                        )
                    )
                    card.add_widget(
                        txt(
                            "El operador debe confirmar tu salida.",
                            9.5,
                            C.MUTED,
                            height=18,
                            halign="center",
                        )
                    )
                elif reservation.get("payment_status") == "pending_confirmation":
                    card.height = dp(155)
                    card.add_widget(
                        txt(
                            (
                                f"{reservation.get('payment_method', 'Pago')} "
                                f"reportado · ${reservation['payment_amount']:.2f}"
                            ),
                            10,
                            C.AMBER,
                            True,
                            height=24,
                            halign="center",
                        )
                    )
                    card.add_widget(
                        txt(
                            "El operador confirmará la recepción del pago.",
                            9.5,
                            C.MUTED,
                            height=18,
                            halign="center",
                        )
                    )
                else:
                    card.height = dp(155)
                    card.add_widget(
                        primary_button(
                            "Elegir método de pago",
                            lambda item=reservation: show_payment_options(
                                item,
                                lambda amount, method, item=item: app.record_payment_request(
                                    item,
                                    amount,
                                    method,
                                ),
                            ),
                            height=48,
                        )
                    )
            self.reservation_list.add_widget(card)

    def cancel_reservation(self, reservation):
        app = MDApp.get_running_app()
        if reservation["status"] != RESERVED:
            app.toast("Solo se pueden cancelar reservas confirmadas.", error=True)
            return
        parking = next(
            (
                item
                for item in app.parkings
                if item["name"] == reservation["parking"]
            ),
            None,
        )
        if not parking:
            app.toast("No se encontró el parqueadero de esta reserva.", error=True)
            return

        reservation["status"] = CANCELLED
        reservation["spot_id"] = ""
        parking["available"] = min(parking["capacity"], parking["available"] + 1)
        app.save_data()
        app.refresh_results()
        app.refresh_operator_views()
        app.refresh_driver_views()
        app.toast(f"Reserva {reservation['id']} cancelada.", success=True)


class VehiclesScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        header = context_header(
            "Mis vehículos",
            "Elige cuál usarás en tu próxima reserva.",
            access=False,
        )
        scroll, body = scroll_content((20, 0, 20, 16), 10)
        self.add_vehicle_button = primary_button(
            "Agregar vehículo",
            self.open_vehicle_form,
            height=48,
        )
        body.add_widget(self.add_vehicle_button)
        self.vehicle_list = auto_column(spacing=10)
        body.add_widget(self.vehicle_list)
        self.shell(header, scroll)

    def on_pre_enter(self, *_):
        self.refresh_vehicles()

    def refresh_vehicles(self):
        app = MDApp.get_running_app()
        self.vehicle_list.clear_widgets()
        if not app.current_email:
            self.add_vehicle_button.label.text = "Iniciar sesión"
            self.vehicle_list.add_widget(
                empty_state(
                    "Inicia sesión",
                    "Accede para consultar y administrar tus vehículos.",
                    "account-lock-outline",
                    "Iniciar sesión",
                    lambda: self.go("login"),
                )
            )
            return

        self.add_vehicle_button.label.text = "Agregar vehículo"
        vehicles = [
            vehicle
            for vehicle in app.vehicles
            if vehicle["owner_email"] == app.current_email
        ]
        if not vehicles:
            self.vehicle_list.add_widget(
                empty_state(
                    "Aún no tienes vehículos",
                    "Registra uno para agilizar tus próximas reservas.",
                    "car-outline",
                )
            )
        for vehicle in vehicles:
            card = Surface(
                orientation="vertical",
                spacing=dp(6),
                padding=dp(12),
                bg_color=C.WHITE,
                radius=dp(14),
                size_hint_y=None,
                height=dp(152 if vehicle.get("is_default") else 188),
            )
            heading = row(height=24, spacing=8)
            heading.add_widget(txt(vehicle["plate"], 13, C.NAVY, True))
            if vehicle.get("is_default"):
                heading.add_widget(pill("PRINCIPAL", green=True))
            card.add_widget(heading)
            card.add_widget(
                txt(
                    f"{vehicle['make']} {vehicle['model']} · {vehicle['color']}",
                    10,
                    C.MUTED,
                    height=19,
                )
            )
            actions = row(height=48, spacing=8)
            actions.add_widget(
                primary_button(
                    "Editar",
                    lambda item=vehicle: self.edit_vehicle(item),
                    light=True,
                    height=48,
                )
            )
            actions.add_widget(
                primary_button(
                    "Eliminar",
                    lambda item=vehicle: self.delete_vehicle(item),
                    light=True,
                    height=48,
                )
            )
            card.add_widget(actions)
            if not vehicle.get("is_default"):
                card.add_widget(
                    primary_button(
                        "Usar para reservas",
                        lambda item=vehicle: self.set_default_vehicle(item),
                        light=True,
                        height=48,
                    )
                )
            self.vehicle_list.add_widget(card)

    def open_vehicle_form(self):
        app = MDApp.get_running_app()
        if not app.current_email:
            app.toast("Inicia sesión para agregar un vehículo.", error=True)
            self.go("login")
            return
        app.editing_vehicle = None
        self.go("vehicle_form")

    def edit_vehicle(self, vehicle):
        app = MDApp.get_running_app()
        app.editing_vehicle = vehicle
        self.go("vehicle_form")

    def delete_vehicle(self, vehicle):
        app = MDApp.get_running_app()
        if any(
            reservation["vehicle_id"] == vehicle["id"]
            and reservation["status"] in (RESERVED, INSIDE)
            for reservation in app.operator_reservations
        ):
            app.toast(
                "No puedes eliminar un vehículo con una reserva activa.",
                error=True,
            )
            return

        def remove():
            app.vehicles.remove(vehicle)
            if vehicle.get("is_default"):
                replacement = next(
                    (
                        item
                        for item in app.vehicles
                        if item["owner_email"] == app.current_email
                    ),
                    None,
                )
                if replacement:
                    replacement["is_default"] = True
            app.save_data()
            app.refresh_driver_views()
            app.toast("Vehículo eliminado.", success=True)

        confirm_action(
            "Eliminar vehículo",
            f"Se eliminará {vehicle['plate']}. Las reservas anteriores se conservan.",
            remove,
        )

    def set_default_vehicle(self, selected):
        app = MDApp.get_running_app()
        for vehicle in app.vehicles:
            if vehicle["owner_email"] == app.current_email:
                vehicle["is_default"] = vehicle["id"] == selected["id"]
        app.save_data()
        self.refresh_vehicles()
        app.toast(f"{selected['plate']} será usado en tus próximas reservas.", success=True)


class ProfileScreen(DriverShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        header = context_header(
            "Mi perfil",
            "Tu información y vehículos registrados.",
            access=False,
        )
        scroll, body = scroll_content((20, 0, 20, 16), 10)
        profile_card = Surface(
            orientation="vertical",
            spacing=dp(5),
            padding=dp(14),
            bg_color=C.WHITE,
            radius=dp(15),
            size_hint_y=None,
            height=dp(112),
        )
        self.name_label = txt("", 15, C.NAVY, True, height=25)
        self.email_label = txt("", 10, C.MUTED, height=20)
        self.phone_label = txt("", 10, C.MUTED, height=20)
        profile_card.add_widget(self.name_label)
        profile_card.add_widget(self.email_label)
        profile_card.add_widget(self.phone_label)
        body.add_widget(profile_card)

        vehicle_heading = row(height=30, spacing=8)
        vehicle_heading.add_widget(txt("Mis vehículos", 14, C.NAVY, True))
        vehicle_heading.add_widget(Widget())
        body.add_widget(vehicle_heading)
        self.vehicle_list = auto_column(spacing=7)
        body.add_widget(self.vehicle_list)
        body.add_widget(
            primary_button(
                "Administrar vehículos",
                lambda: self.go("vehicles"),
                light=True,
                height=48,
            )
        )

        body.add_widget(txt("Seguridad", 14, C.NAVY, True, height=25))
        body.add_widget(
            txt(
                "Para cambiar tu contraseña, confirma la actual y escribe una nueva.",
                10,
                C.MUTED,
                height=30,
            )
        )
        self.current_password_field = input_field(
            "Contraseña actual",
            "",
            "lock-outline",
            password=True,
        )
        self.new_password_field = input_field(
            "Nueva contraseña",
            "",
            "lock-reset",
            password=True,
        )
        self.confirm_password_field = input_field(
            "Confirmar nueva contraseña",
            "",
            "lock-check-outline",
            password=True,
        )
        for field in (
            self.current_password_field,
            self.new_password_field,
            self.confirm_password_field,
        ):
            body.add_widget(field)
        body.add_widget(
            primary_button(
                "Cambiar contraseña",
                self.change_password,
                height=48,
            )
        )
        self.shell(header, scroll)

    def on_pre_enter(self, *_):
        self.refresh_profile()

    def refresh_profile(self):
        app = MDApp.get_running_app()
        email = app.current_email
        account = app.demo_accounts.get(email, {})
        self.name_label.text = account.get("name", "Inicia sesión para ver tu perfil")
        self.email_label.text = email or "No hay una sesión activa"
        self.phone_label.text = account.get("phone", "Teléfono no registrado")
        self.vehicle_list.clear_widgets()
        vehicles = [
            vehicle for vehicle in app.vehicles if vehicle["owner_email"] == email
        ]
        if not email:
            self.vehicle_list.add_widget(
                empty_state(
                    "Inicia sesión",
                    "Accede para consultar la información de tus vehículos.",
                    "account-lock-outline",
                    "Iniciar sesión",
                    lambda: self.go("login"),
                )
            )
        elif not vehicles:
            self.vehicle_list.add_widget(
                empty_state(
                    "Aún no tienes vehículos",
                    "Agrega un vehículo para tenerlo listo al reservar.",
                    "car-outline",
                )
            )
        for vehicle in vehicles:
            item = Surface(
                orientation="horizontal",
                spacing=dp(8),
                padding=(dp(12), dp(6)),
                bg_color=C.WHITE,
                border_color=C.BORDER,
                radius=dp(12),
                size_hint_y=None,
                height=dp(54),
            )
            item.add_widget(icon("car-outline", C.BLUE, 20))
            details = column(spacing=0)
            details.add_widget(
                txt(
                    f"{vehicle['plate']} · {vehicle['make']} {vehicle['model']}",
                    10,
                    C.NAVY,
                    True,
                    height=21,
                )
            )
            details.add_widget(
                txt(
                    f"{vehicle['color']}"
                    + (" · Principal" if vehicle.get("is_default") else ""),
                    9,
                    C.MUTED,
                    height=18,
                )
            )
            item.add_widget(details)
            self.vehicle_list.add_widget(item)
        for field in (
            self.current_password_field,
            self.new_password_field,
            self.confirm_password_field,
        ):
            field.field.text = ""

    def change_password(self):
        app = MDApp.get_running_app()
        account = app.demo_accounts.get(app.current_email)
        current_password = self.current_password_field.field.text
        new_password = self.new_password_field.field.text
        confirmation = self.confirm_password_field.field.text
        if not account:
            app.toast("Inicia sesión para cambiar tu contraseña.", error=True)
            return
        if not current_password or not new_password or not confirmation:
            app.toast("Completa los tres campos de contraseña.", error=True)
            return
        try:
            credentials = hash_password_change(
                account,
                current_password,
                new_password,
                confirmation,
            )
        except ValueError as error:
            app.toast(str(error), error=True)
            return
        account.update(credentials)
        app.save_data()
        for field in (
            self.current_password_field,
            self.new_password_field,
            self.confirm_password_field,
        ):
            field.field.text = ""
        app.toast("Contraseña actualizada correctamente.", success=True)


class VehicleFormScreen(DriverShell):
    def on_pre_enter(self, *_):
        self.clear_widgets()
        self.build_form()

    def build_form(self):
        app = MDApp.get_running_app()
        vehicle = app.editing_vehicle
        header = context_header(
            "Editar vehículo" if vehicle else "Agregar vehículo",
            "Registra los datos para reservar con tu placa.",
            access=False,
            back=lambda: self.go("vehicles", "right"),
        )
        root = column(spacing=0)
        root.add_widget(header)
        scroll, body = scroll_content((20, 0, 20, 16), 8)
        self.plate_field = input_field(
            "Placa",
            vehicle["plate"] if vehicle else "",
            "card-text-outline",
        )
        self.plate_field.field.hint_text = "ABC-1234"
        self.plate_field.field.input_type = "text"
        self.make_field = input_field(
            "Marca",
            vehicle["make"] if vehicle else "",
            "car-outline",
        )
        self.make_field.field.hint_text = "Marca"
        self.model_field = input_field(
            "Modelo",
            vehicle["model"] if vehicle else "",
            "car-info",
        )
        self.model_field.field.hint_text = "Modelo"
        self.color_field = input_field(
            "Color",
            vehicle["color"] if vehicle else "",
            "palette-outline",
        )
        self.validation_fields = (
            self.plate_field,
            self.make_field,
            self.model_field,
        )
        for field in self.validation_fields:
            bind_field_error_clear(field)
        self.color_field.field.hint_text = "Color"
        for field in (
            self.plate_field,
            self.make_field,
            self.model_field,
            self.color_field,
        ):
            body.add_widget(field)
        root.add_widget(scroll)
        actions = column(spacing=4, padding=(20, 8, 20, 10), height=70)
        actions.add_widget(
            primary_button(
                "Guardar cambios" if vehicle else "Guardar vehículo",
                self.save_vehicle,
                height=48,
            )
        )
        root.add_widget(actions)
        root.add_widget(bottom_nav(self))
        self.add_widget(root)

    def save_vehicle(self):
        app = MDApp.get_running_app()
        if not app.current_email:
            app.toast("Inicia sesión para agregar un vehículo.", error=True)
            self.go("login")
            return

        for field in self.validation_fields:
            set_field_error(field)
        plate = re.sub(r"\s+", "", self.plate_field.field.text).upper()
        if "-" not in plate and len(plate) == 7:
            plate = f"{plate[:3]}-{plate[3:]}"
        make = self.make_field.field.text.strip()
        model = self.model_field.field.text.strip()
        color = self.color_field.field.text.strip() or "No especificado"
        if not re.fullmatch(r"[A-Z]{3}-?[0-9]{4}", plate):
            set_field_error(
                self.plate_field,
                "Usa el formato ABC-1234.",
            )
            app.toast(
                "Escribe una placa válida, por ejemplo ABC-1234.",
                error=True,
            )
            return
        if not make:
            set_field_error(self.make_field, "Escribe la marca del vehículo.")
            app.toast("Completa la marca del vehículo.", error=True)
            return
        if not model:
            set_field_error(self.model_field, "Escribe el modelo del vehículo.")
            app.toast("Completa el modelo del vehículo.", error=True)
            return
        vehicle = app.editing_vehicle
        if any(
            item is not vehicle and item["plate"] == plate
            for item in app.vehicles
        ):
            set_field_error(self.plate_field, "Esta placa ya está registrada.")
            app.toast(
                "Ya existe un vehículo registrado con esa placa.",
                error=True,
            )
            return

        if (
            vehicle
            and vehicle["plate"] != plate
            and any(
                reservation["vehicle_id"] == vehicle["id"]
                and reservation["status"] in (RESERVED, INSIDE)
                for reservation in app.operator_reservations
            )
        ):
            set_field_error(
                self.plate_field,
                "No cambies la placa mientras haya una reserva activa.",
            )
            app.toast(
                "No cambies la placa mientras el vehículo tenga una reserva activa.",
                error=True,
            )
            return

        owned_vehicles = [
            item
            for item in app.vehicles
            if item["owner_email"] == app.current_email and item is not vehicle
        ]
        if vehicle:
            vehicle.update(
                {"plate": plate, "make": make, "model": model, "color": color}
            )
        else:
            is_default = not owned_vehicles
            if is_default:
                for item in owned_vehicles:
                    item["is_default"] = False
            vehicle = {
                "id": f"V-{app.next_vehicle_number:03d}",
                "owner_email": app.current_email,
                "plate": plate,
                "make": make,
                "model": model,
                "color": color,
                "is_default": is_default,
            }
            app.next_vehicle_number += 1
            app.vehicles.append(vehicle)
        app.editing_vehicle = None
        app.save_data()
        app.refresh_driver_views()
        self.go("vehicles")
        app.toast(f"Vehículo {plate} guardado.", success=True)
