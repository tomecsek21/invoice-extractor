import os
import sys
import logging

logger = logging.getLogger(__name__)

# Tesseract OCR jazyky pre podporované krajiny
OCR_LANGUAGES = "slk+hun+ces+eng+pol+deu"
MIN_TEXT_LENGTH = 50  # Pod touto hranicou sa použije OCR


def _get_app_dir():
    """Vráti adresár aplikácie (vedľa main.py alebo .exe)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_tesseract_path():
    """Nájde cestu k Tesseract executable."""
    # PyInstaller bundled
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
        path = os.path.join(base, "tesseract", "tesseract.exe")
        if os.path.exists(path):
            return path

    # Portable: tools/tesseract/ vedľa main.py
    app_dir = _get_app_dir()
    portable = os.path.join(app_dir, "tools", "tesseract", "tesseract.exe")
    if os.path.exists(portable):
        return portable

    # Štandardné inštalačné cesty na Windows
    for candidate in [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.join(os.getenv("LOCALAPPDATA", ""), "Programs", "Tesseract-OCR", "tesseract.exe"),
    ]:
        if os.path.exists(candidate):
            return candidate

    # V PATH
    return "tesseract"


def get_poppler_path():
    """Nájde cestu k Poppler bin adresáru (pre pdf2image)."""
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
        path = os.path.join(base, "poppler", "bin")
        if os.path.exists(path):
            return path

    # Portable: tools/poppler/ vedľa main.py
    app_dir = _get_app_dir()
    portable = os.path.join(app_dir, "tools", "poppler")
    if os.path.exists(portable) and os.path.exists(os.path.join(portable, "pdftoppm.exe")):
        return portable

    # Štandardné cesty
    home = os.path.expanduser("~")
    for candidate in [
        r"C:\Program Files\poppler\Library\bin",
        r"C:\poppler\bin",
        os.path.join(os.getenv("LOCALAPPDATA", ""), "poppler", "Library", "bin"),
        # Bežné používateľské inštalácie
        os.path.join(home, "Poppler", "poppler-24.08.0", "Library", "bin"),
        os.path.join(home, "poppler", "Library", "bin"),
    ]:
        if os.path.exists(candidate):
            return candidate

    # Hľadaj v home/Poppler/* ak existuje
    poppler_home = os.path.join(home, "Poppler")
    if os.path.isdir(poppler_home):
        for entry in os.listdir(poppler_home):
            candidate = os.path.join(poppler_home, entry, "Library", "bin")
            if os.path.exists(candidate):
                return candidate

    return None


def extract_text_from_pdf(pdf_path):
    """Extrahuje text z PDF súboru.

    Najprv skúsi priamu textovú extrakciu (pdfplumber).
    Ak je text príliš krátky (skenované PDF), použije OCR.

    Args:
        pdf_path: Cesta k PDF súboru.

    Returns:
        str: Extrahovaný text.

    Raises:
        Exception: Ak sa nepodarí extrahovať text žiadnym spôsobom.
    """
    text = _extract_text_pdfplumber(pdf_path)

    if text and len(text.strip()) >= MIN_TEXT_LENGTH:
        logger.info(f"Elektrické PDF: {os.path.basename(pdf_path)} ({len(text)} znakov)")
        return text

    logger.info(f"Text príliš krátky ({len(text.strip()) if text else 0} znakov), skúšam OCR...")
    ocr_text = _extract_text_ocr(pdf_path)

    if ocr_text and len(ocr_text.strip()) > 0:
        logger.info(f"OCR úspešné: {os.path.basename(pdf_path)} ({len(ocr_text)} znakov)")
        return ocr_text

    if text and len(text.strip()) > 0:
        logger.warning(f"OCR zlyhalo, používam krátky text z pdfplumber")
        return text

    raise Exception(f"Nepodarilo sa extrahovať text z {os.path.basename(pdf_path)}")


def _extract_text_pdfplumber(pdf_path):
    """Extrakcia textu cez pdfplumber."""
    try:
        import pdfplumber

        text_parts = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts)
    except Exception as e:
        logger.warning(f"pdfplumber chyba: {e}")
        return ""


def _extract_text_ocr(pdf_path):
    """OCR extrakcia cez Tesseract."""
    try:
        import pytesseract
        from pdf2image import convert_from_path
        from PIL import Image

        # Nastavenie ciest
        tesseract_path = get_tesseract_path()
        pytesseract.pytesseract.tesseract_cmd = tesseract_path

        poppler_path = get_poppler_path()

        # Konverzia PDF na obrázky
        convert_kwargs = {"dpi": 300}
        if poppler_path:
            convert_kwargs["poppler_path"] = poppler_path

        images = convert_from_path(pdf_path, **convert_kwargs)

        text_parts = []
        for i, img in enumerate(images):
            # Preprocessing: konverzia na grayscale pre lepšie OCR
            gray = img.convert("L")

            page_text = pytesseract.image_to_string(
                gray,
                lang=OCR_LANGUAGES,
                config="--psm 6"  # Assume uniform block of text
            )
            if page_text:
                text_parts.append(page_text)
            logger.debug(f"OCR strana {i+1}: {len(page_text)} znakov")

        return "\n".join(text_parts)

    except Exception as e:
        logger.warning(f"OCR chyba: {e}")
        return ""


def check_ocr_available():
    """Overí dostupnosť Tesseract a Poppler.

    Returns:
        dict s kľúčmi 'tesseract', 'poppler', 'languages' a ich statusom.
    """
    result = {"tesseract": False, "poppler": False, "languages": []}

    try:
        import pytesseract
        tesseract_path = get_tesseract_path()
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        langs = pytesseract.get_languages()
        result["tesseract"] = True
        result["languages"] = langs
    except Exception:
        pass

    poppler_path = get_poppler_path()
    if poppler_path and os.path.exists(poppler_path):
        result["poppler"] = True
    else:
        # Skúsime či je v PATH
        try:
            from pdf2image import convert_from_path
            result["poppler"] = True
        except Exception:
            pass

    return result
