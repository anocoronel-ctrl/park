import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from kivy.uix.widget import Widget
from main import ParkquitoApp
from parkquito.pagos import show_payment_options


class PaymentFlowTests(unittest.TestCase):
    def setUp(self):
        self.reservation = {
            "id": "R-001",
            "status": "inside",
            "parking": "Iñaquito Plaza",
            "plate": "PBA-2401",
            "driver_email": "driver@example.test",
        }
        self.app = SimpleNamespace(
            current_email="operator@example.test",
            demo_accounts={
                "operator@example.test": {"parking_name": "Iñaquito Plaza"}
            },
            operator_parking_name="Iñaquito Plaza",
            payments=[],
            notifications=[],
            save_data=Mock(),
            refresh_operator_views=Mock(),
            refresh_driver_views=Mock(),
            toast=Mock(),
        )

    def test_payment_request_stays_pending_until_operator_confirms_receipt(self):
        ParkquitoApp.record_payment_request(
            self.app,
            self.reservation,
            5.0,
            "Transferencia",
        )

        self.assertEqual(
            self.reservation["payment_status"],
            "pending_confirmation",
        )
        self.assertEqual(self.app.payments[0]["method"], "Transferencia")
        self.assertEqual(self.app.payments[0]["status"], "pending_confirmation")
        self.assertEqual(self.app.notifications[0]["type"], "payment_pending")

        ParkquitoApp.confirm_payment_received(self.app, self.reservation)

        self.assertEqual(self.reservation["payment_status"], "paid")
        self.assertEqual(self.app.payments[0]["status"], "paid")
        self.assertIn("paid_at", self.app.payments[0])
        self.assertTrue(self.app.notifications[0]["read"])

    def test_unknown_payment_method_is_rejected(self):
        ParkquitoApp.record_payment_request(
            self.app,
            self.reservation,
            5.0,
            "Tarjeta",
        )

        self.assertEqual(self.app.payments, [])
        self.assertNotIn("payment_status", self.reservation)
        self.app.save_data.assert_not_called()
        self.app.toast.assert_called_once()

    def test_operator_cannot_confirm_payment_for_another_parking(self):
        ParkquitoApp.record_payment_request(
            self.app,
            self.reservation,
            5.0,
            "Efectivo",
        )
        self.app.demo_accounts["operator@example.test"]["parking_name"] = (
            "Parqueadero Carolina"
        )

        ParkquitoApp.confirm_payment_received(self.app, self.reservation)

        self.assertEqual(
            self.reservation["payment_status"],
            "pending_confirmation",
        )
        self.assertEqual(self.app.payments[0]["status"], "pending_confirmation")


class PaymentOptionsTests(unittest.TestCase):
    def test_method_must_be_selected_before_payment_request_is_enabled(self):
        callback = Mock()
        with (
            patch("parkquito.common.icon", side_effect=lambda *_: Widget()),
            patch("parkquito.pagos.Popup.open"),
            patch("parkquito.pagos.Popup.dismiss"),
        ):
            popup = show_payment_options(
                {
                    "price": 2.5,
                    "entry_time": "",
                    "plate": "PBA-2401",
                    "parking": "Iñaquito Plaza",
                },
                callback,
            )
            controls = {
                widget.label.text: widget
                for widget in popup.content.walk()
                if hasattr(widget, "label")
            }

            confirm_button = controls["Solicitar confirmación"]
            self.assertTrue(confirm_button.disabled)
            controls["Transferencia"].dispatch("on_release")
            self.assertFalse(confirm_button.disabled)
            confirm_button.dispatch("on_release")

        callback.assert_called_once_with(2.5, "Transferencia")


if __name__ == "__main__":
    unittest.main()
