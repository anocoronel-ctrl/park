import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.screenmanager import ScreenManager

from main import ParkquitoApp
from parkquito.common import C, ParkScreen, is_compact


class ResponsiveThemeTests(unittest.TestCase):
    def test_breakpoint_is_600dp(self):
        self.assertTrue(is_compact(dp(599)))
        self.assertFalse(is_compact(dp(600)))

    def test_responsive_content_uses_screen_local_coordinates(self):
        screen = ParkScreen()
        content = BoxLayout()
        screen.add_widget(content)
        screen.x = dp(300)

        screen.size = (dp(400), dp(700))
        screen._update_responsive_layout()
        self.assertEqual(content.x, 0)
        self.assertEqual(content.size, screen.size)

        screen.size = (dp(1200), dp(700))
        screen._update_responsive_layout()
        self.assertEqual(content.height, screen.height)
        self.assertEqual(content.width, dp(920))
        self.assertEqual(content.x, (screen.width - content.width) / 2)

    def test_theme_change_keeps_screens_forms_and_scroll(self):
        original_theme = C._dark_mode
        manager = ScreenManager()
        screen = ParkScreen(name="form")
        layout = BoxLayout(orientation="vertical")
        label = Label(text="Formulario", color=C.NAVY)
        field = TextInput(text="dato conservado")
        scroll = ScrollView()
        scroll.scroll_y = 0.4
        layout.add_widget(label)
        layout.add_widget(field)
        layout.add_widget(scroll)
        screen.add_widget(layout)
        manager.add_widget(screen)
        inactive_screen = ParkScreen(name="inactive")
        inactive_label = Label(text="Otra pantalla", color=C.NAVY)
        inactive_screen.add_widget(inactive_label)
        manager.add_widget(inactive_screen)
        app = SimpleNamespace(
            dark_mode=original_theme,
            root=manager,
            theme_cls=SimpleNamespace(
                theme_style="Dark" if original_theme else "Light"
            ),
            _toast_banner=None,
            save_data=Mock(),
        )

        try:
            ParkquitoApp.set_dark_mode(app, True)

            self.assertIs(manager.get_screen("form"), screen)
            self.assertEqual(manager.current, "form")
            self.assertEqual(field.text, "dato conservado")
            self.assertEqual(scroll.scroll_y, 0.4)
            self.assertEqual(tuple(label.color), C.NAVY)
            self.assertEqual(tuple(inactive_screen.bg_color), C.BG)
            self.assertEqual(tuple(inactive_label.color), C.NAVY)
            self.assertEqual(app.theme_cls.theme_style, "Dark")
            ParkquitoApp.set_dark_mode(app, False)
            self.assertEqual(tuple(label.color), C.NAVY)
            self.assertEqual(tuple(inactive_screen.bg_color), C.BG)
            self.assertEqual(tuple(inactive_label.color), C.NAVY)
            self.assertEqual(field.text, "dato conservado")
            self.assertEqual(scroll.scroll_y, 0.4)
            self.assertEqual(app.save_data.call_count, 2)
        finally:
            if app.dark_mode != original_theme:
                ParkquitoApp.set_dark_mode(app, original_theme)


if __name__ == "__main__":
    unittest.main()
