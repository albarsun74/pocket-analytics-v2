[app]
title = Pocket Analytics
package.name = pocketanalytics
package.domain = org.pocketanalytics.app
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,csv,db
version = 0.1
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
