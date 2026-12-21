# Parkquito Pro

Aplicación móvil de demostración para encontrar y administrar parqueaderos en
Quito, desarrollada con Python y KivyMD.

## Funciones

- Explorar parqueaderos, consultar disponibilidad y ver ubicaciones en el mapa.
- Filtrar resultados y consultar detalles de cada parqueadero.
- Gestionar vehículos, reservas, operadores y parqueaderos desde los perfiles
  correspondientes.
- Registrar pagos de demostración en efectivo o transferencia, con confirmación
  manual del operador. La aplicación no procesa dinero real.
- Guardar datos localmente en el dispositivo; no hay sincronización entre
  dispositivos ni backend.

Las ubicaciones añadidas recientemente y sus coordenadas son demostrativas y
aproximadas. Los mosaicos del mapa requieren conexión a Internet.

## Ejecutar en escritorio

Se recomienda Python 3.11. En Windows, desde la raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python .\main.py
```

En otros sistemas, activa el entorno virtual correspondiente y ejecuta:

```bash
python -m pip install -r requirements.txt
python main.py
```

## Ejecutar pruebas

```bash
python -m unittest discover -s tests
```

## Cuenta de demostración

- Correo: `sofia.martinez@example.com`
- Contraseña: `Parking2026`

Es una cuenta de muestra para uso local; no reutilices esta contraseña en otros
servicios.

## Crear APK Android

Buildozer debe ejecutarse en un entorno Linux compatible:

```bash
pip install buildozer
buildozer android debug
```

El APK se genera en `bin/`. La configuración de compilación está en
[`buildozer.spec`](./buildozer.spec).
El APK se compila solo para dispositivos ARM64 para reducir su tamaño; no es
compatible con dispositivos que admiten únicamente aplicaciones de 32 bits.

Las versiones compiladas también se publican en [Releases de GitHub](https://github.com/anocoronel-ctrl/park/releases/latest).

## Estructura

- `main.py`: inicio, navegación, estado y persistencia.
- `parkquito/`: pantallas y flujos de conductor, administrador y operador.
- `assets/`: imágenes e Inter, la familia tipográfica incluida con su licencia.
- `tests/`: pruebas automatizadas.
- `requirements.txt`: dependencias de escritorio.
