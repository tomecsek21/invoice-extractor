# Invoice Extractor - SharePoint PDF

Desktopova aplikacia na extrahovanie udajov z PDF faktur ulozemych ako prilohy v SharePoint 2013 liste.

## Funkcionalita

- Pripojenie na SharePoint 2013 On-Premises cez Windows SSO (NTLM/Kerberos)
- Stahovanie PDF priloh zo SharePoint listu
- Extrakcia udajov z faktur: cislo faktury, suma bez DPH, suma s DPH
- Podpora elektrickych PDF (s textom) aj skenovanych PDF (OCR)
- Jazyky: slovencina, madarcina, cestina, anglictina, polstina, nemcina
- Kategorizacia: Standard vs Stravovanie (ovplyvnuje "Suma na uctovanie")
- Export do Excel suboru

## Poziadavky

### Pre vyvoj (spustenie z Pythonu)

1. Python 3.9+
2. Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki
   - Pri instalacii zvolte jazyky: Slovak, Hungarian, Czech, Polish, German
3. Poppler: https://github.com/oschwartz10612/poppler-windows/releases
   - Rozbalte do `C:\poppler` alebo pridajte do PATH

### Instalacia zavislosti

```bash
pip install -r requirements.txt
```

### Spustenie

```bash
python main.py
```

## Pouzitie

### 1. Pripojenie na SharePoint

1. Zadajte URL SharePoint listu do pola "SharePoint URL"
   - Format: `https://server.company.com/sites/SiteName/Lists/NazovListu`
   - Alebo: `https://server.company.com/SiteName/NazovListu`
2. Kliknite "Pripojit cez SSO (Windows)" - automaticke prihlasenie cez firemny ucet
3. Ak SSO nefunguje: vyplnte domenu, meno a heslo a kliknite "Pripojit cez NTLM"

### 2. Spracovanie faktur

1. Kliknite "Nacitat faktury zo SharePointu"
2. V tabulke sa zobrazia najdene PDF prilohy
3. Nastavte kategoriu pre kazdu fakturu (dvojklik na stlpec "Kategoria")
4. Kliknite "Spracovat PDF" - extrahuju sa udaje z kazdeho PDF
5. Skontrolujte vysledky v tabulke

### 3. Export do Excel

1. Kliknite "Exportovat do Excel"
2. Zvolte miesto ulozenia
3. Excel sa automaticky otvori

## Logika uctovania

| Kategoria     | Suma na uctovanie | Poznamka                          |
|---------------|--------------------|------------------------------------|
| Standard      | Suma bez DPH       | (prazdne)                         |
| Stravovanie   | Suma bez DPH       | Stravovanie - uctovane bez DPH    |

## Struktura Excel vystupu

| Cislo faktury | Suma bez DPH | Suma s DPH | Suma na uctovanie | Kategoria | Poznamka | Zdrojovy subor |

## Build .exe (PyInstaller)

```bash
pip install pyinstaller
pyinstaller build.spec
```

Vysledny subor: `dist/InvoiceExtractor.exe`

**Poznamka:** Pred buildom upravte cesty v `build.spec` podla vasej instalacie Tesseract a Poppler.

## Konfiguracia

Konfiguracie sa ukladaju do: `%APPDATA%\InvoiceExtractor\`

- `config.json` - posledna SharePoint URL, prihlasovacie udaje (bez hesla)
- `categories.json` - zapamatane kategorie podla cisla faktury

## Riesenie problemov

### SSO nefunguje
- Skontrolujte ci ste prihlaseni do Windows domeny
- Skuste NTLM prihlasenie s domenou\meno + heslo

### OCR nefunguje
- Skontrolujte ci je Tesseract nainstalovany: `tesseract --version`
- Skontrolujte ci je Poppler nainstalovany a v PATH
- V aplikacii skontrolujte "OCR status" na karte Pripojenie

### SharePoint chyba 401
- Nemate opravnenie na pristup k danemu listu
- Skontaktujte SharePoint administratora

### SharePoint chyba 404
- Nespravna URL - skontrolujte nazov listu
- Skuste otvorit URL priamo v prehliadaci
