"""Persistencia local de los datos de Parkquito Pro."""

import copy
import hashlib
import hmac
import json
import secrets
import sqlite3
import tempfile
from pathlib import Path

STATE_VERSION = 1
PASSWORD_ITERATIONS = 310_000


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )
    return {"password_salt": salt.hex(), "password_hash": digest.hex()}


def verify_password(password, account):
    try:
        salt = bytes.fromhex(account["password_salt"])
        expected = bytes.fromhex(account["password_hash"])
    except (KeyError, TypeError, ValueError):
        return False
    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )
    return hmac.compare_digest(actual, expected)


def hash_password_change(account, current_password, new_password, confirmation):
    if not verify_password(current_password, account):
        raise ValueError("La contraseña actual no es correcta.")
    if (
        len(new_password) < 8
        or not any(character.isupper() for character in new_password)
        or not any(character.isdigit() for character in new_password)
    ):
        raise ValueError("Usa 8 caracteres como mínimo, una mayúscula y un número.")
    if new_password != confirmation:
        raise ValueError("Las contraseñas nuevas no coinciden.")
    if new_password == current_password:
        raise ValueError("La nueva contraseña debe ser diferente.")
    return hash_password(new_password)


def load_state(path, defaults):
    path = Path(path)
    if not path.exists():
        return copy.deepcopy(defaults)

    with path.open(encoding="utf-8") as state_file:
        state = json.load(state_file)
    if not isinstance(state, dict) or state.get("_version") != STATE_VERSION:
        raise ValueError(f"Formato de datos locales no compatible: {path}")

    expected_types = {
        "parkings": list,
        "operator_reservations": list,
        "vehicles": list,
        "demo_accounts": dict,
        "dark_mode": bool,
        "parking_catalog_version": int,
    }
    data = {}
    for key, expected_type in expected_types.items():
        default = False if key == "dark_mode" else None
        value = state.get(key, defaults.get(key, default))
        if not isinstance(value, expected_type):
            raise ValueError(f"El dato local '{key}' no es válido: {path}")
        data[key] = value
    operator_parking_name = state.get("operator_parking_name")
    if not isinstance(operator_parking_name, str):
        raise ValueError(f"La asignación del operador no es válida: {path}")
    data["operator_parking_name"] = operator_parking_name
    return data


def save_state(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"_version": STATE_VERSION, **state}
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        suffix=".tmp",
        delete=False,
    ) as state_file:
        temporary_path = Path(state_file.name)
        json.dump(payload, state_file, ensure_ascii=False, indent=2)
        state_file.flush()
    temporary_path.replace(path)


def sqlite_load_state(path, defaults):
    path = Path(path)
    if not path.exists():
        return copy.deepcopy(defaults)

    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS app_state "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        data = {}
        for key, expected_type in {
            "parkings": list,
            "operator_reservations": list,
            "vehicles": list,
            "demo_accounts": dict,
            "payments": list,
            "notifications": list,
            "dark_mode": bool,
            "parking_catalog_version": int,
        }.items():
            row = connection.execute(
                "SELECT value FROM app_state WHERE key = ?", (key,)
            ).fetchone()
            fallback = False if key == "dark_mode" else []
            value = json.loads(row[0]) if row else copy.deepcopy(
                defaults.get(key, fallback)
            )
            if not isinstance(value, expected_type):
                raise ValueError(f"El dato SQLite '{key}' no es válido: {path}")
            data[key] = value

        row = connection.execute(
            "SELECT value FROM app_state WHERE key = 'operator_parking_name'"
        ).fetchone()
        operator_parking_name = (
            json.loads(row[0]) if row else defaults["operator_parking_name"]
        )
        if not isinstance(operator_parking_name, str):
            raise ValueError(f"La asignación del operador no es válida: {path}")
        data["operator_parking_name"] = operator_parking_name
    finally:
        connection.close()
    return data


def sqlite_save_state(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS app_state "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        for key, value in state.items():
            connection.execute(
                "INSERT INTO app_state (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, json.dumps(value, ensure_ascii=False)),
            )
        connection.commit()
    finally:
        connection.close()
