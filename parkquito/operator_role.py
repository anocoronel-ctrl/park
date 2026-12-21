"""Pantallas y operaciones del rol Operador."""

from datetime import datetime

from kivy.metrics import dp
from kivymd.app import MDApp

from .common import (
    C,
    ClickSurface,
    ParkScreen,
    Surface,
    auto_column,
    column,
    confirm_action,
    context_header,
    icon,
    input_field,
    pill,
    primary_button,
    row,
    scroll_content,
    txt,
)
from .parking_logic import (
    COMPLETED,
    INSIDE,
    RESERVED,
    find_free_spot_id,
    occupied_spot_states,
    reservations_for_parking as get_parking_reservations,
)

# Rol Operador: espacios, búsqueda de placas y control de entradas/salidas.


def assigned_parking(app):
    account = app.demo_accounts.get(app.current_email, {})
    parking_name = account.get("parking_name") or app.operator_parking_name
    return next(
        (
            parking
            for parking in app.parkings
            if parking["name"] == parking_name
        ),
        None,
    )


def reservations_for_parking(app, parking):
    if not parking:
        return []
    return get_parking_reservations(app.operator_reservations, parking["name"])


def operator_bottom_nav(screen):
    accent = C.OPERATOR_ACCENT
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
        ("Inicio", "view-dashboard-outline", "operator"),
        ("Espacios", "parking", "operator_spaces"),
        ("Accesos", "card-account-details-outline", "operator_access"),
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
            target=destination: screen.go(
                target,
                "right" if target == "operator" else "left",
            )
        )
        nav.add_widget(item)
    return nav


class OperatorShell(ParkScreen):
    def shell(self, header, body):
        root = column(spacing=0)
        root.add_widget(header)
        root.add_widget(body)
        root.add_widget(operator_bottom_nav(self))
        self.add_widget(root)


