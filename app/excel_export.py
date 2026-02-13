import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def export_to_excel(invoices, output_path=None):
    """Exportuje extrahované údaje faktúr do Excel súboru.

    Args:
        invoices: list[dict] s kľúčmi:
            'invoice_number': str
            'amount_without_vat': float
            'amount_with_vat': float
            'category': str ('Štandard' alebo 'Stravovanie')
            'filename': str (názov PDF, voliteľné)
        output_path: Cesta k výstupnému Excel súboru.
                     Ak None, vytvorí sa v aktuálnom adresári.

    Returns:
        str: Cesta k vytvorenému Excel súboru.
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill, numbers

    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(os.getcwd(), f"faktury_export_{timestamp}.xlsx")

    wb = Workbook()
    ws = wb.active
    ws.title = "Faktúry"

    # --- Hlavička ---
    headers = [
        "Číslo faktúry",
        "Suma bez DPH",
        "Suma s DPH",
        "Suma na účtovanie",
        "Kategória",
        "Poznámka",
        "Zdrojový súbor",
    ]

    header_font = Font(bold=True, size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font_white = Font(bold=True, size=11, color="FFFFFF")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = thin_border

    # --- Dáta ---
    for row_idx, inv in enumerate(invoices, 2):
        category = inv.get("category", "Štandard")

        # Logika "Suma na účtovanie"
        # Štandard aj Stravovanie: Suma na účtovanie = Suma bez DPH
        accounting_amount = inv.get("amount_without_vat")

        # Poznámka podľa kategórie
        if category == "Stravovanie":
            note = "Stravovanie - účtované bez DPH"
        else:
            note = ""

        row_data = [
            inv.get("invoice_number", ""),
            inv.get("amount_without_vat"),
            inv.get("amount_with_vat"),
            accounting_amount,
            category,
            note,
            inv.get("filename", ""),
        ]

        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            cell.border = thin_border

            # Formátovanie čísel
            if col in (2, 3, 4) and isinstance(value, (int, float)):
                cell.number_format = '#,##0.00'
                cell.alignment = Alignment(horizontal="right")

    # --- Šírky stĺpcov ---
    column_widths = [20, 15, 15, 18, 14, 35, 30]
    for col, width in enumerate(column_widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width

    # --- Autofilter ---
    ws.auto_filter.ref = ws.dimensions

    # --- Freeze prvý riadok ---
    ws.freeze_panes = "A2"

    wb.save(output_path)
    logger.info(f"Excel exportovaný: {output_path}")
    return output_path
