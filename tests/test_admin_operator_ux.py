import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from kivy.metrics import dp
from kivy.uix.widget import Widget

from parkquito.administrator import AdminUserFormScreen, _status_filter_row
from parkquito.common import (
    C,
    ParkScreen,
    bind_field_error_clear,
    input_field,
    set_field_error,
)
from parkquito.operator_role import OperatorAccessScreen, assigned_parking


class FormFeedbackTests(unittest.TestCase):
    def test_field_error_is_visible_and_clears_after_edit(self):
        with patch("parkquito.common.icon", return_value=Widget()):
            field = input_field("Correo", "", "email-outline")
        bind_field_error_clear(field)

        set_field_error(field, "Escribe un correo válido.")

        self.assertEqual(field.error_label.text, "Escribe un correo válido.")
        self.assertEqual(field.error_label.opacity, 1)
        self.assertEqual(field.height, dp(94))

        field.field.text = "persona@example.com"

        self.assertEqual(field.error_label.text, "")
        self.assertEqual(field.error_label.opacity, 0)
        self.assertEqual(field.height, dp(72))

    def test_selected_status_filter_keeps_contrast_after_theme_switch(self):
        original_theme = C._dark_mode
        C.set_dark_mode(False)
        try:
            screen = ParkScreen()
            owner = SimpleNamespace(status_filter="all", set_status_filter=Mock())
            screen.add_widget(
                _status_filter_row(
                    owner,
                    (("Todos", "all"), ("Activos", "active")),
                )
            )
            selected = owner.status_filter_buttons["all"]

            C.apply_theme(screen, True, False)
            self.assertEqual(tuple(selected.bg_color), C.BLUE)
            self.assertEqual(tuple(selected.label.color), C.ON_PRIMARY)
            C.apply_theme(screen, False, True)
            self.assertEqual(tuple(selected.bg_color), C.BLUE)
            self.assertEqual(tuple(selected.label.color), C.ON_PRIMARY)
        finally:
            C.set_dark_mode(original_theme)


class OperatorConfirmationTests(unittest.TestCase):
    def test_entry_requires_explicit_confirmation(self):
        screen = SimpleNamespace(register_entry=Mock())
        reservation = {"plate": "PBA-2401"}

        with patch("parkquito.operator_role.confirm_action") as confirm:
            OperatorAccessScreen.confirm_entry(screen, reservation)

        self.assertEqual(confirm.call_args.args[0], "Confirmar entrada")
        self.assertEqual(confirm.call_args.kwargs["confirm_label"], "Registrar entrada")
        screen.register_entry.assert_not_called()
        confirm.call_args.args[2]()
        screen.register_entry.assert_called_once_with(reservation)

    def test_exit_confirmation_mentions_paid_amount_before_authorizing(self):
        screen = SimpleNamespace(register_exit=Mock())
        reservation = {"plate": "PBA-2401", "payment_amount": 2.5}

        with patch("parkquito.operator_role.confirm_action") as confirm:
            OperatorAccessScreen.confirm_exit(screen, reservation)

        self.assertIn("$2.50", confirm.call_args.args[1])
        self.assertEqual(confirm.call_args.kwargs["confirm_label"], "Autorizar salida")
        screen.register_exit.assert_not_called()
        confirm.call_args.args[2]()
        screen.register_exit.assert_called_once_with(reservation)


class OperatorAssignmentTests(unittest.TestCase):
    def test_operator_uses_its_assigned_parking_before_the_legacy_default(self):
        app = SimpleNamespace(
            current_email="operator@example.test",
            demo_accounts={
                "operator@example.test": {"parking_name": "Parqueadero Carolina"}
            },
            operator_parking_name="Iñaquito Plaza",
            parkings=[
                {"name": "Iñaquito Plaza"},
                {"name": "Parqueadero Carolina"},
            ],
        )

        self.assertEqual(
            assigned_parking(app),
            {"name": "Parqueadero Carolina"},
        )

    def test_operator_picker_includes_newly_added_parkings(self):
        existing = {"name": "Iñaquito Plaza", "active": True}
        added = {"name": "Parqueadero Bicentenario", "active": True}
        app = SimpleNamespace(parkings=[existing, added], toast=Mock())
        screen = SimpleNamespace(
            operator_parking_name=existing["name"],
            select_operator_parking=Mock(),
        )

        with (
            patch("parkquito.administrator.MDApp.get_running_app", return_value=app),
            patch("parkquito.administrator.Popup") as popup_class,
        ):
            AdminUserFormScreen.choose_operator_parking(screen)
            popup = popup_class.return_value
            buttons = {
                widget.label.text: widget
                for widget in popup.content.walk()
                if hasattr(widget, "label")
            }

            self.assertIn("Parqueadero Bicentenario", buttons)
            buttons["Parqueadero Bicentenario"].dispatch("on_release")

        screen.select_operator_parking.assert_called_once_with(added, popup)


if __name__ == "__main__":
    unittest.main()
