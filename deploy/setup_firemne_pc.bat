@echo off
chcp 65001 >nul
echo ============================================
echo  Invoice Extractor - Instalacia
echo ============================================
echo.

cd /d "%~dp0"

echo [1/3] Instalujem Python kniznice...
pip install requests requests-ntlm requests-negotiate-sspi customtkinter pdfplumber pdf2image pytesseract openpyxl Pillow
if errorlevel 1 (
    echo CHYBA: pip install zlyhal!
    echo Skontrolujte ci mate Python a pip v PATH.
    pause
    exit /b 1
)

echo.
echo [2/3] Overujem Tesseract a Poppler...
if exist "%~dp0tools\tesseract\tesseract.exe" (
    echo Tesseract: OK (v priecinku tools\tesseract)
) else (
    echo VAROVANIE: Tesseract nenajdeny v tools\tesseract
    echo OCR pre skenovane PDF nebude fungovat.
    echo Elektricke PDF budu fungovat normalne.
)

if exist "%~dp0tools\poppler\pdftoppm.exe" (
    echo Poppler: OK (v priecinku tools\poppler)
) else (
    echo VAROVANIE: Poppler nenajdeny v tools\poppler
    echo OCR pre skenovane PDF nebude fungovat.
)

echo.
echo [3/3] Testujem spustenie...
python -c "from app.gui import InvoiceExtractorApp; print('Import OK')" 2>&1
if errorlevel 1 (
    echo CHYBA: Aplikacia sa nepodarila importovat!
    pause
    exit /b 1
)

echo.
echo ============================================
echo  Instalacia dokoncena!
echo  Spustenie: python main.py
echo  alebo: dvojklik na spusti.bat
echo ============================================
pause
