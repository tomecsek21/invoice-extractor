@echo off
echo ============================================
echo  Building InvoiceExtractor.exe
echo ============================================
echo.

cd /d "%~dp0"

echo Cleaning previous build...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul

echo.
echo Building with PyInstaller...
pyinstaller build.spec --clean --noconfirm

echo.
if exist "dist\InvoiceExtractor.exe" (
    echo ============================================
    echo  BUILD USPESNY!
    echo  Subor: dist\InvoiceExtractor.exe
    for %%A in ("dist\InvoiceExtractor.exe") do echo  Velkost: %%~zA bytes
    echo ============================================
) else (
    echo ============================================
    echo  BUILD ZLYHAL!
    echo  Skontrolujte chybove hlasky vyssie.
    echo ============================================
)

echo.
pause
