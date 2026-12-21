[app]
title = Parkquito Pro
package.name = parkquitopro
package.domain = co.parkquito
source.dir = .
source.include_exts = py,png,jpg,jpeg,ttf,otf,kv,json
source.exclude_dirs = .git,node_modules,dist,tests,.vscode,.buildozer,bin,cache,__pycache__,.venv,.pytest_cache
version = 1.0.2
requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,kivy_garden.mapview==1.0.6,plyer==2.1.0
orientation = portrait
fullscreen = 0
android.api = 35
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.permissions = INTERNET, ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION
p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 1
