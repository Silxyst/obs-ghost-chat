# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for OBS Ghost Chat (onefile).

Sizing notes
------------
QtWebEngine dominates this bundle. PyInstaller's official PySide6 hooks already
collect everything QtWebEngine needs at runtime (QtWebEngineProcess helper,
icudtl.dat, resources.pak, Qt DLLs, ...). Do NOT use
``collect_all('PySide6.QtWebEngineCore')`` here: that helper grabs the whole
PySide6 package and pulled in ~88 MB of devtools/debug .pak files plus dozens of
Qt modules the app never imports.
"""
import shutil

# Only these locale packs are shipped. QtWebEngine falls back to en-US.
KEEP_LOCALES = {"en-US.pak", "pt-BR.pak"}

datas = [("assets", "assets")]
binaries = []
hiddenimports = ["PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineCore"]

# Submodules/Qt features the application never imports. Without this list the
# transitive PySide6 dependency graph drags in 3D/Charts/PDF/Location/etc.
excludes = [
    "PySide6.Qt3DAnimation", "PySide6.Qt3DCore", "PySide6.Qt3DExtras",
    "PySide6.Qt3DInput", "PySide6.Qt3DLogic", "PySide6.Qt3DRender",
    "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtGraphs",
    "PySide6.QtLocation", "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets",
    "PySide6.QtNfc", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtPositioning", "PySide6.QtQuick3D", "PySide6.QtSensors",
    "PySide6.QtSerialPort", "PySide6.QtSql", "PySide6.QtTest",
    "PySide6.QtWebSockets", "PySide6.QtDesigner", "PySide6.QtHelp",
    "pytest", "setuptools", "pip",
]

a = Analysis(
    ["chat_overlay.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)


def _normalize(path: str) -> str:
    return str(path).replace("/", "\\").lower()


def _drop_data(src, dst) -> bool:
    """Return True when a collected data file should be removed."""
    name = _normalize(dst)
    # DevTools + debug-only resources are never used at runtime.
    if "devtools" in name or ".debug." in name:
        return True
    # Keep only the locale packs we actually ship.
    marker = "qtwebengine_locales\\"
    if marker in name:
        filename = str(dst).replace("/", "\\").rsplit("\\", 1)[-1]
        return filename not in KEEP_LOCALES
    return False


# PyInstaller stores datas as (src, dst, typecode) tuples. Preserve all fields.
a.datas = [entry for entry in a.datas if not _drop_data(entry[0], entry[1])]

# The excludes= list above drops Python modules, but PySide6 hooks still copy
# the matching Qt DLLs. These prefixes are never imported by the application
# nor by QtWebEngineCore (verified through its PE import table). Keep this
# denylist narrow: QtWebEngine itself needs Core, Gui, Network, Positioning,
# Qml, Quick, OpenGL, WebChannel and the QmlMeta/QmlModels helpers.
UNUSED_QT_DLL_PREFIXES = (
    "qt63d", "qt6charts", "qt6datavisualization", "qt6graphs",
    "qt6location", "qt6pdf", "qt6quick3d", "qt6sensors",
    "qt6serialport", "qt6test", "qt6designer", "qt6help", "qt6nfc",
)


def _drop_binary(name) -> bool:
    # a.binaries names include their destination folder (e.g. PySide6\Qt6Pdf.dll).
    filename = str(name).replace("\\", "/").rsplit("/", 1)[-1]
    return filename.lower().startswith(UNUSED_QT_DLL_PREFIXES)


a.binaries = [entry for entry in a.binaries if not _drop_binary(entry[0])]

pyz = PYZ(a.pure)

# UPX is optional: enable it only when the binary is available on the build
# machine. PyInstaller simply skips compression when UPX is not installed.
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="OBSGhostChat",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=bool(shutil.which("upx")),
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version="version_info.txt",
    icon=["assets/icon.ico"],
)
