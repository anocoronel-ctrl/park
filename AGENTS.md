# Parkquito Pro — KivyMD

This repository contains the mobile application implemented with Python and KivyMD.

## Project structure

- `main.py`: app entry point, screen manager, shared app state, and persistence calls.
- `parkquito/`: access, driver, administrator, and operator screens and workflows.
- `assets/`: images and fonts used by the mobile UI.
- `tests/`: Python tests.
- `requirements.txt`: desktop Python dependencies.
- `buildozer.spec`: Android packaging configuration.

Keep UI and app behavior in the KivyMD code. Do not add a separate web frontend
or web build dependencies unless explicitly requested.

## Run and package

Run on desktop with `python main.py`. Build the Android APK with Buildozer on a
supported Linux environment using `buildozer android debug`.
