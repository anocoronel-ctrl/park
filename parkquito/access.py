"""Acceso, registro y autenticación por perfil asignado."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.scrollview import ScrollView
from kivy.uix.switch import Switch
from kivy.uix.widget import Widget
from kivymd.app import MDApp

from .common import (
    C, ClickSurface, ParkScreen, RoundedPhoto, Surface, TapLabel, auto_column,
    column, context_header, icon, input_field, notice, pill, primary_button, row,
    scroll_content, theme_toggle, txt, valid_email,
)
from .data import ASSETS, DEMO_PASSWORD
from .storage import hash_password, verify_password

# Rol compartido: inicio, bienvenida y autenticación.


def account_destination(account):
    destinations = {
        "Conductor": "home",
        "Administrador": "admin",
        "Operador": "operator",
    }
    role = account.get("default_role")
    if role in destinations:
        return destinations[role]
    if account.get("is_demo"):
        return "admin"
    if account.get("roles") == ["Operador"]:
        return "operator"
    return "home"


class SplashScreen(ParkScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = C.SPLASH_BG
        root = column(spacing=0, padding=(24, 0, 24, 30))
        root.add_widget(Widget())
        center = column(spacing=16, height=300)
        mark = Surface(
            orientation="horizontal",
            bg_color=C.BLUE,
            radius=dp(28),
            size_hint=(None, None),
            size=(dp(100), dp(100)),
            pos_hint={"center_x": 0.5},
            padding=dp(21),
        )
        mark.add_widget(icon("parking", C.ON_PRIMARY, 58))
        center.add_widget(mark)
        center.add_widget(txt("PARKQUITO PRO", 29, C.TEXT_LIGHT, True, halign="center", height=46))
        center.add_widget(
            txt(
                "Tu espacio. Tu tiempo. Tu ciudad.",
                13,
                (0.667, 0.718, 0.78, 1),
                halign="center",
                height=28,
            )
        )
        signature = row(height=6, spacing=6)
        signature.add_widget(Widget())
        a = Surface(bg_color=C.BLUE, radius=3, size_hint=(None, None), size=(dp(32), dp(3)))
        b = Surface(bg_color=C.CYAN, radius=3, size_hint=(None, None), size=(dp(12), dp(3)))
        signature.add_widget(a)
        signature.add_widget(b)
        signature.add_widget(Widget())
        center.add_widget(signature)
        root.add_widget(center)
        root.add_widget(Widget())
        root.add_widget(txt("MOVILIDAD INTELIGENTE", 10, C.CYAN, True, halign="center", height=22))
        root.add_widget(
            txt("Edición de presentación · 2026", 10, (0.667, 0.718, 0.78, 1), halign="center")
        )
        self.add_widget(root)

    def on_enter(self):
        Clock.schedule_once(lambda *_: self.go("welcome"), 1.7)


class WelcomeScreen(ParkScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = C.WHITE
        scroll, body = scroll_content((20, 16, 20, 24), 13)
        brand = row(height=46, spacing=9)
        brand_mark = Surface(
            orientation="horizontal",
            bg_color=C.BLUE,
            radius=dp(13),
            size_hint=(None, None),
            size=(dp(42), dp(42)),
            padding=dp(8),
        )
        brand_mark.add_widget(icon("parking", C.ON_PRIMARY, 25))
        brand.add_widget(brand_mark)
        brand_name = column(spacing=0)
        brand_name.size_hint_x = None
        brand_name.width = dp(112)
        brand_name.add_widget(txt("PARKQUITO", 14, C.NAVY, True, height=20))
        brand_name.add_widget(txt("PRO · MOVILIDAD", 8.5, C.BLUE, True, height=15))
        brand.add_widget(brand_name)
        brand.add_widget(Widget())
        brand.add_widget(theme_toggle())
        body.add_widget(brand)
        self.hero_photo = RoundedPhoto(
            source=str(ASSETS / "3a277.png"),
            radius=dp(20),
            size_hint_y=None,
            height=dp(205),
        )
        body.add_widget(self.hero_photo)

        welcome_panel = Surface(
            orientation="vertical",
            spacing=dp(8),
            padding=dp(18),
            bg_color=C.PANEL,
            border_color=C.BORDER,
            radius=dp(20),
            size_hint_y=None,
            height=dp(350),
        )
        welcome_panel.add_widget(
            txt(
                "Tu ciudad,\nsin vueltas.",
                29,
                C.NAVY,
                True,
                height=76,
                valign="top",
            )
        )
        welcome_panel.add_widget(
            txt(
                "Encuentra un lugar para estacionar cerca de tu destino.",
                12,
                C.MUTED,
                height=42,
                valign="top",
            )
        )
        benefits = row(height=30, spacing=14)
        benefits.add_widget(txt("✓  Espacios cercanos", 11, C.BLUE, True))
        benefits.add_widget(txt("✓  Reserva sencilla", 11, C.BLUE, True))
        welcome_panel.add_widget(benefits)
        self.explore_button = primary_button(
            "Explorar parqueaderos",
            lambda: self.go("home"),
            height=48,
        )
        welcome_panel.add_widget(self.explore_button)
        self.login_button = primary_button(
            "Iniciar sesión",
            lambda: self.go("login"),
            light=True,
            height=48,
        )
        welcome_panel.add_widget(self.login_button)
        welcome_panel.add_widget(
            txt(
                "Diseñado para conductores, operadores y administradores.",
                9.5,
                C.MUTED,
                halign="center",
                height=32,
            )
        )
        self.welcome_panel = welcome_panel
        body.add_widget(welcome_panel)
        self.add_widget(scroll)


class AuthShell(ParkScreen):
    def build(self, header, content, button_text, action, foot_text, foot_action=None):
        root = column(spacing=0)
        root.add_widget(header)
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(2))
        scroll.add_widget(content)
        root.add_widget(scroll)
        action_box = column(spacing=6, padding=(20, 10, 20, 12), height=88)
        self.action_button = primary_button(button_text, action)
        action_box.add_widget(self.action_button)
        footer = TapLabel(
            text=foot_text,
            color=C.MUTED,
            font_name="Inter",
            font_size=sp(11),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(20),
        )
        if foot_action:
            footer.bind(on_release=lambda *_: foot_action())
        action_box.add_widget(footer)
        root.add_widget(action_box)
        self.add_widget(root)


class LoginScreen(AuthShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        body = auto_column(12, (20, 8, 20, 18))
        body.add_widget(pill("ACCESO DE DEMOSTRACIÓN", True))
        body.add_widget(
            txt(
                "Qué bueno\nverte de nuevo.",
                32,
                C.NAVY,
                True,
                height=78,
                valign="top",
            )
        )
        body.add_widget(
            txt(
                "Ingresa con la cuenta de muestra para recorrer la experiencia.",
                13,
                C.MUTED,
                height=40,
                valign="top",
            )
        )
        demo_account = ClickSurface(
            orientation="horizontal",
            spacing=dp(12),
            padding=dp(14),
            bg_color=C.LIGHT,
            radius=dp(16),
            size_hint_y=None,
            height=dp(92),
        )
        demo_account.add_widget(icon("account-circle-outline", C.BLUE, 30))
        demo_copy = column(spacing=3)
        demo_copy.add_widget(txt("CUENTA PARA PRESENTAR", 9, C.BLUE, True, height=18))
        self.demo_email_label = txt(
            MDApp.get_running_app().demo_email,
            11,
            C.NAVY,
            True,
            height=20,
        )
        demo_copy.add_widget(self.demo_email_label)
        demo_copy.add_widget(
            txt(f"Contraseña: {DEMO_PASSWORD}", 10, C.MUTED, height=18)
        )
        demo_account.add_widget(demo_copy)
        demo_account.add_widget(icon("chevron-right", C.BLUE, 18))
        demo_account.bind(on_release=lambda *_: self.fill_demo_account())
        body.add_widget(demo_account)
        body.add_widget(
            txt("Toca la tarjeta para completar el formulario.", 10, C.MUTED, height=18)
        )
        email = input_field(
            "Correo electrónico",
            "",
            "email-outline",
            active=True,
        )
        email.field.hint_text = "tu@correo.com"
        email.field.input_type = "mail"
        self.email_field = email.field
        body.add_widget(email)
        password = input_field("Contraseña", "", "lock-outline", True)
        password.field.hint_text = "Escribe tu contraseña"
        self.password_field = password.field
        self.email_field.bind(
            on_text_validate=lambda *_: setattr(self.password_field, "focus", True)
        )
        self.password_field.bind(on_text_validate=lambda *_: self.authenticate())
        body.add_widget(password)
        options = row(height=36, spacing=8)
        self.remember_switch = Switch(
            active=False,
            size_hint=(None, None),
            size=(dp(42), dp(28)),
        )
        options.add_widget(self.remember_switch)
        options.add_widget(txt("Recordar correo", 11, C.MUTED))
        forgot = TapLabel(
            text="¿Olvidaste tu contraseña?",
            color=C.BLUE,
            font_name="Inter",
            font_size=sp(10),
            halign="right",
        )
        forgot.bind(on_release=lambda *_: self.go("recovery"))
        options.add_widget(forgot)
        body.add_widget(options)
        body.add_widget(
            notice(
                "Tus datos no se envían",
                "Esta cuenta funciona solo en esta demostración local.",
                "shield-check-outline",
            )
        )
        self.build(
            context_header(
                "Iniciar sesión",
                "Accede a tu espacio Parkquito Pro.",
                back=lambda: self.go("welcome", "right"),
            ),
            body,
            "Entrar a mi cuenta",
            self.authenticate,
            "¿Aún no tienes cuenta? Regístrate",
            lambda: self.go("signup"),
        )

    def on_pre_enter(self, *_):
        app = MDApp.get_running_app()
        self.email_field.text = app.remembered_email
        self.password_field.text = ""
        self.remember_switch.active = bool(app.remembered_email)

    def fill_demo_account(self):
        self.email_field.text = MDApp.get_running_app().demo_email
        self.password_field.text = DEMO_PASSWORD

    def authenticate(self):
        app = MDApp.get_running_app()
        email = self.email_field.text.strip().casefold()
        password = self.password_field.text
        if not valid_email(email):
            app.toast("Escribe un correo electrónico válido.", error=True)
            return
        account = app.demo_accounts.get(email)
        if not account or not verify_password(password, account):
            app.toast(
                "Datos incorrectos. Usa la cuenta de muestra de esta pantalla.",
                error=True,
            )
            return
        if not account.get("active", True):
            app.toast(
                "Esta cuenta está deshabilitada. Contacta al administrador.",
                error=True,
            )
            return
        app.current_user = account["name"]
        app.current_email = email
        app.remembered_email = email if self.remember_switch.active else ""
        self.go(account_destination(account))
        app.toast(f"¡Hola, {app.current_user}! Acceso de demostración.", success=True)


class SignupScreen(AuthShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        body = auto_column(10, (20, 0, 20, 14))
        body.add_widget(
            txt(
                "Tu próxima parada\nempieza aquí.",
                28,
                C.NAVY,
                True,
                height=72,
                valign="top",
            )
        )
        self.name_field = input_field("Nombre completo", "", "account-outline")
        self.name_field.field.hint_text = "¿Cómo te llamas?"
        body.add_widget(self.name_field)
        self.email_field = input_field("Correo electrónico", "", "email-outline")
        self.email_field.field.hint_text = "tu@correo.com"
        self.email_field.field.input_type = "mail"
        body.add_widget(self.email_field)
        self.phone_field = input_field("Celular", "", "phone-outline")
        self.phone_field.field.hint_text = "+593 99 123 4567"
        body.add_widget(self.phone_field)
        self.password_field = input_field("Contraseña", "", "lock-outline", True)
        self.password_field.field.hint_text = "Mínimo 8 caracteres"
        body.add_widget(self.password_field)
        body.add_widget(
            txt("Mínimo 8 caracteres, una mayúscula y un número.", 10, C.MUTED, height=16)
        )
        self.confirm_field = input_field(
            "Confirmar contraseña",
            "",
            "lock-check-outline",
            True,
        )
        self.confirm_field.field.hint_text = "Repite tu contraseña"
        body.add_widget(self.confirm_field)
        terms = row(height=42, spacing=8)
        self.terms_switch = Switch(
            active=False,
            size_hint=(None, None),
            size=(dp(42), dp(28)),
        )
        terms.add_widget(self.terms_switch)
        terms.add_widget(
            txt(
                "Acepto los términos y el uso de mis datos para esta demo.",
                10,
                C.MUTED,
                height=36,
            )
        )
        body.add_widget(terms)
        body.add_widget(
            notice(
                "Cuenta local",
                "La cuenta se conserva en este dispositivo y no se sincroniza.",
                "information-outline",
            )
        )
        self.build(
            context_header(
                "Crea tu cuenta",
                "Regístrate para continuar.",
                back=lambda: self.go("welcome", "right"),
            ),
            body,
            "Crear cuenta",
            self.create_account,
            "¿Ya tienes cuenta? Inicia sesión",
            lambda: self.go("login"),
        )

    def create_account(self):
        app = MDApp.get_running_app()
        name = self.name_field.field.text.strip()
        email = self.email_field.field.text.strip().casefold()
        phone = self.phone_field.field.text.strip()
        password = self.password_field.field.text
        confirmation = self.confirm_field.field.text
        if not name or not phone:
            app.toast("Completa tu nombre y número de celular.", error=True)
            return
        if not valid_email(email):
            app.toast("Escribe un correo electrónico válido.", error=True)
            return
        if email in app.demo_accounts:
            app.toast("Esta cuenta ya existe. Inicia sesión con ella.", error=True)
            return
        if (
            len(password) < 8
            or not any(character.isupper() for character in password)
            or not any(character.isdigit() for character in password)
        ):
            app.toast(
                "Usa 8 caracteres como mínimo, una mayúscula y un número.",
                error=True,
            )
            return
        if password != confirmation:
            app.toast("Las contraseñas no coinciden.", error=True)
            return
        if not self.terms_switch.active:
            app.toast(
                "Acepta los términos para continuar con la demostración.",
                error=True,
            )
            return
        app.demo_accounts[email] = {
            **hash_password(password),
            "name": name,
            "phone": phone,
            "active": True,
            "roles": ["Conductor"],
            "default_role": "Conductor",
        }
        app.save_data()
        app.current_user = name
        app.current_email = email
        self.go("home")
        app.toast(f"Cuenta de demostración creada. ¡Bienvenido, {name}!", success=True)


class RecoveryScreen(AuthShell):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        body = auto_column(12, (20, 8, 20, 16))
        symbol = Surface(
            orientation="horizontal",
            bg_color=C.LIGHT,
            radius=dp(24),
            size_hint=(None, None),
            size=(dp(80), dp(80)),
            padding=dp(22),
        )
        symbol.add_widget(icon("key-outline", C.BLUE, 35))
        body.add_widget(symbol)
        body.add_widget(txt("Volvamos al camino.", 25, C.NAVY, True, height=40))
        body.add_widget(
            txt(
                "Escribe el correo asociado a tu cuenta. Esta demo no está conectada a un servicio de correo.",
                14,
                C.MUTED,
                height=64,
                valign="top",
            )
        )
        self.email_field = input_field(
            "Correo electrónico",
            "",
            "email-outline",
            active=True,
        )
        self.email_field.field.hint_text = "tu@correo.com"
        self.email_field.field.input_type = "mail"
        body.add_widget(self.email_field)
        body.add_widget(
            notice(
                "Recuperación no conectada",
                "La solicitud se valida localmente; no se envía un enlace por correo.",
            )
        )
        help_card = Surface(
            orientation="horizontal",
            spacing=dp(10),
            padding=dp(14),
            bg_color=C.WHITE,
            radius=dp(16),
            size_hint_y=None,
            height=dp(78),
        )
        help_card.add_widget(icon("headset", C.BLUE, 25))
        copy = column(spacing=2)
        copy.add_widget(txt("¿Necesitas ayuda?", 13, C.NAVY, True))
        copy.add_widget(txt("soporte@parkingpro.co", 11, C.MUTED))
        help_card.add_widget(copy)
        help_card.add_widget(icon("chevron-right", C.MUTED, 18))
        body.add_widget(help_card)
        self.build(
            context_header("Recupera tu acceso", back=lambda: self.go("login", "right")),
            body,
            "Enviar enlace de recuperación",
            self.sent,
            "Volver a iniciar sesión",
            lambda: self.go("login", "right"),
        )

    def sent(self):
        app = MDApp.get_running_app()
        email = self.email_field.field.text.strip().casefold()
        if not valid_email(email):
            app.toast("Escribe un correo electrónico válido.", error=True)
            return
        if email not in app.demo_accounts:
            app.toast("No encontramos esa cuenta en esta demostración.", error=True)
            return
        app.toast("Solicitud de recuperación simulada. No se envió ningún correo.")
