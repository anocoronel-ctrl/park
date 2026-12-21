"""Punto de entrada de la aplicación Parkquito Pro."""

import copy
import math
from datetime import datetime
from pathlib import Path

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.screenmanager import FadeTransition, ScreenManager
from kivymd.app import MDApp

from parkquito.access import (
    LoginScreen, RecoveryScreen, SignupScreen, SplashScreen, WelcomeScreen,
)
from parkquito.administrator import (
    AdminParkingFormScreen, AdminParkingScreen, AdminScreen, AdminUserFormScreen,
    AdminUsersScreen,
)
from parkquito.common import C, ToastBanner
from parkquito.data import (
    DEMO_EMAIL,
    DEMO_PASSWORD,
    PARKING_CATALOG_ADDITIONS,
    OPERATOR_PARKING_NAME,
    OPERATOR_RESERVATIONS,
    PARKING_CATALOG_VERSION,
    PARKINGS,
    VEHICLES,
)
from parkquito.storage import (
    hash_password,
    load_state,
    sqlite_load_state,
    sqlite_save_state,
)
from parkquito.driver import (
    DetailScreen,
    DriverMapScreen,
    FiltersScreen,
    HomeScreen,
    NearbyScreen,
    ProfileScreen,
    ReservationsScreen,
    VehicleFormScreen,
    VehiclesScreen,
)
from parkquito.operator_role import (
    OperatorAccessScreen, OperatorScreen, OperatorSpacesScreen,
)


