"""Pantallas y navegación del rol Administrador."""

import math

from kivy.metrics import dp, sp
from kivy.uix.popup import Popup
from kivy.uix.switch import Switch
from kivymd.app import MDApp

from .common import (
    C, ClickSurface, ParkScreen, Surface, auto_column, column, confirm_action,
    bind_field_error_clear, context_header, icon, input_field, pill,
    primary_button, row, scroll_content, set_field_error, txt, valid_email,
)
from .data import PARKINGS
from .parking_logic import INSIDE, RESERVED
from .storage import hash_password

# Rol Administrador: tablero, parqueaderos y cuentas de prueba.


def admin_bottom_nav(screen):
    accent = C.ADMIN_ACCENT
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
    for label, icon_name, destination in (
        ("Inicio", "view-dashboard-outline", "admin"),
        ("Parqueaderos", "parking", "admin_parkings"),
        ("Usuarios", "account-multiple-outline", "admin_users"),
    ):
        active = screen.name == destination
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
            txt(label, 9.5, accent if active else C.MUTED, active, halign="center")
        )
        item.bind(
            on_release=lambda *_,
            target=destination: screen.go(target, "right" if target == "admin" else "left")
        )
        nav.add_widget(item)
    return nav


def _status_filter_row(screen, options):
    filters = row(height=48, spacing=8)
    screen.status_filter_buttons = {}
    for label, value in options:
        button = primary_button(
            label,
            lambda selected=value: screen.set_status_filter(selected),
            light=value != screen.status_filter,
            height=48,
        )
        screen.status_filter_buttons[value] = button
        filters.add_widget(button)
    return filters


def _sync_status_filter_buttons(screen):
    for value, button in screen.status_filter_buttons.items():
        active = value == screen.status_filter
        background = C.BLUE if active else C.LIGHT
        foreground = C.ON_PRIMARY if active else C.BLUE
        button.set_normal_style(background, C.BLUE, dp(1))
        button.normal_text_color = foreground
        button.label.color = foreground


def _icon_action(name, callback, danger=False):
    color = C.RED if danger else C.BLUE
    button = ClickSurface(
        orientation="horizontal",
        bg_color=C.RED_BG if danger else C.LIGHT,
        border_color=(*color[:3], 0.24),
        radius=dp(14),
        size_hint=(None, None),
        size=(dp(48), dp(48)),
    )
    button.add_widget(icon(name, color, 20))
    button.bind(on_release=lambda *_: callback())
    return button


class AdminShell(ParkScreen):
    def shell(self, header, body):
        root = column(spacing=0)
        root.add_widget(header)
        root.add_widget(body)
        root.add_widget(admin_bottom_nav(self))
        self.add_widget(root)


