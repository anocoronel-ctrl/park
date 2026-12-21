import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call

from main import ParkquitoApp
from parkquito.access import account_destination


class SessionTests(unittest.TestCase):
    def test_accounts_open_their_assigned_workspace_without_role_selection(self):
        self.assertEqual(
            account_destination({"default_role": "Conductor"}),
            "home",
        )
        self.assertEqual(
            account_destination({"default_role": "Administrador"}),
            "admin",
        )
        self.assertEqual(
            account_destination({"roles": ["Operador"]}),
            "operator",
        )

    def test_logout_clears_active_user_and_returns_to_login(self):
        screen = SimpleNamespace(go=Mock())
        app = SimpleNamespace(
            current_user="Sofía Martínez",
            current_email="sofia@example.test",
            remembered_email="sofia@example.test",
            root=SimpleNamespace(current_screen=screen),
            toast=Mock(),
        )

        ParkquitoApp.logout(app)

        self.assertEqual(app.current_user, "")
        self.assertEqual(app.current_email, "")
        self.assertEqual(app.remembered_email, "sofia@example.test")
        self.assertEqual(screen.go.call_args, call("login", "right"))
        app.toast.assert_called_once_with(
            "Sesión cerrada correctamente.",
            success=True,
        )


if __name__ == "__main__":
    unittest.main()
