"""Selección del método de pago para una solicitud de salida."""

from datetime import datetime

from kivy.metrics import dp, sp
from kivy.uix.popup import Popup

from .common import C, column, notice, primary_button, row, txt


def calculate_payment(reservation, now=None):
    price = float(reservation.get("price", 0))
    entry = reservation.get("entry_time", "")
    elapsed_hours = 1
    if entry:
        try:
            current = now or datetime.now()
            entry_time = datetime.strptime(entry, "%H:%M").replace(
                year=current.year,
                month=current.month,
                day=current.day,
            )
            elapsed_seconds = max(0, (current - entry_time).total_seconds())
            elapsed_hours = max(
                1,
                int(elapsed_seconds / 3600) + (elapsed_seconds % 3600 > 0),
            )
        except (TypeError, ValueError):
            elapsed_hours = 1
    return round(price * elapsed_hours, 2)


def show_payment_options(reservation, callback):
    amount = calculate_payment(reservation)
    popup = Popup(
        title="Método de pago",
        title_size=sp(16),
        title_color=C.NAVY,
        title_font="InterSemiBold",
        separator_color=C.BORDER,
        background_color=C.WHITE,
        size_hint=(0.92, None),
        height=dp(390),
        auto_dismiss=False,
    )
    content = column(spacing=8, padding=(16, 8, 16, 12))
    content.add_widget(
        txt(
            f"{reservation['plate']} · {reservation['parking']}",
            12,
            C.NAVY,
            True,
            height=24,
        )
    )
    content.add_widget(
        notice(
            "Total a pagar",
            f"${amount:.2f} · tarifa calculada por tiempo de estadía.",
            "receipt-text-outline",
        )
    )

    methods = row(height=46, spacing=8)
    method_details = txt(
        "Elige efectivo o transferencia para continuar.",
        10,
        C.MUTED,
        height=42,
        halign="center",
        valign="middle",
    )
    selected_method = {"value": ""}
    method_buttons = {}
    confirm_button = None

    def select_method(method):
        selected_method["value"] = method
        confirm_button.disabled = False
        details = {
            "Efectivo": "Entrega el efectivo al operador al solicitar la salida.",
            "Transferencia": (
                "Realiza la transferencia fuera de la app y presenta el "
                "comprobante al operador."
            ),
        }
        method_details.text = details[method]
        for value, button in method_buttons.items():
            active = value == method
            background = C.BLUE if active else C.LIGHT
            foreground = C.ON_PRIMARY if active else C.BLUE
            button.set_normal_style(background, C.BLUE, dp(1))
            button.normal_text_color = foreground
            button.label.color = foreground

    for method in ("Efectivo", "Transferencia"):
        button = primary_button(
            method,
            lambda value=method: select_method(value),
            light=True,
            height=46,
        )
        method_buttons[method] = button
        methods.add_widget(button)
    content.add_widget(methods)
    content.add_widget(method_details)
    content.add_widget(
        notice(
            "Confirmación en el parqueadero",
            "Esta demostración no procesa pagos bancarios. El operador confirmará "
            "la recepción antes de autorizar la salida.",
            "shield-check-outline",
        )
    )
    actions = row(height=44, spacing=8)
    actions.add_widget(
        primary_button("Cancelar", popup.dismiss, light=True, height=42)
    )

    def confirm_payment():
        method = selected_method["value"]
        if not method:
            return
        popup.dismiss()
        callback(amount, method)

    confirm_button = primary_button(
        "Solicitar confirmación",
        confirm_payment,
        height=42,
    )
    confirm_button.disabled = True
    actions.add_widget(confirm_button)
    content.add_widget(actions)
    popup.content = content
    popup.open()
    return popup
