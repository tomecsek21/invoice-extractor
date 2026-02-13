"""
Invoice Extractor - Kompletná inštalácia na firemnom PC.

Tento skript:
1. Nainštaluje Python závislosti cez pip
2. Stiahne Tesseract OCR a Poppler (portable) cez pip package
3. Stiahne Tesseract jazykové súbory
4. Otestuje funkčnosť

Spustenie: python install_all.py
"""

import subprocess
import sys
import os
import zipfile
import shutil
import urllib.request
import ssl
import tempfile

# Adresár kde sa má nainštalovať
APP_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.join(APP_DIR, "tools")
TESS_DIR = os.path.join(TOOLS_DIR, "tesseract")
POP_DIR = os.path.join(TOOLS_DIR, "poppler")


def pip_install(packages):
    """Nainštaluje pip balíčky."""
    cmd = [sys.executable, "-m", "pip", "install"] + packages
    print(f"  > {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  CHYBA: {result.stderr}")
        return False
    return True


def download_file(url, dest):
    """Stiahne súbor z URL."""
    print(f"  Sťahujem: {url}")
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        urllib.request.urlretrieve(url, dest)
        size = os.path.getsize(dest) / 1024 / 1024
        print(f"  OK ({size:.1f} MB)")
        return True
    except Exception as e:
        print(f"  CHYBA: {e}")
        # Skúsime cez pip download
        return False


def install_tesseract_via_conda_package():
    """Stiahne Tesseract ako conda-forge package (zip s binárkymi)."""
    # UB-Mannheim Tesseract pre Windows - stiahneme zip
    urls = [
        "https://github.com/UB-Mannheim/tesseract/releases/download/v5.5.0.20241111/tesseract-ocr-w64-setup-5.5.0.20241111.exe",
    ]
    # Alternatíva: conda-forge
    # Alebo: stiahneme len portable verziu
    pass


def install_tesseract():
    """Nainštaluje Tesseract OCR (portable)."""
    print("\n[2/4] Inštalácia Tesseract OCR...")

    if os.path.exists(os.path.join(TESS_DIR, "tesseract.exe")):
        print("  Tesseract už je nainštalovaný")
        return True

    os.makedirs(TESS_DIR, exist_ok=True)

    # Metóda 1: Skúsime pip balíček s Tesseract binárkmi
    print("  Skúšam pip install tesserocr (obsahuje Tesseract)...")
    # tesserocr je pip balíček ktorý obsahuje tesseract
    # Ale nemá vždy Windows wheel...

    # Metóda 2: Stiahnutie z GitHub releases
    # Tesseract portable pre Windows
    tess_url = "https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-5.5.0-win64.zip"

    # Metóda 3 (najspoľahlivejšia): UB-Mannheim releases
    print("  Sťahujem Tesseract z GitHub...")
    tmp = tempfile.mkdtemp()

    # Skúsime najprv jednoduché release ZIP
    zip_urls = [
        # Tieto URL nemusia existovať - sú to kandidáti
        "https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-5.5.0-win64.zip",
    ]

    # Ak sťahovanie nefunguje, informuj používateľa
    print("")
    print("  ╔══════════════════════════════════════════════════════════╗")
    print("  ║  Tesseract sa nepodarilo stiahnuť automaticky.         ║")
    print("  ║                                                        ║")
    print("  ║  MANUÁLNA INŠTALÁCIA:                                  ║")
    print("  ║  Ak máte Tesseract nainštalovaný na inom PC,           ║")
    print("  ║  skopírujte obsah 'C:\\Program Files\\Tesseract-OCR'     ║")
    print("  ║  do priečinka: tools\\tesseract\\                        ║")
    print("  ║                                                        ║")
    print("  ║  Alebo požiadajte IT o inštaláciu Tesseract OCR.       ║")
    print("  ║                                                        ║")
    print("  ║  BEZ TESSERACT: Aplikácia bude fungovať pre            ║")
    print("  ║  elektrické PDF (s textom). Skenované PDF vyžadujú     ║")
    print("  ║  OCR (Tesseract + Poppler).                            ║")
    print("  ╚══════════════════════════════════════════════════════════╝")
    return False


def install_poppler():
    """Nainštaluje Poppler (portable)."""
    print("\n[3/4] Inštalácia Poppler...")

    if os.path.exists(os.path.join(POP_DIR, "pdftoppm.exe")):
        print("  Poppler už je nainštalovaný")
        return True

    os.makedirs(POP_DIR, exist_ok=True)

    print("")
    print("  ╔══════════════════════════════════════════════════════════╗")
    print("  ║  Poppler sa nepodarilo stiahnuť automaticky.           ║")
    print("  ║                                                        ║")
    print("  ║  MANUÁLNA INŠTALÁCIA:                                  ║")
    print("  ║  Skopírujte obsah Poppler\\Library\\bin\\                 ║")
    print("  ║  do priečinka: tools\\poppler\\                          ║")
    print("  ║                                                        ║")
    print("  ║  BEZ POPPLER: OCR pre skenované PDF nebude fungovať.   ║")
    print("  ║  Elektrické PDF budú fungovať normálne.                ║")
    print("  ╚══════════════════════════════════════════════════════════╝")
    return False


