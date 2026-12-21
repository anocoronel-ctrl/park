import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.label import Label
from kivy.uix.screenmanager import FadeTransition, ScreenManager, SlideTransition
from kivy.uix.widget import Widget

from parkquito.common import (
    C,
    NAVIGATION_FADE_DURATION,
    NAVIGATION_SLIDE_DURATION,
    ParkScreen,
    ToastBanner,
)
from parkquito.driver import (
    HomeHero,
    active_filters_bar,
    availability_badge,
    clear_driver_filters,
    parking_card,
    status_banner,
)


class NavigationMotionTests(unittest.TestCase):
    def test_role_tabs_fade_and_ignore_duplicate_navigation(self):
        manager = ScreenManager()
        home = ParkScreen(name="home")
        reservations = ParkScreen(name="reservations")
        detail = ParkScreen(name="detail")
        for screen in (home, reservations, detail):
            manager.add_widget(screen)

        with patch(
            "parkquito.common.MDApp.get_running_app",
            return_value=SimpleNamespace(root=manager),
        ):
            home.go("reservations")
            self.assertIsInstance(manager.transition, FadeTransition)
            self.assertEqual(
                manager.transition.duration,
                NAVIGATION_FADE_DURATION,
            )
            self.assertTrue(manager.disabled)

            reservations.go("detail")
            self.assertEqual(manager.current, "reservations")

    def test_hierarchical_navigation_slides_in_requested_direction(self):
        manager = ScreenManager()
        form = ParkScreen(name="vehicle_form")
        vehicles = ParkScreen(name="vehicles")
        manager.add_widget(form)
        manager.add_widget(vehicles)

        with patch(
            "parkquito.common.MDApp.get_running_app",
            return_value=SimpleNamespace(root=manager),
        ):
            form.go("vehicles", "right")

        self.assertIsInstance(manager.transition, SlideTransition)
        self.assertEqual(manager.transition.direction, "right")
        self.assertEqual(
            manager.transition.duration,
            NAVIGATION_SLIDE_DURATION,
        )

    def test_toast_respects_window_edges_and_uses_status_icon(self):
        def fake_icon(name, *_args):
            widget = Widget()
            widget.icon = name
            return widget

        with patch("parkquito.common.icon", side_effect=fake_icon):
            banner = ToastBanner("Guardado", success=True)
        self.assertGreaterEqual(banner.x, dp(16))
        self.assertLessEqual(banner.right, Window.width - dp(16))
        self.assertEqual(banner._title_label.text, "Operación completada")
        self.assertEqual(banner._icon.icon, "check-circle")


class DriverUxTests(unittest.TestCase):
    def test_parking_card_has_location_rate_cover_and_semantic_stock(self):
        card = parking_card(
            "Iñaquito Plaza",
            "Av. Amazonas",
            2,
            2.5,
            "350 m",
            sector="Iñaquito",
            covered=False,
        )
        text = " ".join(
            widget.text for widget in card.walk() if isinstance(widget, Label)
        )

        self.assertIn("Iñaquito · 350 m", text)
        self.assertIn("Últimos 2", text)
        self.assertIn("$2.50 / h", text)
        self.assertIn("A cielo abierto", text)
        self.assertEqual(tuple(availability_badge(0).bg_color), C.RED_BG)

    def test_active_filters_can_be_cleared_in_one_action(self):
        app = SimpleNamespace(
            search_query="Iñaquito",
            max_price=2.5,
            only_covered=True,
        )
        clear = Mock()
        with patch("parkquito.driver.MDApp.get_running_app", return_value=app):
            bar = active_filters_bar(clear)

        self.assertGreater(bar.height, 0)
        self.assertIn("Iñaquito", bar.summary.text)
        self.assertIn("$2.50", bar.summary.text)
        self.assertIn("Techados", bar.summary.text)
        self.assertFalse(bar.clear_button.disabled)

        app.search_query = ""
        app.max_price = 5
        app.only_covered = False
        bar.refresh()
        self.assertEqual(bar.height, 0)
        self.assertTrue(bar.clear_button.disabled)

    def test_clear_filters_resets_shared_driver_state_and_inputs(self):
        screens = {
            name: SimpleNamespace(search_field=SimpleNamespace(text="Quito"))
            for name in ("home", "nearby", "driver_map")
        }
        screens["filters"] = SimpleNamespace(
            price_slider=SimpleNamespace(value=2),
            covered_switch=SimpleNamespace(active=True),
        )
        app = SimpleNamespace(
            search_query="Quito",
            max_price=2,
            only_covered=True,
            root=SimpleNamespace(get_screen=screens.__getitem__),
            refresh_results=Mock(),
        )

        with patch("parkquito.driver.MDApp.get_running_app", return_value=app):
            clear_driver_filters()

        self.assertEqual(app.search_query, "")
        self.assertEqual(app.max_price, 5.0)
        self.assertFalse(app.only_covered)
        self.assertTrue(
            all(
                not screen.search_field.text
                for screen in list(screens.values())[:3]
            )
        )
        self.assertEqual(screens["filters"].price_slider.value, 5)
        self.assertFalse(screens["filters"].covered_switch.active)
        app.refresh_results.assert_called_once_with()

    def test_map_status_banner_uses_current_theme_tokens(self):
        original_theme = C._dark_mode
        C.set_dark_mode(True)
        try:
            with patch(
                "parkquito.driver.icon",
                side_effect=lambda name, *_args: _icon_stub(name),
            ):
                banner = status_banner("GPS no disponible", "error")

            self.assertEqual(tuple(banner.bg_color), C.RED_BG)
            self.assertEqual(banner.status_icon.icon, "map-marker-alert")
            banner.set_status("Buscando ubicación", "loading")
            self.assertEqual(tuple(banner.bg_color), C.LIGHT)
            self.assertEqual(banner.status_icon.icon, "crosshairs-gps")
        finally:
            C.set_dark_mode(original_theme)


class HomeHeroTests(unittest.TestCase):
    def test_carousel_controls_update_image_caption_and_counter(self):
        with patch("parkquito.driver.icon", side_effect=lambda *_: Widget()):
            hero = HomeHero()

        with patch("kivy.animation.Animation.start"):
            hero.advance(direction=1)

        self.assertEqual(hero.image_index, 1)
        self.assertEqual(hero.photo.source, hero.sources[1])
        self.assertEqual(hero.caption_eyebrow.text, hero.slides[1][0])
        self.assertEqual(hero.caption_title.text, hero.slides[1][1])
        self.assertEqual(hero.counter_label.text, "02 / 02")

        with patch("kivy.animation.Animation.start"):
            hero.advance(direction=1)

        self.assertEqual(hero.image_index, 0)
        self.assertEqual(hero.photo.source, hero.sources[0])
        self.assertEqual(hero.counter_label.text, "01 / 02")

    def test_clock_event_argument_does_not_become_slide_direction(self):
        with patch("parkquito.driver.icon", side_effect=lambda *_: Widget()):
            hero = HomeHero()

        with patch("kivy.animation.Animation.start"):
            hero.advance(0.5)

        self.assertEqual(hero.image_index, 1)
        self.assertEqual(hero.photo.source, hero.sources[1])


def _icon_stub(name):
    widget = Widget()
    widget.icon = name
    return widget


if __name__ == "__main__":
    unittest.main()