class ParkquitoApp(MDApp):
    search_query = ""
    max_price = 5.0
    only_covered = False
    selected_parking = None

    def build(self):
        self.title = "Parkquito Pro"
        self.search_query = ""
        self.max_price = 5.0
        self.only_covered = False
        self.selected_parking = None
        self.editing_user = None
        self.editing_vehicle = None
        demo_account = {
            **hash_password(DEMO_PASSWORD),
            "name": "Sofía Martínez",
            "active": True,
            "roles": ["Conductor", "Administrador", "Operador"],
            "default_role": "Administrador",
            "is_demo": True,
        }
        legacy_state_path = Path(self.user_data_dir) / "parkquito.json"
        state_path = Path(self.user_data_dir) / "parkquito.db"
        defaults = {
                "parkings": [{**parking, "active": True} for parking in PARKINGS],
                "operator_reservations": [
                    dict(reservation) for reservation in OPERATOR_RESERVATIONS
                ],
                "vehicles": [dict(vehicle) for vehicle in VEHICLES],
                "demo_accounts": {DEMO_EMAIL: demo_account},
                "operator_parking_name": OPERATOR_PARKING_NAME,
                "parking_catalog_version": 0,
                "payments": [],
                "notifications": [],
                "dark_mode": False,
            }
        if state_path.exists():
            state = sqlite_load_state(state_path, defaults)
        elif legacy_state_path.exists():
            state = load_state(legacy_state_path, defaults)
            state["payments"] = []
            state["notifications"] = []
        else:
            state = copy.deepcopy(defaults)
        parking_catalog_migrated = self._migrate_parking_catalog(state)
        self.dark_mode = bool(state.get("dark_mode", False))
        C.set_dark_mode(self.dark_mode)
        Window.clearcolor = C.BG
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style = "Dark" if self.dark_mode else "Light"
        self.parkings = state["parkings"]
        seed_parkings = {parking["name"]: parking for parking in PARKINGS}
        map_data_migrated = parking_catalog_migrated
        map_data_migrated = (
            self._migrate_parking_images(self.parkings) or map_data_migrated
        )
        for parking in self.parkings:
            seed = seed_parkings.get(parking.get("name"))
            if not seed:
                continue
            latitude = parking.get("latitude")
            longitude = parking.get("longitude")
            if (
                not isinstance(latitude, (int, float))
                or not math.isfinite(latitude)
                or not -90 <= latitude <= 90
            ):
                parking["latitude"] = seed["latitude"]
                map_data_migrated = True
            if (
                not isinstance(longitude, (int, float))
                or not math.isfinite(longitude)
                or not -180 <= longitude <= 180
            ):
                parking["longitude"] = seed["longitude"]
                map_data_migrated = True
            if not parking.get("sector"):
                parking["sector"] = seed["sector"]
                map_data_migrated = True
            if "coordinates_approximate" not in parking:
                parking["coordinates_approximate"] = seed[
                    "coordinates_approximate"
                ]
                map_data_migrated = True
        self.editing_parking = None
        self.operator_parking_name = state["operator_parking_name"]
        self.operator_reservations = state["operator_reservations"]
        self.vehicles = state["vehicles"]
        self.payments = state["payments"]
        self.notifications = state["notifications"]
        self.next_reservation_number = self._next_record_number(
            self.operator_reservations, "R-", 5
        )
        self.next_vehicle_number = self._next_record_number(
            self.vehicles, "V-", 1
        )
        self.demo_accounts = state["demo_accounts"]
        self.demo_email = next(
            (
                email
                for email, account in self.demo_accounts.items()
                if account.get("is_demo")
            ),
            DEMO_EMAIL,
        )
        self.current_user = ""
        self.current_email = ""
        self.remembered_email = ""
        self._toast_banner = None
        self._toast_event = None
        manager = ScreenManager(transition=FadeTransition(duration=0.22))
        for screen in self._create_screens():
            manager.add_widget(screen)
        if not state_path.exists() or map_data_migrated:
            self.save_data()
        return manager

    def _create_screens(self):
        return (
            SplashScreen(name="splash"),
            WelcomeScreen(name="welcome"),
            LoginScreen(name="login"),
            SignupScreen(name="signup"),
            RecoveryScreen(name="recovery"),
            HomeScreen(name="home"),
            NearbyScreen(name="nearby"),
            DriverMapScreen(name="driver_map"),
            FiltersScreen(name="filters"),
            DetailScreen(name="detail"),
            ReservationsScreen(name="reservations"),
            VehiclesScreen(name="vehicles"),
            ProfileScreen(name="profile"),
            VehicleFormScreen(name="vehicle_form"),
            AdminScreen(name="admin"),
            AdminParkingScreen(name="admin_parkings"),
            AdminParkingFormScreen(name="admin_parking_form"),
            AdminUsersScreen(name="admin_users"),
            AdminUserFormScreen(name="admin_user_form"),
            OperatorScreen(name="operator"),
            OperatorSpacesScreen(name="operator_spaces"),
            OperatorAccessScreen(name="operator_access"),
        )

    def set_dark_mode(self, dark_mode):
        dark_mode = bool(dark_mode)
        if dark_mode == self.dark_mode:
            return

        previous_dark_mode = self.dark_mode
        self.dark_mode = dark_mode
        screens = self.root.screens if self.root else (None,)
        for screen in screens:
            C.apply_theme(screen, dark_mode, previous_dark_mode)
        if self._toast_banner:
            C.apply_theme(self._toast_banner, dark_mode, previous_dark_mode)
        Window.clearcolor = C.BG
        self.theme_cls.theme_style = "Dark" if dark_mode else "Light"
        self.save_data()

    @staticmethod
    def _next_record_number(records, prefix, minimum):
        numbers = []
        for record in records:
            identifier = str(record.get("id", ""))
            suffix = identifier[len(prefix) :] if identifier.startswith(prefix) else ""
            if suffix.isdigit():
                numbers.append(int(suffix))
        return max(minimum, max(numbers, default=0) + 1)

    @staticmethod
    def _migrate_parking_catalog(state):
        catalog_version = state.get("parking_catalog_version", 0)
        if catalog_version >= PARKING_CATALOG_VERSION:
            return False
        parking_by_name = {parking["name"]: parking for parking in PARKINGS}
        existing_names = {parking["name"] for parking in state["parkings"]}
        for version in range(catalog_version + 1, PARKING_CATALOG_VERSION + 1):
            for name in PARKING_CATALOG_ADDITIONS.get(version, ()):
                if name in parking_by_name and name not in existing_names:
                    state["parkings"].append(
                        {**parking_by_name[name], "active": True}
                    )
                    existing_names.add(name)
        state["parking_catalog_version"] = PARKING_CATALOG_VERSION
        return True

    @staticmethod
    def _migrate_parking_images(parkings):
        seed_parkings = {parking["name"]: parking for parking in PARKINGS}
        migrated = False
        for parking in parkings:
            seed = seed_parkings.get(parking.get("name"))
            if seed and parking.get("image") != seed["image"]:
                parking["image"] = seed["image"]
                migrated = True
        return migrated

    def save_data(self):
        sqlite_save_state(
            Path(self.user_data_dir) / "parkquito.db",
            {
                "parkings": self.parkings,
                "operator_reservations": self.operator_reservations,
                "vehicles": self.vehicles,
                "demo_accounts": self.demo_accounts,
                "operator_parking_name": self.operator_parking_name,
                "parking_catalog_version": PARKING_CATALOG_VERSION,
                "payments": self.payments,
                "notifications": self.notifications,
                "dark_mode": self.dark_mode,
            },
        )

    def logout(self):
        self.current_user = ""
        self.current_email = ""
        self.root.current_screen.go("login", "right")
        self.toast("Sesión cerrada correctamente.", success=True)

    def record_payment_request(self, reservation, amount, method):
        if method not in ("Efectivo", "Transferencia"):
            self.toast("Selecciona efectivo o transferencia.", error=True)
            return
        if reservation.get("status") != "inside":
            self.toast("El pago solo está disponible para vehículos dentro.", error=True)
            return
        if reservation.get("payment_status") in ("pending_confirmation", "paid"):
            self.toast("Esta reserva ya tiene un pago registrado.", error=True)
            return

        requested_at = datetime.now().strftime("%d/%m/%Y %H:%M")
        payment_id = f"P-{len(self.payments) + 1:04d}"
        reservation["payment_status"] = "pending_confirmation"
        reservation["payment_amount"] = amount
        reservation["payment_method"] = method
        reservation["payment_id"] = payment_id
        payment = {
            "id": payment_id,
            "reservation_id": reservation["id"],
            "plate": reservation["plate"],
            "parking": reservation["parking"],
            "driver_email": reservation["driver_email"],
            "amount": amount,
            "method": method,
            "requested_at": requested_at,
            "status": "pending_confirmation",
        }
        self.payments.append(payment)
        self.notifications.append(
            {
                "id": f"N-{len(self.notifications) + 1:04d}",
                "type": "payment_pending",
                "reservation_id": reservation["id"],
                "plate": reservation["plate"],
                "message": (
                    f"Pago {method.lower()} pendiente para {reservation['plate']} "
                    f"· ${amount:.2f}"
                ),
                "created_at": requested_at,
                "read": False,
            }
        )
        self.save_data()
        self.refresh_operator_views()
        self.refresh_driver_views()
        self.toast("Solicitud de pago enviada al operador.", success=True)

    def confirm_payment_received(self, reservation):
        account = self.demo_accounts.get(self.current_email, {})
        assigned_parking_name = (
            account.get("parking_name") or self.operator_parking_name
        )
        if reservation.get("parking") != assigned_parking_name:
            self.toast("Este pago no pertenece al parqueadero asignado.", error=True)
            return
        if reservation.get("payment_status") != "pending_confirmation":
            self.toast("No hay un pago pendiente de confirmación.", error=True)
            return

        payment = next(
            (
                item
                for item in self.payments
                if item.get("id") == reservation.get("payment_id")
                and item.get("status") == "pending_confirmation"
            ),
            None,
        )
        if payment is None:
            self.toast("No se encontró el registro del pago pendiente.", error=True)
            return

        paid_at = datetime.now().strftime("%d/%m/%Y %H:%M")
        reservation["payment_status"] = "paid"
        reservation["paid_at"] = paid_at
        payment["status"] = "paid"
        payment["paid_at"] = paid_at
        for notification in self.notifications:
            if notification.get("reservation_id") == reservation["id"]:
                notification["read"] = True
        self.save_data()
        self.refresh_operator_views()
        self.refresh_driver_views()
        self.toast("Pago recibido y confirmado.", success=True)

    def visible_parkings(self):
        query = self.search_query.casefold()
        return [
            parking
            for parking in self.parkings
            if parking.get("active", True)
            and parking["price"] <= self.max_price
            and (not self.only_covered or parking["covered"])
            and (
                not query
                or query in parking["name"].casefold()
                or query in parking["address"].casefold()
                or query in (parking.get("sector") or "").casefold()
            )
        ]

    def refresh_results(self):
        if not self.root:
            return
        for name in ("home", "nearby"):
            screen = self.root.get_screen(name)
            screen.refresh_results()
        self.root.get_screen("driver_map").refresh_map()

    def refresh_operator_views(self):
        if not self.root:
            return
        self.root.get_screen("operator").refresh_dashboard()
        self.root.get_screen("operator_spaces").refresh_spaces()
        self.root.get_screen("operator_access").refresh_accesses()

    def refresh_driver_views(self):
        if not self.root:
            return
        self.root.get_screen("reservations").refresh_reservations()
        self.root.get_screen("vehicles").refresh_vehicles()
        self.root.get_screen("profile").refresh_profile()

    def toast(self, message, success=False, error=False):
        if self._toast_event:
            self._toast_event.cancel()
        if self._toast_banner and self._toast_banner.parent:
            self._toast_banner.parent.remove_widget(self._toast_banner)
        banner = ToastBanner(message, success=success, error=error)
        self._toast_banner = banner
        Window.add_widget(banner)
        target_y = banner.y
        banner.y = target_y - dp(14)
        Animation(
            opacity=1,
            y=target_y,
            duration=0.22,
            t="out_cubic",
        ).start(banner)
        self._toast_event = Clock.schedule_once(
            lambda *_: self._hide_toast(banner),
            3,
        )

    def _hide_toast(self, banner):
        if banner is not self._toast_banner:
            return
        animation = Animation(
            opacity=0,
            y=banner.y - dp(10),
            duration=0.18,
            t="in_cubic",
        )
        animation.bind(on_complete=lambda *_: self._remove_toast(banner))
        animation.start(banner)

    def _remove_toast(self, banner):
        if banner.parent:
            banner.parent.remove_widget(banner)
        if banner is self._toast_banner:
            self._toast_banner = None
            self._toast_event = None

if __name__ == "__main__":
    ParkquitoApp().run()