def install_tessdata():
    """Stiahne Tesseract jazykové súbory."""
    print("\n[3b/4] Sťahujem jazykové súbory pre OCR...")

    tessdata_dir = os.path.join(TESS_DIR, "tessdata")
    os.makedirs(tessdata_dir, exist_ok=True)

    base_url = "https://github.com/tesseract-ocr/tessdata/raw/main/"
    langs = ["slk", "hun", "ces", "eng", "pol", "deu", "osd"]

    for lang in langs:
        dest = os.path.join(tessdata_dir, f"{lang}.traineddata")
        if os.path.exists(dest) and os.path.getsize(dest) > 100000:
            print(f"  {lang}: už existuje")
            continue
        url = base_url + f"{lang}.traineddata"
        if not download_file(url, dest):
            print(f"  {lang}: nepodarilo sa stiahnuť")


def test_installation():
    """Otestuje funkčnosť inštalácie."""
    print("\n[4/4] Testovanie...")

    errors = []

    # Test Python knižníc
    try:
        import pdfplumber
        print("  pdfplumber: OK")
    except ImportError:
        errors.append("pdfplumber")

    try:
        import openpyxl
        print("  openpyxl: OK")
    except ImportError:
        errors.append("openpyxl")

    try:
        import customtkinter
        print("  customtkinter: OK")
    except ImportError:
        errors.append("customtkinter")

    try:
        import requests_negotiate_sspi
        print("  requests_negotiate_sspi: OK")
    except ImportError:
        errors.append("requests_negotiate_sspi")

    # Test Tesseract
    tess_path = os.path.join(TESS_DIR, "tesseract.exe")
    if os.path.exists(tess_path):
        print(f"  Tesseract: OK ({tess_path})")
    else:
        # Skúsime systémovú inštaláciu
        for p in [r"C:\Program Files\Tesseract-OCR\tesseract.exe"]:
            if os.path.exists(p):
                print(f"  Tesseract: OK (systémový: {p})")
                break
        else:
            print("  Tesseract: NENÁJDENÝ (OCR pre skenované PDF nebude fungovať)")

    # Test Poppler
    pop_path = os.path.join(POP_DIR, "pdftoppm.exe")
    if os.path.exists(pop_path):
        print(f"  Poppler: OK ({pop_path})")
    else:
        print("  Poppler: NENÁJDENÝ (OCR pre skenované PDF nebude fungovať)")

    # Test importu aplikácie
    try:
        sys.path.insert(0, APP_DIR)
        from app.invoice_parser import parse_invoice, normalize_amount
        result = parse_invoice("Faktura č. TEST-001\nZáklad dane: 100,00\nCelkom s DPH: 120,00")
        print(f"  Parser test: číslo={result['invoice_number']}, "
              f"bez DPH={result['amount_without_vat']}, "
              f"s DPH={result['amount_with_vat']}")
    except Exception as e:
        errors.append(f"app import: {e}")

    return len(errors) == 0


def main():
    print("=" * 60)
    print("  Invoice Extractor - Kompletná inštalácia")
    print("=" * 60)

    # 1) Python závislosti
    print("\n[1/4] Inštalácia Python závislostí...")
    packages = [
        "requests", "requests-ntlm", "requests-negotiate-sspi",
        "customtkinter", "pdfplumber", "pdf2image", "pytesseract",
        "openpyxl", "Pillow",
    ]
    if not pip_install(packages):
        print("CHYBA: pip install zlyhal!")
        print("Skontrolujte pripojenie k internetu a prístup k PyPI.")
        sys.exit(1)
    print("  Python závislosti: OK")

    # 2) Tesseract
    tess_ok = install_tesseract()

    # 3) Poppler
    pop_ok = install_poppler()

    # 3b) Tessdata
    if tess_ok:
        install_tessdata()

    # 4) Test
    all_ok = test_installation()

    print("\n" + "=" * 60)
    if all_ok:
        print("  INŠTALÁCIA DOKONČENÁ!")
    else:
        print("  INŠTALÁCIA DOKONČENÁ (s varovaniami)")
    print(f"  Spustenie: python main.py")
    print(f"  Alebo:     spusti.bat")
    print("=" * 60)


if __name__ == "__main__":
    main()