class OperatorScreen(OperatorShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = C.OPERATOR_BG
        header = context_header(
            "Panel del operador",
            "Control de espacios y accesos.",
            access=False,
            role="OPERADOR",
            accent=C.OPERATOR_ACCENT,
            logout=True,
        )
        scroll, body = scroll_content((20, 0, 20, 16), 10)
        self.assigned_label = txt("", 14, C.NAVY, True, height=28)
        intro = Surface(
            orientation="vertical",
            spacing=dp(3),
            padding=dp(12),
            bg_color=C.WHITE,
            border_color=(*C.OPERATOR_ACCENT[:3], 0.45),
            border_width=dp(1.2),
            radius=dp(16),
            size_hint_y=None,
            height=dp(84),
        )
        intro.add_widget(self.assigned_label)
        intro.add_widget(
            txt(
                "Cambios guardados en este dispositivo.",
                10.5,
                C.MUTED,
                height=22,
            )
        )
        body.add_widget(intro)

        def metric(title):
            card = Surface(
                orientation="vertical",
                spacing=dp(3),
                padding=dp(12),
                bg_color=C.WHITE,
                border_color=(*C.OPERATOR_ACCENT[:3], 0.42),
                border_width=dp(1.1),
                radius=dp(14),
                size_hint_y=None,
                height=dp(78),
            )
            card.add_widget(txt(title, 10, C.MUTED, height=20))
            value = txt("0", 18, C.OPERATOR_ACCENT, True, height=26)
            card.add_widget(value)
            return card, value

        first_row = row(height=82, spacing=8)
        capacity_card, self.capacity_value = metric("Capacidad")
        occupied_card, self.occupied_value = metric("Ocupados")
        first_row.add_widget(capacity_card)
        first_row.add_widget(occupied_card)
        body.add_widget(first_row)

        second_row = row(height=82, spacing=8)
        available_card, self.available_value = metric("Libres")
        reserved_card, self.reserved_value = metric("Reservados")
        second_row.add_widget(available_card)
        second_row.add_widget(reserved_card)
        body.add_widget(second_row)

        third_row = row(height=82, spacing=8)
        entries_card, self.entries_value = metric("Entradas hoy")
        exits_card, self.exits_value = metric("Salidas hoy")
        third_row.add_widget(entries_card)
        third_row.add_widget(exits_card)
        body.add_widget(third_row)
        self.payment_alert = txt("", 11, C.GREEN, True, height=28, halign="center")
        body.add_widget(self.payment_alert)
        body.add_widget(
            primary_button(
                "Ver espacios",
                lambda: self.go("operator_spaces"),
                height=48,
            )
        )
        body.add_widget(
            primary_button(
                "Buscar placa o reserva",
                lambda: self.go("operator_access"),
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
        parking = assigned_parking(app)
        if not parking:
            self.assigned_label.text = "No hay parqueadero asignado."
            self.payment_alert.text = ""
            for value in (
                self.capacity_value,
                self.occupied_value,
                self.available_value,
                self.reserved_value,
                self.entries_value,
                self.exits_value,
            ):
                value.text = "—"
            return

        reservations = reservations_for_parking(app, parking)
        reserved_count = sum(
            reservation["status"] == RESERVED for reservation in reservations
        )
        self.assigned_label.text = f"Asignado: {parking['name']}"
        self.capacity_value.text = str(parking["capacity"])
        self.occupied_value.text = str(
            max(0, parking["capacity"] - parking["available"] - reserved_count)
        )
        self.available_value.text = str(parking["available"])
        self.reserved_value.text = str(reserved_count)
        self.entries_value.text = str(
            sum(bool(reservation["entry_time"]) for reservation in reservations)
        )
        self.exits_value.text = str(
            sum(bool(reservation["exit_time"]) for reservation in reservations)
        )
        parking_reservation_ids = {
            reservation["id"] for reservation in reservations
        }
        pending_notifications = sum(
            not notification.get("read", False)
            and notification.get("type") == "payment_pending"
            and notification.get("reservation_id") in parking_reservation_ids
            for notification in app.notifications
        )
        self.payment_alert.text = (
            f"{pending_notifications} pago(s) por confirmar"
            if pending_notifications
            else "No hay pagos pendientes"
        )


class OperatorSpacesScreen(OperatorShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        header = context_header(
            "Espacios",
            "Estado actual del parqueadero asignado.",
            access=False,
            role="OPERADOR",
        )
        scroll, body = scroll_content((20, 0, 20, 16), 10)
        self.summary = txt("", 12, C.MUTED, height=28)
        body.add_widget(self.summary)
        self.space_grid = auto_column(spacing=8)
        body.add_widget(self.space_grid)
        self.shell(header, scroll)

    def on_pre_enter(self, *_):
        self.refresh_spaces()

    def refresh_spaces(self):
        app = MDApp.get_running_app()
        parking = assigned_parking(app)
        self.space_grid.clear_widgets()
        if not parking:
            self.summary.text = "No hay parqueadero asignado."
            return

        occupied = occupied_spot_states(app.operator_reservations, parking)
        occupied_count = sum(
            state in (INSIDE, "manual") for state in occupied.values()
        )
        reserved_count = sum(state == RESERVED for state in occupied.values())
        self.summary.text = (
            f"{occupied_count} ocupados · {reserved_count} reservados · "
            f"{parking['available']} libres"
        )
        spots = [
            f"A-{number:02d}" for number in range(1, parking["capacity"] + 1)
        ]
        for start in range(0, len(spots), 4):
            spot_row = row(height=58, spacing=8)
            for spot_id in spots[start : start + 4]:
                status = occupied.get(spot_id, "free")
                is_reserved = status == RESERVED
                spot = Surface(
                    orientation="vertical",
                    spacing=dp(1),
                    padding=dp(5),
                    bg_color=(
                        C.AMBER_BG
                        if is_reserved
                        else C.RED_BG
                        if status in (INSIDE, "manual")
                        else C.GREEN_BG
                    ),
                    radius=dp(10),
                    size_hint_y=None,
                    height=dp(54),
                )
                spot.add_widget(
                    txt(
                        spot_id,
                        10,
                        C.NAVY,
                        True,
                        height=20,
                        halign="center",
                    )
                )
                spot.add_widget(
                    txt(
                        {
                            RESERVED: "Reservado",
                            INSIDE: "Ocupado",
                            "manual": "Ocupado",
                            "free": "Libre",
                        }[status],
                        8.5,
                        C.AMBER
                        if is_reserved
                        else C.RED
                        if status in (INSIDE, "manual")
                        else C.GREEN,
                        height=18,
                        halign="center",
                    )
                )
                spot_row.add_widget(spot)
            self.space_grid.add_widget(spot_row)


class OperatorAccessScreen(OperatorShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        header = context_header(
            "Control de accesos",
            "Busca reservas por placa.",
            access=False,
            role="OPERADOR",
        )
        scroll, body = scroll_content((20, 0, 20, 16), 10)
        search = input_field("Placa del vehículo", "", "car-search-outline")
        search.field.input_type = "text"
        search.field.hint_text = "Ej. PBA-2401 o R-00001"
        self.search_field = search.field
        self.search_field.bind(text=lambda *_: self.refresh_accesses())
        body.add_widget(search)
        self.result_count = txt("0 reservas", 11, C.MUTED, height=22)
        body.add_widget(self.result_count)
        self.reservation_list = auto_column(spacing=9)
        body.add_widget(self.reservation_list)
        self.shell(header, scroll)

    def on_pre_enter(self, *_):
        self.refresh_accesses()

    def refresh_accesses(self):
        app = MDApp.get_running_app()
        parking = assigned_parking(app)
        query = self.search_field.text.strip().casefold()
        plate_query = query.replace(" ", "").replace("-", "")
        self.reservation_list.clear_widgets()
        if not parking:
            self.result_count.text = "Sin parqueadero asignado"
            return

        reservations = reservations_for_parking(app, parking)
        if query:
            reservations = [
                reservation
                for reservation in reservations
                if plate_query
                in reservation["plate"].replace(" ", "").replace("-", "").casefold()
                or query in reservation["id"].casefold()
                or query in reservation["driver"].casefold()
            ]
        self.result_count.text = f"{len(reservations)} reservas"
        for reservation in reservations:
            status, is_success = {
                RESERVED: ("PENDIENTE", False),
                INSIDE: ("DENTRO", True),
                COMPLETED: ("FINALIZADA", False),
            }[reservation["status"]]
            card = Surface(
                orientation="vertical",
                spacing=dp(4),
                padding=dp(11),
                bg_color=C.WHITE,
                radius=dp(14),
                size_hint_y=None,
                height=dp(148),
            )
            heading = row(height=25, spacing=8)
            heading.add_widget(txt(reservation["plate"], 13, C.NAVY, True))
            heading.add_widget(pill(status, green=is_success, active=is_success))
            card.add_widget(heading)
            card.add_widget(
                txt(
                    f"{reservation['driver']} · Reserva {reservation['id']}",
                    10,
                    C.MUTED,
                    height=20,
                )
            )
            event_text = (
                f"Entrada {reservation['entry_time']}"
                if reservation["entry_time"]
                else "Sin registrar entrada"
            )
            if reservation["exit_time"]:
                event_text += f" · Salida {reservation['exit_time']}"
            card.add_widget(txt(event_text, 9.5, C.MUTED, height=18))
            if reservation["status"] == RESERVED:
                action = primary_button(
                    "Registrar entrada",
                    lambda item=reservation: self.confirm_entry(item),
                    height=48,
                )
            elif reservation["status"] == INSIDE:
                if reservation.get("payment_status") == "paid":
                    card.height = dp(176)
                    card.add_widget(
                        txt(
                            (
                                f"PAGO CONFIRMADO · "
                                f"${reservation['payment_amount']:.2f}"
                            ),
                            10,
                            C.GREEN,
                            True,
                            height=20,
                            halign="center",
                        )
                    )
                    action = primary_button(
                        "Autorizar salida",
                        lambda item=reservation: self.confirm_exit(item),
                        height=48,
                    )
                elif reservation.get("payment_status") == "pending_confirmation":
                    card.height = dp(192)
                    card.add_widget(
                        txt(
                            (
                                f"{reservation.get('payment_method', 'Pago')} · "
                                f"${reservation['payment_amount']:.2f} por validar"
                            ),
                            9.5,
                            C.AMBER,
                            True,
                            height=24,
                            halign="center",
                        )
                    )
                    action = primary_button(
                        "Confirmar pago recibido",
                        lambda item=reservation: self.confirm_payment_received(item),
                        height=48,
                    )
                else:
                    card.height = dp(168)
                    card.add_widget(
                        txt(
                            "Pago pendiente",
                            9.5,
                            C.MUTED,
                            height=18,
                            halign="center",
                        )
                    )
                    action = primary_button(
                        "Esperar pago",
                        lambda: app.toast(
                            "El conductor aún no realizó el pago.",
                            error=True,
                        ),
                        light=True,
                        height=48,
                    )
            else:
                action = txt(
                    "Acceso completado",
                    10,
                    C.GREEN,
                    True,
                    height=24,
                    halign="center",
                )
            card.add_widget(action)
            self.reservation_list.add_widget(card)
        if not reservations:
            self.reservation_list.add_widget(
                txt(
                    "No hay reservas que coincidan con la búsqueda.",
                    11,
                    C.MUTED,
                    height=48,
                )
            )

    def confirm_entry(self, reservation):
        confirm_action(
            "Confirmar entrada",
            (
                f"Registrar el acceso de {reservation['plate']} al parqueadero "
                "y asignar un espacio disponible."
            ),
            lambda: self.register_entry(reservation),
            confirm_label="Registrar entrada",
            danger=False,
        )

    def confirm_exit(self, reservation):
        confirm_action(
            "Confirmar salida",
            (
                f"El pago de ${reservation.get('payment_amount', 0):.2f} está registrado. "
                f"¿Autorizar la salida de {reservation['plate']}?"
            ),
            lambda: self.register_exit(reservation),
            confirm_label="Autorizar salida",
            danger=False,
        )

    def confirm_payment_received(self, reservation):
        confirm_action(
            "Confirmar recepción del pago",
            (
                f"Verifica la recepción de ${reservation.get('payment_amount', 0):.2f} "
                f"por {reservation.get('payment_method', 'el método seleccionado')} "
                f"para {reservation['plate']}."
            ),
            lambda: MDApp.get_running_app().confirm_payment_received(reservation),
            confirm_label="Confirmar recepción",
            danger=False,
        )

    def register_entry(self, reservation):
        app = MDApp.get_running_app()
        parking = assigned_parking(app)
        if not parking or not parking.get("active", True):
            app.toast("El parqueadero asignado no está disponible.", error=True)
            return
        if reservation["status"] != RESERVED:
            app.toast("Esta reserva ya no está pendiente.", error=True)
            return
        spot_id = reservation.get("spot_id", "")
        valid_spots = {
            f"A-{number:02d}" for number in range(1, parking["capacity"] + 1)
        }
        current_spots = occupied_spot_states(app.operator_reservations, parking)
        if spot_id not in valid_spots or current_spots.get(spot_id) != RESERVED:
            spot_id = find_free_spot_id(
                app.operator_reservations,
                parking,
                exclude_reservation_id=reservation["id"],
            )
        if not spot_id:
            app.toast("No se encontró un espacio libre para asignar.", error=True)
            return

        reservation["status"] = INSIDE
        reservation["entry_time"] = datetime.now().strftime("%H:%M")
        reservation["spot_id"] = spot_id
        app.save_data()
        app.refresh_results()
        app.refresh_operator_views()
        app.refresh_driver_views()
        app.toast(f"Entrada registrada: {reservation['plate']} · {spot_id}.", success=True)

    def register_exit(self, reservation):
        app = MDApp.get_running_app()
        parking = assigned_parking(app)
        if not parking:
            app.toast("No se encontró el parqueadero asignado.", error=True)
            return
        if reservation["status"] != INSIDE:
            app.toast("Este vehículo no figura dentro del parqueadero.", error=True)
            return
        if reservation.get("payment_status") != "paid":
            app.toast(
                "El vehículo no puede salir hasta completar el pago.",
                error=True,
            )
            return

        reservation["status"] = COMPLETED
        reservation["exit_time"] = datetime.now().strftime("%H:%M")
        reservation["spot_id"] = ""
        parking["available"] = min(parking["capacity"], parking["available"] + 1)
        for notification in app.notifications:
            if notification.get("reservation_id") == reservation["id"]:
                notification["read"] = True
        app.save_data()
        app.refresh_results()
        app.refresh_operator_views()
        app.refresh_driver_views()
        app.toast(f"Salida registrada: {reservation['plate']}.", success=True)
