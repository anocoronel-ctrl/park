import json
import tempfile
import unittest
from pathlib import Path

from parkquito.storage import (
    hash_password,
    hash_password_change,
    load_state,
    save_state,
    sqlite_load_state,
    sqlite_save_state,
    verify_password,
)
from parkquito.pagos import calculate_payment


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary_directory.name) / "parkquito.json"
        self.defaults = {
            "parkings": [{"name": "Centro"}],
            "operator_reservations": [],
            "vehicles": [],
            "demo_accounts": {},
            "operator_parking_name": "Centro",
            "parking_catalog_version": 0,
            "dark_mode": False,
        }

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_missing_state_returns_independent_defaults(self):
        loaded = load_state(self.path, self.defaults)
        loaded["parkings"].clear()
        self.assertEqual(self.defaults["parkings"], [{"name": "Centro"}])

    def test_saved_records_survive_reload(self):
        expected = {
            **self.defaults,
            "parkings": [{"name": "Nuevo", "active": True}],
            "vehicles": [{"id": "V-003"}],
        }
        save_state(self.path, expected)
        self.assertEqual(load_state(self.path, self.defaults), expected)

    def test_legacy_state_without_theme_uses_light_default(self):
        legacy_state = {
            key: value for key, value in self.defaults.items() if key != "dark_mode"
        }
        save_state(self.path, legacy_state)
        self.assertFalse(load_state(self.path, self.defaults)["dark_mode"])

    def test_invalid_state_is_not_silently_replaced(self):
        self.path.write_text(json.dumps({"_version": 1, "parkings": []}), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_state(self.path, self.defaults)

    def test_password_is_verified_without_storing_plaintext(self):
        account = hash_password("Parking2026")
        self.assertNotIn("password", account)
        self.assertTrue(verify_password("Parking2026", account))
        self.assertFalse(verify_password("incorrecta", account))

    def test_password_change_requires_current_and_matching_strong_password(self):
        account = hash_password("Parking2026")
        updated_credentials = hash_password_change(
            account,
            "Parking2026",
            "NuevoParking2027",
            "NuevoParking2027",
        )
        updated_account = {**account, **updated_credentials}
        self.assertTrue(verify_password("NuevoParking2027", updated_account))
        self.assertFalse(verify_password("Parking2026", updated_account))
        with self.assertRaises(ValueError):
            hash_password_change(
                account,
                "incorrecta",
                "NuevoParking2027",
                "NuevoParking2027",
            )
        with self.assertRaises(ValueError):
            hash_password_change(
                account,
                "Parking2026",
                "weak",
                "weak",
            )

    def test_sqlite_state_survives_reload(self):
        db_path = Path(self.temporary_directory.name) / "parkquito.db"
        expected = {
            **self.defaults,
            "payments": [{"id": "P-0001", "status": "paid"}],
            "notifications": [{"id": "N-0001", "read": False}],
            "dark_mode": True,
        }
        sqlite_save_state(db_path, expected)
        self.assertEqual(sqlite_load_state(db_path, expected), expected)

    def test_simulated_payment_has_one_hour_minimum(self):
        reservation = {"price": 2.5, "entry_time": ""}
        self.assertEqual(calculate_payment(reservation), 2.5)


if __name__ == "__main__":
    unittest.main()
