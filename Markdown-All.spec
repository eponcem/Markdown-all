# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

# 1. Datas necesarias (minimas y exactas)
datas = [
    ("assets/md_logo.ico", "assets"),
    ("assets/md_logo.png", "assets"),
]
datas += collect_data_files("magika")
datas += collect_data_files("markitdown")
datas += collect_data_files("pymupdf4llm")

# Solo los 3 modelos ONNX activos que usa pymupdf.layout por defecto (ahorra ~39 MB y ~98 archivos)
_pymupdf_layout_keep = {
    "global_config.yaml",
    "layout_rf2.4.1+imf1.onnx",
    "layout_rf2.4.1+imf1.yaml",
    "feature_imf1.onnx",
    "table_grid_model_v4_ep.onnx",
}
for src, dst in collect_data_files("pymupdf"):
    norm_dst = dst.replace("\\", "/").lower()
    fname = Path(src).name.lower()
    if "mupdf-devel" in norm_dst:
        continue
    if "layout" in norm_dst and fname in _pymupdf_layout_keep:
        datas.append((src, dst))

# 2. Binaries nativos necesarios
binaries = []
binaries += collect_dynamic_libs("pymupdf")
binaries += collect_dynamic_libs("onnxruntime")

# 3. Submodulos necesarios
_excluded_md_submods = (
    "azure",
    "youtube",
    "audio",
    "wikipedia",
    "bing_serp",
)
hiddenimports = [
    m
    for m in collect_submodules("markitdown")
    if not any(tok in m.lower() for tok in _excluded_md_submods)
]
hiddenimports += collect_submodules("magika")
hiddenimports += collect_submodules("pymupdf4llm")
hiddenimports += collect_submodules("pymupdf.layout")
hiddenimports += [
    "pymupdf",
    "onnxruntime",
    "onnxruntime.capi._pybind_state",
    "mammoth",
    "openpyxl",
    "xlrd",
    "pptx",
    "bs4",
    "markdownify",
    "lxml",
    "lxml.etree",
    "lxml.html",
    "PIL",
    "tabulate",
    "yaml",
    "networkx",
    "psutil",
]

excludes = [
    # Paquetes pesados no requeridos para conversion de archivos locales
    "speech_recognition",
    "pydub",
    "standard_aifc",
    "standard_chunk",
    "audioop",
    "pdfminer",
    "pdfplumber",
    "pypdfium2",
    "pypdfium2_raw",
    "azure",
    "azure.core",
    "azure.identity",
    "azure.ai",
    "msal",
    "msal_extensions",
    "cryptography",
    "jwt",
    "youtube_transcript_api",
    "onnxruntime.tools",
    "onnxruntime.transformers",
    "onnxruntime.quantization",
    "tzdata",
    "matplotlib",
    "scipy",
    "IPython",
    "pytest",
    # Modulos de PySide6 no utilizados
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.QtQuickControls2",
    "PySide6.QtQml",
    "PySide6.QtQmlModels",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtDesigner",
    "PySide6.QtHelp",
    "PySide6.QtSql",
    "PySide6.QtTest",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtNetwork",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtPositioning",
    "PySide6.QtWebChannel",
    "PySide6.QtCharts",
    "PySide6.QtVirtualKeyboard",
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=1,
)

# 4. Filtrado fino post-Analysis para eliminar DLLs y archivos redundantes
_drop_binary_substrings = (
    "opengl32sw.dll",
    "qt6quick",
    "qt6qml",
    "qt6pdf",
    "qt6opengl",
    "qt6network",
    "qt6virtualkeyboard",
    "qtnetwork.pyd",
    "qdirect2d.dll",
    "pyside6/plugins/tls/",
    "pyside6/plugins/networkinformation/",
    "pyside6/plugins/generic/",
    "pyside6/plugins/imageformats/qtiff.dll",
    "pyside6/plugins/imageformats/qwebp.dll",
    "pyside6/plugins/imageformats/qgif.dll",
    "pymupdf/mupdf-devel/",
)

def _keep_binary(entry):
    name = entry[0].replace("\\", "/").lower()
    return not any(tok in name for tok in _drop_binary_substrings)

def _keep_data(entry):
    name = entry[0].replace("\\", "/").lower()
    if name.startswith("tzdata/"):
        return False
    if name.startswith("pymupdf/mupdf-devel/"):
        return False
    if name.startswith("pyside6/translations/"):
        return name.endswith("qtbase_es.qm")
    if name.startswith("onnxruntime/thirdpartynotices"):
        return False
    return True

a.binaries = [b for b in a.binaries if _keep_binary(b)]
a.datas = [d for d in a.datas if _keep_data(d)]

pyz = PYZ(a.pure)

# Pantalla de bienvenida instantanea nativa (aparece en ~0.1s antes de descomprimir)
splash = Splash(
    "assets/splash.png",
    binaries=a.binaries,
    datas=a.datas,
    text_pos=None,
    minify_script=True,
    always_on_top=True,
)

exe = EXE(
    pyz,
    a.scripts,
    splash,
    splash.binaries,
    a.binaries,
    a.datas,
    [],
    name="Markdown-All",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=["assets/md_logo.ico"],
)
