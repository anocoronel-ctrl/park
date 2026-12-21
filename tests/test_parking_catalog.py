import unittest

from main import ParkquitoApp
from parkquito.data import ASSETS, PARKING_CATALOG_VERSION, PARKINGS


class ParkingCatalogMigrationTests(unittest.TestCase):
    def test_existing_catalog_receives_new_areas_only_once(self):
        legacy_names = {
            "Iñaquito Plaza",
            "Parqueadero Carolina",
            "Estación La Pradera",
            "Parqueadero Bicentenario",
        }
        state = {
            "parking_catalog_version": 1,
            "parkings": [
                {**parking, "active": True}
                for parking in PARKINGS
                if parking["name"] in legacy_names
                and parking["name"] != "Parqueadero Carolina"
            ],
        }

        self.assertTrue(ParkquitoApp._migrate_parking_catalog(state))
        self.assertEqual(
            state["parking_catalog_version"],
            PARKING_CATALOG_VERSION,
        )
        self.assertEqual(
            {parking["name"] for parking in state["parkings"]},
            {
                parking["name"]
                for parking in PARKINGS
                if parking["name"] != "Parqueadero Carolina"
            },
        )

        new_areas = {
            parking["name"]
            for parking in PARKINGS
            if parking["name"] not in legacy_names
        }
        state["parkings"] = [
            parking
            for parking in state["parkings"]
            if parking["name"] not in new_areas
        ]
        self.assertFalse(ParkquitoApp._migrate_parking_catalog(state))
        self.assertFalse(
            new_areas.intersection(
                parking["name"] for parking in state["parkings"]
            )
        )
        self.assertNotIn(
            "Parqueadero Carolina",
            {parking["name"] for parking in state["parkings"]},
        )

    def test_added_areas_have_valid_approximate_gps_coordinates(self):
        new_sectors = {"Cumbayá", "El Batán", "Tumbaco", "Sangolquí", "Mitad del Mundo"}
        added = [
            parking
            for parking in PARKINGS
            if parking["sector"] in new_sectors
        ]

        self.assertEqual({parking["sector"] for parking in added}, new_sectors)
        for parking in added:
            self.assertTrue(parking["coordinates_approximate"])
            self.assertGreaterEqual(parking["latitude"], -90)
            self.assertLessEqual(parking["latitude"], 90)
            self.assertGreaterEqual(parking["longitude"], -180)
            self.assertLessEqual(parking["longitude"], 180)

    def test_named_parking_images_exist_and_saved_catalog_is_updated(self):
        expected_images = {
            "Estación La Pradera": "pradera.jpeg",
            "Parqueadero Bicentenario": "bicentenario.jpeg",
            "Parqueadero Cumbayá": "cumbaya.jpeg",
            "Parqueadero Tumbaco": "tumbaco.jpeg",
            "Parqueadero Sangolquí": "sangolqui.jpeg",
            "Parqueadero Mitad del Mundo": "mitad_del_mundo.jpeg",
        }
        parking_by_name = {parking["name"]: parking for parking in PARKINGS}

        for name, image in expected_images.items():
            with self.subTest(parking=name):
                self.assertEqual(parking_by_name[name]["image"], image)
                self.assertTrue((ASSETS / image).is_file())

        saved_parkings = [
            {"name": name, "image": "3a277.png"}
            for name in expected_images
        ]
        self.assertTrue(ParkquitoApp._migrate_parking_images(saved_parkings))
        self.assertEqual(
            {parking["name"]: parking["image"] for parking in saved_parkings},
            expected_images,
        )


if __name__ == "__main__":
    unittest.main()
