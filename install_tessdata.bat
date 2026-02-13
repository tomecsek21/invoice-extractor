@echo off
:: Tento skript stiahne jazykove subory pre Tesseract OCR
:: Spustit ako ADMINISTRATOR!

echo ============================================
echo  Instalacia Tesseract jazykovych suborov
echo ============================================
echo.

set TESSDATA="C:\Program Files\Tesseract-OCR\tessdata"

if not exist %TESSDATA% (
    echo CHYBA: Tesseract nie je nainstalovany!
    echo Stiahnite ho z: https://github.com/UB-Mannheim/tesseract/wiki
    pause
    exit /b 1
)

echo Stahujem jazykove subory...
echo.

set BASE_URL=https://github.com/tesseract-ocr/tessdata/raw/main

for %%L in (slk hun ces eng pol deu) do (
    if exist %TESSDATA%\%%L.traineddata (
        echo %%L: uz existuje - preskakujem
    ) else (
        echo Stahujem %%L...
        powershell -Command "Invoke-WebRequest -Uri '%BASE_URL%/%%L.traineddata' -OutFile '%TESSDATA%\%%L.traineddata'" 2>nul
        if exist %TESSDATA%\%%L.traineddata (
            echo %%L: OK
        ) else (
            echo %%L: ZLYHALO - stiahnite manualne z %BASE_URL%/%%L.traineddata
        )
    )
)

echo.
echo Hotovo! Nainstalovane jazyky:
tesseract --list-langs 2>&1
echo.
pause
