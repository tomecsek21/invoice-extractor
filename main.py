"""
Invoice Extractor - SharePoint PDF
Desktopová aplikácia na extrahovanie údajov z PDF faktúr zo SharePoint 2013.
"""

import sys
import os
import logging
import warnings

# Potlačenie SSL warnings pre interné servery
warnings.filterwarnings("ignore", message="Unverified HTTPS request")
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Logging
LOG_DIR = os.path.join(os.getenv("APPDATA", "."), "InvoiceExtractor")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "app.log"), encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def main():
    logger.info("Spúšťam Invoice Extractor...")

    try:
        from app.gui import InvoiceExtractorApp

        app = InvoiceExtractorApp()
        app.mainloop()

    except Exception as e:
        logger.exception(f"Kritická chyba: {e}")
        # Zobraz chybové hlásenie aj bez GUI
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "Invoice Extractor - Chyba",
                f"Aplikácia sa nepodarila spustiť:\n\n{e}\n\n"
                f"Skontrolujte log v:\n{LOG_DIR}"
            )
            root.destroy()
        except Exception:
            print(f"KRITICKÁ CHYBA: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
