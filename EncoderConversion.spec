# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec для Encoder Conversion. Работает на macOS и Windows.

macOS: создаёт dist/EncoderConversion.app
Windows: создаёт dist/EncoderConversion/EncoderConversion.exe
"""

import sys
from pathlib import Path

block_cipher = None

_PROJECT_ROOT = Path(SPECPATH).resolve()
_ICON_MAC = str(_PROJECT_ROOT / "assets" / "icon.icns")
_ICON_WIN = str(_PROJECT_ROOT / "assets" / "icon.ico")
_ICON_PNG = str(_PROJECT_ROOT / "assets" / "icon.iconset" / "icon_512x512.png")

a = Analysis(
    ["run.py"],
    pathex=[],
    binaries=[],
    datas=[(_ICON_PNG, "assets")],
    hiddenimports=["charset_normalizer.md__mypyc"],
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "test",
        "unittest",
        "pydoc_data",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="EncoderConversion",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=_ICON_WIN if sys.platform.startswith("win") else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="EncoderConversion",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="EncoderConversion.app",
        icon=_ICON_MAC,
        bundle_identifier="com.encoderconversion.app",
        info_plist={
            "CFBundleName": "Encoder Conversion",
            "CFBundleDisplayName": "Encoder Conversion",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "10.13",
        },
    )
