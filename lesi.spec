# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve()

# Use optimized build_assets/ if prepared by scripts/prepare_build_assets.py, else fall back to .assets/
assets_src = ROOT / "build_assets" if (ROOT / "build_assets").exists() else (ROOT / ".assets")

datas = [
    (str(assets_src), ".assets"),
    (str(ROOT / "docs" / "faq"), "docs/faq"),
]
datas += collect_data_files("googleapiclient")
datas += collect_data_files("pillow_heif")

hiddenimports = [
    "pillow_heif",
    "send2trash",
    "shiboken6",
    "googleapiclient.discovery",
    "googleapiclient.http",
    "google_auth_oauthlib.flow",
    "google.auth.transport.requests",
    "google.oauth2.credentials",
]
hiddenimports += collect_submodules("googleapiclient")

icon_path = ROOT / ".assets" / "favicon.ico"

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "customtkinter",
        "matplotlib",
        "numpy",
        "scipy",
        "pandas",
        "pytest",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="LESI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon_path) if icon_path.exists() else None,
)
