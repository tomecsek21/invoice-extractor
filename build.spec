# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file pre Invoice Extractor.

Spustenie: pyinstaller build.spec

Prerekvizity:
- Tesseract OCR nainstalovany (C:\Program Files\Tesseract-OCR)
- Poppler nainstalovany
"""

import os
import sys
import glob as glob_module
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# ── Cesty k externým nástrojom ──
TESSERACT_DIR = r"C:\Program Files\Tesseract-OCR"

# Poppler - hľadaj automaticky
POPPLER_DIR = None
home = os.path.expanduser("~")
for candidate in [
    os.path.join(home, "Poppler"),
    r"C:\poppler",
    r"C:\Program Files\poppler",
]:
    if os.path.isdir(candidate):
        # Hľadaj podadresár s Library/bin
        for entry in os.listdir(candidate):
            bin_path = os.path.join(candidate, entry, "Library", "bin")
            if os.path.exists(bin_path):
                POPPLER_DIR = os.path.join(candidate, entry)
                break
        if not POPPLER_DIR:
            lib_bin = os.path.join(candidate, "Library", "bin")
            if os.path.exists(lib_bin):
                POPPLER_DIR = candidate
        if POPPLER_DIR:
            break

print(f"Tesseract: {TESSERACT_DIR}")
print(f"Poppler: {POPPLER_DIR}")

# ── Zber dát ──
datas = []
datas += collect_data_files("customtkinter")

# Tesseract exe + DLLs
tesseract_exe = os.path.join(TESSERACT_DIR, "tesseract.exe")
if os.path.exists(tesseract_exe):
    # Pridaj tesseract.exe a všetky DLL v tom istom adresári
    for f in glob_module.glob(os.path.join(TESSERACT_DIR, "*.exe")):
        datas.append((f, "tesseract"))
    for f in glob_module.glob(os.path.join(TESSERACT_DIR, "*.dll")):
        datas.append((f, "tesseract"))

# Tessdata - jazykové súbory
tessdata_path = os.path.join(TESSERACT_DIR, "tessdata")
if os.path.exists(tessdata_path):
    for f in glob_module.glob(os.path.join(tessdata_path, "*.traineddata")):
        datas.append((f, os.path.join("tesseract", "tessdata")))

# Poppler binaries
if POPPLER_DIR:
    poppler_bin = os.path.join(POPPLER_DIR, "Library", "bin")
    if not os.path.exists(poppler_bin):
        poppler_bin = os.path.join(POPPLER_DIR, "bin")
    if os.path.exists(poppler_bin):
        for f in glob_module.glob(os.path.join(poppler_bin, "*")):
            datas.append((f, os.path.join("poppler", "bin")))

print(f"Data files: {len(datas)}")

# ── Hidden imports ──
hiddenimports = [
    "requests_ntlm",
    "requests_negotiate_sspi",
    "sspilib",
    "sspilib._text",
    "pdfplumber",
    "pdfminer",
    "pdfminer.high_level",
    "pytesseract",
    "pdf2image",
    "openpyxl",
    "PIL",
    "PIL._tkinter_finder",
    "customtkinter",
    "darkdetect",
]
hiddenimports += collect_submodules("customtkinter")
hiddenimports += collect_submodules("pdfminer")

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="InvoiceExtractor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # GUI aplikácia bez konzoly
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