class AdminScreen(AdminShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = C.ADMIN_BG
        header = context_header(
            "Panel de administración",
            "Resumen de la plataforma de prueba.",
            access=False,
            role="ADMINISTRADOR",
            accent=C.ADMIN_ACCENT,
            logout=True,
        )
        scroll, body = scroll_content((20, 0, 20, 16), 12)
        self.greeting = txt(
            "Hola",
            17,
            C.NAVY,
            True,
            height=28,
        )
        intro = Surface(
            orientation="vertical",
            spacing=dp(3),
            padding=dp(12),
            bg_color=C.WHITE,
            border_color=(*C.ADMIN_ACCENT[:3], 0.42),
            border_width=dp(1.2),
            radius=dp(16),
            size_hint_y=None,
            height=dp(86),
        )
        intro.add_widget(self.greeting)
        intro.add_widget(
            txt(
                "Datos guardados de forma local en este dispositivo.",
                10.5,
                C.MUTED,
                height=30,
            )
        )
        body.add_widget(intro)

        def metric(title):
            card = Surface(
                orientation="vertical",
                spacing=dp(3),
                padding=dp(12),
                bg_color=C.WHITE,
                border_color=(*C.ADMIN_ACCENT[:3], 0.34),
                border_width=dp(1.1),
                radius=dp(14),
                size_hint_y=None,
                height=dp(82),
            )
            card.add_widget(txt(title, 10, C.MUTED, height=20))
            value = txt("0", 19, C.ADMIN_ACCENT, True, height=28)
            card.add_widget(value)
            return card, value

        first_row = row(height=86, spacing=10)
        parking_card_widget, self.parking_count = metric("Parqueaderos")
        active_card_widget, self.active_parking_count = metric("Activos")
        first_row.add_widget(parking_card_widget)
        first_row.add_widget(active_card_widget)
        body.add_widget(first_row)

        second_row = row(height=86, spacing=10)
        spaces_card_widget, self.available_spaces = metric("Espacios disponibles")
        users_card_widget, self.active_users = metric("Usuarios activos")
        second_row.add_widget(spaces_card_widget)
        second_row.add_widget(users_card_widget)
        body.add_widget(second_row)
        assignment = Surface(
            orientation="vertical",
            spacing=dp(5),
            padding=dp(12),
            bg_color=C.WHITE,
            border_color=(*C.ADMIN_ACCENT[:3], 0.34),
            border_width=dp(1.1),
            radius=dp(14),
            size_hint_y=None,
            height=dp(118),
        )
        assignment.add_widget(
            txt(
                "Ubicación predeterminada para operadores nuevos",
                12,
                C.NAVY,
                True,
                height=22,
            )
        )
        self.operator_parking_label = txt("", 10, C.MUTED, height=20)
        assignment.add_widget(self.operator_parking_label)
        assignment.add_widget(
            primary_button(
                "Cambiar ubicación predeterminada",
                self.choose_operator_parking,
                light=True,
                height=42,
            )
        )
        body.add_widget(assignment)
        body.add_widget(
            primary_button(
                "Gestionar parqueaderos",
                lambda: self.go("admin_parkings"),
                height=48,
            )
        )
        body.add_widget(
            primary_button(
                "Gestionar usuarios",
                lambda: self.go("admin_users"),
                light=True,
                height=48,
            )
        )
        self.shell(header, scroll)
        self.refresh_dashboard()

    def on_pre_enter(self, *_):
        self.refresh_dashboard()

    def refresh_dashboard(self):
        app = MDApp.get_running_app()
        self.greeting.text = f"Hola, {app.current_user or 'administrador'}"
        self.parking_count.text = str(len(app.parkings))
        active_parkings = [
            parking for parking in app.parkings if parking.get("active", True)
        ]
        self.active_parking_count.text = str(len(active_parkings))
        self.available_spaces.text = str(
            sum(parking["available"] for parking in active_parkings)
        )
        self.active_users.text = str(
            sum(
                account.get("active", True)
                for account in app.demo_accounts.values()
            )
        )
        assigned = next(
            (
                parking
                for parking in app.parkings
                if parking["name"] == app.operator_parking_name
            ),
            None,
        )
        self.operator_parking_label.text = (
            f"{assigned['name']} · {assigned.get('sector', assigned['address'])}"
            if assigned
            else "Sin parqueadero asignado"
        )

    def choose_operator_parking(self):
        app = MDApp.get_running_app()
        if not app.parkings:
            app.toast("Agrega un parqueadero antes de asignar al operador.", error=True)
            return

        popup = Popup(
            title="Ubicación predeterminada para operadores nuevos",
            title_size=sp(16),
            title_color=C.NAVY,
            title_font="InterSemiBold",
            separator_color=C.BORDER,
            background_color=C.WHITE,
            size_hint=(0.9, None),
            height=dp(390),
            auto_dismiss=True,
        )
        content = column(spacing=4, padding=(12, 8, 12, 10))
        scroll, options = scroll_content((0, 0, 0, 0), 6)
        for parking in app.parkings:
            active = parking.get("active", True)
            selected = parking["name"] == app.operator_parking_name
            state = "Activo" if active else "Inactivo"
            button = primary_button(
                (
                    f"{parking['name']} · "
                    f"{parking.get('sector') or parking['address']} · {state}"
                ),
                lambda item=parking: self.assign_operator_parking(item, popup),
                light=not selected,
                height=48,
            )
            if not active:
                button.disabled = True
            elif selected:
                button.label.text = (
                    f"✓ {parking['name']} · "
                    f"{parking.get('sector') or parking['address']} · {state}"
                )
            options.add_widget(button)
        content.add_widget(scroll)
        content.add_widget(
            primary_button("Cerrar", popup.dismiss, light=True, height=42)
        )
        popup.content = content
        popup.open()

    def assign_operator_parking(self, parking, popup):
        app = MDApp.get_running_app()
        if parking not in app.parkings or not parking.get("active", True):
            app.toast("Selecciona un parqueadero activo.", error=True)
            return
        app.operator_parking_name = parking["name"]
        app.save_data()
        popup.dismiss()
        self.refresh_dashboard()
        app.refresh_operator_views()
        app.toast(f"Operador asignado a {parking['name']}.", success=True)


class AdminParkingScreen(AdminShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.status_filter = "all"
        header = context_header(
            "Parqueaderos",
            "Crea, edita y controla los registros.",
            access=False,
            role="ADMINISTRADOR",
        )
        scroll, body = scroll_content((20, 0, 20, 16), 8)
        search = input_field("Buscar parqueadero", "", "magnify")
        search.field.hint_text = "Nombre, sector o dirección"
        search.field.bind(text=lambda *_: self.refresh_parkings())
        self.search_field = search.field
        body.add_widget(search)
        body.add_widget(
            _status_filter_row(
                self,
                (("Todos", "all"), ("Activos", "active"), ("Inactivos", "inactive")),
            )
        )
        self.list_summary = txt("", 10, C.MUTED, height=20)
        body.add_widget(self.list_summary)
        self.parking_list = auto_column(spacing=8)
        body.add_widget(self.parking_list)
        actions = column(spacing=6, padding=(20, 10, 20, 10), height=76)
        actions.add_widget(
            primary_button("Agregar parqueadero", self.create_parking, height=48)
        )
        root_body = column(spacing=0)
        root_body.add_widget(scroll)
        root_body.add_widget(actions)
        self.shell(header, root_body)

    def on_pre_enter(self, *_):
        self.refresh_parkings()

    def refresh_parkings(self):
        app = MDApp.get_running_app()
        self.parking_list.clear_widgets()
        query = self.search_field.text.strip().casefold()
        parkings = [
            parking
            for parking in app.parkings
            if (
                self.status_filter == "all"
                or bool(parking.get("active", True))
                == (self.status_filter == "active")
            )
            and (
                not query
                or query
                in " ".join(
                    (
                        parking.get("name", ""),
                        parking.get("address", ""),
                        parking.get("sector", ""),
                    )
                ).casefold()
            )
        ]
        self.list_summary.text = f"{len(parkings)} de {len(app.parkings)} parqueaderos"
        for parking in parkings:
            card = Surface(
                orientation="vertical",
                spacing=dp(4),
                padding=dp(10),
                bg_color=C.WHITE,
                radius=dp(14),
                size_hint_y=None,
                height=dp(144),
            )
            heading = row(height=24, spacing=6)
            heading.add_widget(txt(parking["name"], 12, C.NAVY, True))
            heading.add_widget(
                pill(
                    "ACTIVO" if parking.get("active", True) else "INACTIVO",
                    green=parking.get("active", True),
                    active=parking.get("active", True),
                )
            )
            card.add_widget(heading)
            card.add_widget(
                txt(
                    f"{parking.get('sector', 'Quito')} · ${parking['price']:.2f}/h · "
                    f"{parking['available']} libres",
                    10.5,
                    C.MUTED,
                    height=19,
                )
            )
            card.add_widget(
                txt(
                    f"{parking['address']} · {parking['available']}/"
                    f"{parking['capacity']} espacios",
                    9.5,
                    C.MUTED,
                    height=18,
                )
            )
            actions = row(height=48, spacing=8)
            edit_button = primary_button(
                "Editar",
                lambda item=parking: self.edit_parking(item),
                light=True,
                height=48,
            )
            edit_button.size_hint_x = None
            edit_button.width = dp(80)
            actions.add_widget(edit_button)
            toggle_button = primary_button(
                "Desactivar" if parking.get("active", True) else "Activar",
                lambda item=parking: self.toggle_parking(item),
                light=True,
                height=48,
            )
            toggle_button.size_hint_x = None
            toggle_button.width = dp(104)
            actions.add_widget(toggle_button)
            actions.add_widget(
                _icon_action(
                    "delete-outline",
                    lambda item=parking: self.delete_parking(item),
                    danger=True,
                )
            )
            card.add_widget(actions)
            self.parking_list.add_widget(card)
        if not parkings:
            self.parking_list.add_widget(
                txt(
                    "No hay parqueaderos que coincidan con estos filtros.",
                    12,
                    C.MUTED,
                    height=48,
                )
            )

    def set_status_filter(self, value):
        self.status_filter = value
        _sync_status_filter_buttons(self)
        self.refresh_parkings()

    def create_parking(self):
        app = MDApp.get_running_app()
        app.editing_parking = None
        self.go("admin_parking_form")

    def edit_parking(self, parking):
        MDApp.get_running_app().editing_parking = parking
        self.go("admin_parking_form")

    def toggle_parking(self, parking):
        app = MDApp.get_running_app()
        parking["active"] = not parking.get("active", True)
        app.refresh_results()
        app.refresh_operator_views()
        app.save_data()
        self.refresh_parkings()
        app.toast(
            f"Parqueadero {'habilitado' if parking['active'] else 'deshabilitado'}.",
            success=parking["active"],
        )

    def delete_parking(self, parking):
        app = MDApp.get_running_app()
        active_reservations = [
            reservation
            for reservation in app.operator_reservations
            if reservation["parking"] == parking["name"]
            and reservation["status"] in (RESERVED, INSIDE)
        ]
        if active_reservations:
            app.toast(
                "No puedes eliminar un parqueadero con reservas activas.",
                error=True,
            )
            return

        def remove():
            parking_name = parking["name"]
            app.parkings.remove(parking)
            replacement = next(
                (
                    item
                    for item in app.parkings
                    if item.get("active", True)
                ),
                None,
            )
            if app.operator_parking_name == parking_name:
                app.operator_parking_name = (
                    replacement["name"] if replacement else ""
                )
            for account in app.demo_accounts.values():
                if account.get("parking_name") == parking_name:
                    account["parking_name"] = (
                        replacement["name"] if replacement else ""
                    )
            if app.selected_parking and app.selected_parking["name"] == parking_name:
                app.selected_parking = None
            app.save_data()
            app.refresh_results()
            app.refresh_operator_views()
            self.refresh_parkings()
            app.toast("Parqueadero eliminado.", success=True)

        confirm_action(
            "Eliminar parqueadero",
            f"Se eliminará {parking['name']}. No se puede deshacer.",
            remove,
        )


class AdminParkingFormScreen(ParkScreen):
    def on_pre_enter(self, *_):
        self.clear_widgets()
        self.build_form()

    def build_form(self):
        app = MDApp.get_running_app()
        parking = app.editing_parking
        header = context_header(
            "Editar parqueadero" if parking else "Nuevo parqueadero",
            "Completa los datos de prueba.",
            access=False,
            back=lambda: self.go("admin_parkings", "right"),
            role="ADMINISTRADOR",
        )
        root = column(spacing=0)
        root.add_widget(header)
        scroll, body = scroll_content((20, 0, 20, 14), 8)
        self.name_field = input_field(
            "Nombre del parqueadero",
            parking["name"] if parking else "",
            "parking",
        )
        self.address_field = input_field(
            "Dirección",
            parking["address"] if parking else "",
            "map-marker-outline",
        )
        self.sector_field = input_field(
            "Sector",
            parking.get("sector", "") if parking else "",
            "map-marker-radius-outline",
        )
        self.sector_field.field.hint_text = "Ej. Iñaquito"
        self.latitude_field = input_field(
            "Latitud",
            str(parking.get("latitude", "")) if parking else "",
            "crosshairs-gps",
        )
        self.latitude_field.field.input_filter = "float"
        self.latitude_field.field.input_type = "number"
        self.latitude_field.field.hint_text = "Ej. -0.1763"
        self.longitude_field = input_field(
            "Longitud",
            str(parking.get("longitude", "")) if parking else "",
            "crosshairs-gps",
        )
        self.longitude_field.field.input_filter = "float"
        self.longitude_field.field.input_type = "number"
        self.longitude_field.field.hint_text = "Ej. -78.4792"
        self.price_field = input_field(
            "Precio por hora",
            f"{parking['price']:.2f}" if parking else "2.00",
            "currency-usd",
        )
        self.price_field.field.input_filter = "float"
        self.price_field.field.input_type = "number"
        self.capacity_field = input_field(
            "Capacidad total",
            str(parking["capacity"]) if parking else "10",
            "car-parking",
        )
        self.capacity_field.field.input_filter = "int"
        self.capacity_field.field.input_type = "number"
        self.spaces_field = input_field(
            "Espacios disponibles",
            str(parking["available"]) if parking else "10",
            "car-parking-lights",
        )
        self.spaces_field.field.input_filter = "int"
        self.spaces_field.field.input_type = "number"
        self.validation_fields = (
            self.name_field,
            self.address_field,
            self.sector_field,
            self.latitude_field,
            self.longitude_field,
            self.price_field,
            self.capacity_field,
            self.spaces_field,
        )
        for field in self.validation_fields:
            bind_field_error_clear(field)
        body.add_widget(self.name_field)
        body.add_widget(self.address_field)
        body.add_widget(self.sector_field)
        body.add_widget(self.latitude_field)
        body.add_widget(self.longitude_field)
        body.add_widget(self.price_field)
        body.add_widget(self.capacity_field)
        body.add_widget(self.spaces_field)

        services = Surface(
            orientation="vertical",
            spacing=dp(4),
            padding=dp(12),
            bg_color=C.WHITE,
            radius=dp(14),
            size_hint_y=None,
            height=dp(112),
        )
        covered_row = row(height=36)
        covered_row.add_widget(txt("Espacio cubierto", 12, C.NAVY))
        self.covered_switch = Switch(
            active=parking.get("covered", True) if parking else True,
            size_hint=(None, None),
            size=(dp(42), dp(28)),
        )
        covered_row.add_widget(self.covered_switch)
        electric_row = row(height=36)
        electric_row.add_widget(txt("Carga eléctrica", 12, C.NAVY))
        self.electric_switch = Switch(
            active=parking.get("electric", False) if parking else False,
            size_hint=(None, None),
            size=(dp(42), dp(28)),
        )
        electric_row.add_widget(self.electric_switch)
        services.add_widget(covered_row)
        services.add_widget(electric_row)
        body.add_widget(services)
        root.add_widget(scroll)
        footer = column(spacing=4, padding=(20, 8, 20, 10), height=68)
        footer.add_widget(
            primary_button("Guardar parqueadero", self.save_parking, height=46)
        )
        root.add_widget(footer)
        self.add_widget(root)

    def save_parking(self):
        app = MDApp.get_running_app()
        for field in self.validation_fields:
            set_field_error(field)
        name = self.name_field.field.text.strip()
        address = self.address_field.field.text.strip()
        sector = self.sector_field.field.text.strip()
        try:
            latitude = float(self.latitude_field.field.text)
        except ValueError:
            set_field_error(self.latitude_field, "Ingresa una latitud numérica.")
            app.toast("Revisa la latitud del parqueadero.", error=True)
            return
        try:
            longitude = float(self.longitude_field.field.text)
        except ValueError:
            set_field_error(self.longitude_field, "Ingresa una longitud numérica.")
            app.toast("Revisa la longitud del parqueadero.", error=True)
            return
        try:
            price = float(self.price_field.field.text)
        except ValueError:
            set_field_error(self.price_field, "Ingresa una tarifa numérica.")
            app.toast("Revisa el precio por hora.", error=True)
            return
        try:
            capacity = int(self.capacity_field.field.text)
        except ValueError:
            set_field_error(self.capacity_field, "Ingresa la capacidad total.")
            app.toast("Revisa la capacidad total.", error=True)
            return
        try:
            available = int(self.spaces_field.field.text)
        except ValueError:
            set_field_error(self.spaces_field, "Ingresa los espacios disponibles.")
            app.toast("Revisa los espacios disponibles.", error=True)
            return
        if not name:
            set_field_error(self.name_field, "Escribe el nombre del parqueadero.")
            app.toast("Completa el nombre del parqueadero.", error=True)
            return
        if not address:
            set_field_error(self.address_field, "Escribe la dirección.")
            app.toast("Completa la dirección del parqueadero.", error=True)
            return
        if not sector:
            set_field_error(self.sector_field, "Escribe el sector.")
            app.toast("Completa el sector del parqueadero.", error=True)
            return
        if not math.isfinite(latitude) or not -90 <= latitude <= 90:
            set_field_error(self.latitude_field, "Usa un valor entre -90 y 90.")
            app.toast("Ingresa una latitud válida.", error=True)
            return
        if not math.isfinite(longitude) or not -180 <= longitude <= 180:
            set_field_error(self.longitude_field, "Usa un valor entre -180 y 180.")
            app.toast("Ingresa una longitud válida.", error=True)
            return
        if any(
            item is not app.editing_parking
            and item["name"].casefold() == name.casefold()
            for item in app.parkings
        ):
            set_field_error(self.name_field, "Ya existe ese nombre.")
            app.toast("Ya existe un parqueadero con ese nombre.", error=True)
            return
        if not math.isfinite(price) or not 0 < price <= 5:
            set_field_error(self.price_field, "La tarifa debe ser mayor a $0 y hasta $5.")
            app.toast("Verifica el precio por hora.", error=True)
            return
        if capacity <= 0:
            set_field_error(self.capacity_field, "La capacidad debe ser mayor que 0.")
            app.toast("Verifica la capacidad total.", error=True)
            return
        if not 0 <= available <= capacity:
            set_field_error(
                self.spaces_field,
                "Debe estar entre 0 y la capacidad total.",
            )
            app.toast("Verifica los espacios disponibles.", error=True)
            return

        parking_name = (
            app.editing_parking["name"] if app.editing_parking else name
        )
        occupied_sessions = sum(
            reservation["parking"] == parking_name
            and reservation["status"] in (RESERVED, INSIDE)
            for reservation in app.operator_reservations
        )
        if capacity < occupied_sessions:
            set_field_error(
                self.capacity_field,
                "No puede ser menor que las reservas activas.",
            )
            app.toast(
                "La capacidad debe incluir las reservas activas.",
                error=True,
            )
            return
        if available > capacity - occupied_sessions:
            set_field_error(
                self.spaces_field,
                "Reduce los espacios libres según las reservas activas.",
            )
            app.toast(
                "La capacidad debe incluir los espacios reservados y los vehículos dentro.",
                error=True,
            )
            return

        previous_name = (
            app.editing_parking["name"] if app.editing_parking else ""
        )
        if app.editing_parking:
            parking = app.editing_parking
        else:
            parking = {
                "distance": "1 km",
                "rating": "4.5",
                "image": PARKINGS[0]["image"],
                "active": True,
                "latitude": latitude,
                "longitude": longitude,
                "sector": sector,
            }
            app.parkings.append(parking)
        if previous_name and previous_name != name:
            for reservation in app.operator_reservations:
                if reservation["parking"] == previous_name:
                    reservation["parking"] = name
            if app.operator_parking_name == previous_name:
                app.operator_parking_name = name
            for account in app.demo_accounts.values():
                if account.get("parking_name") == previous_name:
                    account["parking_name"] = name
        parking.update(
            {
                "name": name,
                "address": address,
                "sector": sector,
                "latitude": latitude,
                "longitude": longitude,
                "coordinates_approximate": False,
                "price": price,
                "capacity": capacity,
                "available": available,
                "covered": self.covered_switch.active,
                "electric": self.electric_switch.active,
            }
        )
        app.editing_parking = None
        app.refresh_results()
        app.refresh_operator_views()
        app.save_data()
        self.go("admin_parkings")
        app.toast("Parqueadero guardado.", success=True)


class AdminUsersScreen(AdminShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.status_filter = "all"
        header = context_header(
            "Usuarios",
            "Cuentas guardadas en este dispositivo.",
            access=False,
            role="ADMINISTRADOR",
        )
        scroll, body = scroll_content((20, 0, 20, 16), 8)
        search = input_field("Buscar usuario", "", "magnify")
        search.field.hint_text = "Nombre o correo electrónico"
        search.field.bind(text=lambda *_: self.refresh_users())
        self.search_field = search.field
        body.add_widget(search)
        body.add_widget(
            _status_filter_row(
                self,
                (("Todos", "all"), ("Activos", "active"), ("Inactivos", "inactive")),
            )
        )
        self.list_summary = txt("", 10, C.MUTED, height=20)
        body.add_widget(self.list_summary)
        self.user_list = auto_column(spacing=10)
        body.add_widget(self.user_list)
        actions = column(spacing=6, padding=(20, 10, 20, 10), height=76)
        actions.add_widget(primary_button("Agregar usuario", self.create_user, height=48))
        page_body = column(spacing=0)
        page_body.add_widget(scroll)
        page_body.add_widget(actions)
        self.shell(header, page_body)

    def on_pre_enter(self, *_):
        self.refresh_users()

    def refresh_users(self):
        app = MDApp.get_running_app()
        self.user_list.clear_widgets()
        query = self.search_field.text.strip().casefold()
        users = [
            (email, account)
            for email, account in app.demo_accounts.items()
            if (
                self.status_filter == "all"
                or bool(account.get("active", True))
                == (self.status_filter == "active")
            )
            and (
                not query
                or query in email.casefold()
                or query in account.get("name", "").casefold()
            )
        ]
        self.list_summary.text = f"{len(users)} de {len(app.demo_accounts)} usuarios"
        for email, account in users:
            active = account.get("active", True)
            card = Surface(
                orientation="vertical",
                spacing=dp(3),
                padding=dp(10),
                bg_color=C.WHITE,
                radius=dp(14),
                size_hint_y=None,
                height=dp(138),
            )
            heading = row(height=24, spacing=6)
            heading.add_widget(txt(account["name"], 12, C.NAVY, True))
            heading.add_widget(
                pill(
                    "ACTIVO" if active else "INACTIVO",
                    green=active,
                    active=active,
                )
            )
            card.add_widget(heading)
            card.add_widget(txt(email, 9.5, C.MUTED, height=18))
            profile = account.get("default_role")
            if not profile:
                profile = (
                    "Administrador"
                    if account.get("is_demo")
                    else "Operador"
                    if account.get("roles") == ["Operador"]
                    else "Conductor"
                )
            profile_summary = f"Perfil: {profile}"
            if profile == "Operador" and account.get("parking_name"):
                profile_summary += f" · {account['parking_name']}"
            card.add_widget(txt(profile_summary, 9.5, C.BLUE, height=18))
            actions = row(height=48, spacing=8)
            edit_button = primary_button(
                "Editar",
                lambda user_email=email: self.edit_user(user_email),
                light=True,
                height=48,
            )
            edit_button.size_hint_x = None
            edit_button.width = dp(80)
            actions.add_widget(edit_button)
            toggle_button = primary_button(
                "Desactivar" if active else "Activar",
                lambda user=account: self.toggle_user(user),
                light=True,
                height=48,
            )
            toggle_button.size_hint_x = None
            toggle_button.width = dp(104)
            actions.add_widget(toggle_button)
            actions.add_widget(
                _icon_action(
                    "delete-outline",
                    lambda user_email=email: self.delete_user(user_email),
                    danger=True,
                )
            )
            card.add_widget(actions)
            self.user_list.add_widget(card)
        if not users:
            self.user_list.add_widget(
                txt(
                    "No hay usuarios que coincidan con estos filtros.",
                    12,
                    C.MUTED,
                    height=48,
                )
            )

    def set_status_filter(self, value):
        self.status_filter = value
        _sync_status_filter_buttons(self)
        self.refresh_users()

    def create_user(self):
        app = MDApp.get_running_app()
        app.editing_user = None
        self.go("admin_user_form")

    def edit_user(self, email):
        MDApp.get_running_app().editing_user = email
        self.go("admin_user_form")

    def delete_user(self, email):
        app = MDApp.get_running_app()
        if email == app.current_email:
            app.toast(
                "No puedes eliminar la cuenta con la que iniciaste sesión.",
                error=True,
            )
            return
        if any(
            reservation["driver_email"] == email
            and reservation["status"] in (RESERVED, INSIDE)
            for reservation in app.operator_reservations
        ):
            app.toast(
                "La cuenta tiene reservas activas y no se puede eliminar.",
                error=True,
            )
            return

        def remove():
            app.demo_accounts.pop(email)
            app.vehicles[:] = [
                vehicle
                for vehicle in app.vehicles
                if vehicle["owner_email"] != email
            ]
            app.save_data()
            app.refresh_driver_views()
            self.refresh_users()
            app.toast("Usuario eliminado.", success=True)

        confirm_action(
            "Eliminar usuario",
            f"Se eliminará la cuenta {email}. No se puede deshacer.",
            remove,
        )

    def toggle_user(self, account):
        account["active"] = not account.get("active", True)
        MDApp.get_running_app().save_data()
        self.refresh_users()
        MDApp.get_running_app().toast(
            f"Cuenta {'habilitada' if account['active'] else 'deshabilitada'}.",
            success=account["active"],
        )


class AdminUserFormScreen(ParkScreen):
    def on_pre_enter(self, *_):
        self.clear_widgets()
        self.build_form()

    def build_form(self):
        app = MDApp.get_running_app()
        self.editing_email = (
            app.editing_user if app.editing_user in app.demo_accounts else None
        )
        account = app.demo_accounts.get(self.editing_email) if self.editing_email else None
        self.operator_access_switch = None
        self.operator_parking_name = ""
        root = column(spacing=0)
        root.add_widget(
            context_header(
                "Editar usuario" if account else "Nuevo usuario",
                "Los usuarios se registran como conductores; el administrador asigna el acceso operativo.",
                access=False,
                back=lambda: self.go("admin_users", "right"),
                role="ADMINISTRADOR",
            )
        )
        scroll, body = scroll_content((20, 0, 20, 14), 8)
        self.name_field = input_field(
            "Nombre completo",
            account["name"] if account else "",
            "account-outline",
        )
        self.email_field = input_field(
            "Correo electrónico",
            self.editing_email or "",
            "email-outline",
        )
        self.email_field.field.input_type = "mail"
        self.validation_fields = [self.name_field, self.email_field]
        for field in self.validation_fields:
            bind_field_error_clear(field)
        body.add_widget(self.name_field)
        body.add_widget(self.email_field)
        if not account or "Administrador" not in account.get("roles", []):
            is_operator = bool(
                account
                and (
                    account.get("default_role") == "Operador"
                    or account.get("roles") == ["Operador"]
                )
            )
            operator_row = row(height=48, spacing=8)
            operator_row.add_widget(
                txt("Acceso al panel de operador", 11, C.NAVY, True)
            )
            self.operator_access_switch = Switch(
                active=is_operator,
                size_hint=(None, None),
                size=(dp(42), dp(28)),
            )
            operator_row.add_widget(self.operator_access_switch)
            body.add_widget(operator_row)
            active_parkings = [
                parking
                for parking in app.parkings
                if parking.get("active", True)
            ]
            requested_parking = (
                account.get("parking_name")
                if is_operator and account
                else app.operator_parking_name
            )
            if not any(
                parking["name"] == requested_parking
                for parking in active_parkings
            ):
                requested_parking = (
                    active_parkings[0]["name"] if active_parkings else ""
                )
            self.operator_parking_name = requested_parking

            self.operator_parking_panel = Surface(
                orientation="vertical",
                spacing=dp(5),
                padding=dp(10),
                bg_color=C.LIGHT,
                radius=dp(12),
                size_hint_y=None,
                height=dp(0),
            )
            self.operator_parking_label = txt(
                "",
                10,
                C.MUTED,
                height=20,
            )
            self.operator_parking_panel.add_widget(
                txt("Parqueadero de trabajo", 11, C.NAVY, True, height=20)
            )
            self.operator_parking_panel.add_widget(self.operator_parking_label)
            self.operator_parking_panel.add_widget(
                primary_button(
                    "Elegir parqueadero",
                    self.choose_operator_parking,
                    light=True,
                    height=42,
                )
            )
            body.add_widget(self.operator_parking_panel)
            self.operator_access_switch.bind(
                active=lambda *_: self._sync_operator_parking_panel()
            )
            self._sync_operator_parking_panel()
        if not account:
            self.password_field = input_field(
                "Contraseña temporal",
                "",
                "lock-outline",
                True,
            )
            self.confirm_field = input_field(
                "Confirmar contraseña",
                "",
                "lock-check-outline",
                True,
            )
            self.validation_fields.extend(
                (self.password_field, self.confirm_field)
            )
            for field in (self.password_field, self.confirm_field):
                bind_field_error_clear(field)
            body.add_widget(self.password_field)
            body.add_widget(self.confirm_field)
            body.add_widget(
                txt("Mínimo 8 caracteres, una mayúscula y un número.", 10, C.MUTED)
            )
        root.add_widget(scroll)
        footer = column(spacing=4, padding=(20, 8, 20, 10), height=68)
        footer.add_widget(
            primary_button("Guardar usuario", self.save_user, height=46)
        )
        root.add_widget(footer)
        self.add_widget(root)

    def _sync_operator_parking_panel(self):
        visible = bool(
            self.operator_access_switch
            and self.operator_access_switch.active
        )
        self.operator_parking_panel.height = dp(112) if visible else dp(0)
        self.operator_parking_panel.opacity = 1 if visible else 0
        self.operator_parking_panel.disabled = not visible
        self.operator_parking_label.text = (
            self.operator_parking_name or "No hay parqueaderos activos"
        )

    def choose_operator_parking(self):
        app = MDApp.get_running_app()
        active_parkings = [
            parking
            for parking in app.parkings
            if parking.get("active", True)
        ]
        if not active_parkings:
            app.toast("Agrega o activa un parqueadero antes de asignar al operador.", error=True)
            return

        popup = Popup(
            title="Parqueadero de trabajo",
            title_size=sp(16),
            title_color=C.NAVY,
            title_font="InterSemiBold",
            separator_color=C.BORDER,
            background_color=C.WHITE,
            size_hint=(0.9, None),
            height=dp(360),
            auto_dismiss=True,
        )
        content = column(spacing=4, padding=(12, 8, 12, 10))
        scroll, options = scroll_content((0, 0, 0, 0), 6)
        for parking in active_parkings:
            selected = parking["name"] == self.operator_parking_name
            label = parking["name"]
            if selected:
                label = f"✓ {label}"
            options.add_widget(
                primary_button(
                    label,
                    lambda item=parking: self.select_operator_parking(
                        item,
                        popup,
                    ),
                    light=not selected,
                    height=48,
                )
            )
        content.add_widget(scroll)
        content.add_widget(
            primary_button("Cerrar", popup.dismiss, light=True, height=42)
        )
        popup.content = content
        popup.open()

    def select_operator_parking(self, parking, popup):
        app = MDApp.get_running_app()
        if parking not in app.parkings or not parking.get("active", True):
            app.toast("Selecciona un parqueadero activo.", error=True)
            return
        self.operator_parking_name = parking["name"]
        self._sync_operator_parking_panel()
        popup.dismiss()

    def save_user(self):
        app = MDApp.get_running_app()
        for field in self.validation_fields:
            set_field_error(field)
        name = self.name_field.field.text.strip()
        email = self.email_field.field.text.strip().casefold()
        if not name:
            set_field_error(self.name_field, "Escribe el nombre completo.")
            app.toast("Completa el nombre del usuario.", error=True)
            return
        if not valid_email(email):
            set_field_error(self.email_field, "Escribe un correo válido.")
            app.toast("Escribe un correo electrónico válido.", error=True)
            return
        previous_email = self.editing_email
        if email != previous_email and email in app.demo_accounts:
            set_field_error(self.email_field, "Ya existe una cuenta con ese correo.")
            app.toast("Ya existe una cuenta con ese correo.", error=True)
            return
        operator_access = bool(
            self.operator_access_switch
            and self.operator_access_switch.active
        )
        if operator_access and not any(
            parking["name"] == self.operator_parking_name
            and parking.get("active", True)
            for parking in app.parkings
        ):
            app.toast("Selecciona un parqueadero activo para este operador.", error=True)
            return

        if previous_email:
            account = app.demo_accounts.pop(previous_email)
            account["name"] = name
            app.demo_accounts[email] = account
            for vehicle in app.vehicles:
                if vehicle["owner_email"] == previous_email:
                    vehicle["owner_email"] = email
            for reservation in app.operator_reservations:
                if reservation["driver_email"] == previous_email:
                    reservation["driver_email"] = email
                    reservation["driver"] = name
            if app.current_email == previous_email:
                app.current_email = email
                app.current_user = name
            if self.operator_access_switch is not None:
                default_role = (
                    "Operador"
                    if self.operator_access_switch.active
                    else "Conductor"
                )
                account["roles"] = [default_role]
                account["default_role"] = default_role
                account["parking_name"] = (
                    self.operator_parking_name if operator_access else ""
                )
            elif account.get("is_demo"):
                account.setdefault("default_role", "Administrador")
            if account.get("is_demo"):
                app.demo_email = email
                app.root.get_screen("login").demo_email_label.text = email
        else:
            password = self.password_field.field.text
            if (
                len(password) < 8
                or not any(character.isupper() for character in password)
                or not any(character.isdigit() for character in password)
            ):
                set_field_error(
                    self.password_field,
                    "Usa 8 caracteres, una mayúscula y un número.",
                )
                app.toast(
                    "Usa 8 caracteres como mínimo, una mayúscula y un número.",
                    error=True,
                )
                return
            if password != self.confirm_field.field.text:
                set_field_error(self.confirm_field, "Las contraseñas no coinciden.")
                app.toast("Las contraseñas no coinciden.", error=True)
                return
            default_role = (
                "Operador"
                if self.operator_access_switch.active
                else "Conductor"
            )
            app.demo_accounts[email] = {
                **hash_password(password),
                "name": name,
                "active": True,
                "roles": [default_role],
                "default_role": default_role,
                "parking_name": (
                    self.operator_parking_name if operator_access else ""
                ),
            }
        app.editing_user = None
        app.save_data()
        app.refresh_driver_views()
        self.go("admin_users")
        app.toast("Usuario guardado.", success=True)
