import re
import logging

logger = logging.getLogger(__name__)


# --- Viacjazyčné regex patterny ---

# Číslo faktúry
INVOICE_NUMBER_PATTERNS = [
    # Slovenčina
    r'[Ff]akt[uú]ra\s*[čc]\.\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Čč][ií]slo\s+fakt[uú]ry\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Dd]a[nň]ov[ýy]\s+doklad\s*[čc]\.\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    # Čeština
    r'[Ff]aktura\s*[čc]\.\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Čč][íi]slo\s+faktury\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Dd]a[ňn]ov[ýy]\s+doklad\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    # Maďarčina
    r'[Ss]z[áa]mla\s*sz[áa]m[a]?\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Ss]z[áa]ml[áa]z[áa]s\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    # Angličtina
    r'[Ii]nvoice\s*(?:[Nn]o\.?|[Nn]umber|#)\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Ii]nv\.?\s*[Nn]o\.?\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    # Poľština
    r'[Ff]aktura\s*(?:[Nn]r|[Nn]umer)\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Nn]umer\s+faktury\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    # Nemčina
    r'[Rr]echnungs?\s*[Nn]r\.?\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    r'[Rr]echnung\s*(?:[Nn]ummer|[Nn]r\.?)\s*[:.]?\s*([A-Za-z0-9\-/]+)',
    # Generický pattern: "Faktúra:" alebo "Invoice:" nasledované číslom
    r'(?:[Ff]akt[uú]r[aá]|[Ii]nvoice|[Rr]echnung|[Ss]z[áa]mla)\s*[:.]?\s*([A-Za-z0-9][A-Za-z0-9\-/]{2,})',
]

# Suma bez DPH (základ dane)
AMOUNT_WITHOUT_VAT_PATTERNS = [
    # Slovenčina / Čeština
    r'[Zz][áa]klad\s+dan[eě]\s*[:.]?\s*([\d\s.,]+)',
    r'[Bb]ez\s+DPH\s*[:.]?\s*([\d\s.,]+)',
    r'[Cc]elkom\s+bez\s+DPH\s*[:.]?\s*([\d\s.,]+)',
    r'[Ss]uma\s+bez\s+DPH\s*[:.]?\s*([\d\s.,]+)',
    r'[Zz][áa]klad\s*[:.]?\s*([\d\s.,]+)\s*(?:EUR|€|CZK|Kč)',
    # Maďarčina
    r'[Nn]ett[oó]\s+[öo]sszeg\s*[:.]?\s*([\d\s.,]+)',
    r'[Aa]d[oó]alap\s*[:.]?\s*([\d\s.,]+)',
    r'[ÁáAa]FA\s+n[eé]lk[uü]l\s*[:.]?\s*([\d\s.,]+)',
    # Angličtina
    r'[Nn]et\s+(?:[Aa]mount|[Tt]otal)\s*[:.]?\s*([\d\s.,]+)',
    r'[Ss]ubtotal\s*[:.]?\s*([\d\s.,]+)',
    r'[Tt]otal\s+(?:[Bb]efore|[Ee]xcl\.?|[Ww]ithout)\s+(?:VAT|[Tt]ax)\s*[:.]?\s*([\d\s.,]+)',
    r'[Aa]mount\s+(?:[Bb]efore|[Ww]ithout|[Ee]xcl\.?)\s+(?:VAT|[Tt]ax)\s*[:.]?\s*([\d\s.,]+)',
    # Poľština
    r'[Nn]etto\s*[:.]?\s*([\d\s.,]+)',
    r'[Pp]odstawa\s+opodatkowania\s*[:.]?\s*([\d\s.,]+)',
    r'[Ww]arto[śs][ćc]\s+netto\s*[:.]?\s*([\d\s.,]+)',
    # Nemčina
    r'[Nn]ettobetrag\s*[:.]?\s*([\d\s.,]+)',
    r'[Nn]etto\s*[:.]?\s*([\d\s.,]+)',
    r'[Gg]esamtbetrag\s+netto\s*[:.]?\s*([\d\s.,]+)',
    r'[Bb]etrag\s+ohne\s+MwSt\s*[:.]?\s*([\d\s.,]+)',
    r'[Oo]hne\s+MwSt\.?\s*[:.]?\s*([\d\s.,]+)',
]

# Suma s DPH (celková suma)
AMOUNT_WITH_VAT_PATTERNS = [
    # Slovenčina / Čeština
    r'[Cc]elkom\s+s\s+DPH\s*[:.]?\s*([\d\s.,]+)',
    r'[Ss]uma\s+s\s+DPH\s*[:.]?\s*([\d\s.,]+)',
    r'[Cc]elkov[áa]\s+suma\s*[:.]?\s*([\d\s.,]+)',
    r'[Ss]polu\s*[:.]?\s*([\d\s.,]+)\s*(?:EUR|€|CZK|Kč)',
    r'[Cc]elkom\s+k\s+[úu]hrade\s*[:.]?\s*([\d\s.,]+)',
    r'[Kk]\s+[úu]hrade\s*[:.]?\s*([\d\s.,]+)',
    r'[Úú]hrada\s+celkom\s*[:.]?\s*([\d\s.,]+)',
    # Maďarčina
    r'[Bb]rutt[oó]\s+[öo]sszeg\s*[:.]?\s*([\d\s.,]+)',
    r'[ÖöOo]sszesen\s*[:.]?\s*([\d\s.,]+)',
    r'[Ff]izetend[öő]\s*[:.]?\s*([\d\s.,]+)',
    r'[ÁáAa]FA\s*-?val\s*[:.]?\s*([\d\s.,]+)',
    # Angličtina
    r'[Tt]otal\s+(?:[Aa]mount|[Dd]ue|[Ii]ncl\.?|[Ww]ith)\s*(?:VAT|[Tt]ax)?\s*[:.]?\s*([\d\s.,]+)',
    r'[Gg]rand\s+[Tt]otal\s*[:.]?\s*([\d\s.,]+)',
    r'[Aa]mount\s+[Dd]ue\s*[:.]?\s*([\d\s.,]+)',
    r'[Bb]alance\s+[Dd]ue\s*[:.]?\s*([\d\s.,]+)',
    r'[Tt]otal\s+[Ww]ith\s+VAT\s*[:.]?\s*([\d\s.,]+)',
    # Poľština
    r'[Bb]rutto\s*[:.]?\s*([\d\s.,]+)',
    r'[Dd]o\s+zap[łl]aty\s*[:.]?\s*([\d\s.,]+)',
    r'[Rr]azem\s+brutto\s*[:.]?\s*([\d\s.,]+)',
    r'[Ww]arto[śs][ćc]\s+brutto\s*[:.]?\s*([\d\s.,]+)',
    # Nemčina
    r'[Bb]ruttobetrag\s*[:.]?\s*([\d\s.,]+)',
    r'[Gg]esamtbetrag\s*[:.]?\s*([\d\s.,]+)',
    r'[Ee]ndbetrag\s*[:.]?\s*([\d\s.,]+)',
    r'[Rr]echnungsbetrag\s*[:.]?\s*([\d\s.,]+)',
    r'[Ii]nkl\.?\s+MwSt\.?\s*[:.]?\s*([\d\s.,]+)',
    r'[Gg]esamt\s+inkl\.?\s+MwSt\.?\s*[:.]?\s*([\d\s.,]+)',
]


def normalize_amount(amount_str):
    """Normalizuje textovú sumu na float.

    Podporované formáty:
    - 1 234,56 (SK/CZ/HU) → 1234.56
    - 1.234,56 (DE/PL) → 1234.56
    - 1,234.56 (EN) → 1234.56
    - 1234.56 (EN) → 1234.56
    - 1234,56 (SK) → 1234.56

    Returns:
        float alebo None ak sa nedá rozparsovať.
    """
    if not amount_str:
        return None

    s = amount_str.strip()
    # Odstraň medzery (tisícové oddeľovače)
    s = re.sub(r'\s+', '', s)
    # Odstraň meny
    s = re.sub(r'[€$£]|EUR|CZK|HUF|PLN|Kč|Ft|zł', '', s, flags=re.IGNORECASE).strip()

    if not s:
        return None

    # Rozpoznanie formátu
    # Ak obsahuje čiarku aj bodku
    if ',' in s and '.' in s:
        last_comma = s.rfind(',')
        last_dot = s.rfind('.')
        if last_comma > last_dot:
            # 1.234,56 → čiarka je desatinný oddeľovač
            s = s.replace('.', '').replace(',', '.')
        else:
            # 1,234.56 → bodka je desatinný oddeľovač
            s = s.replace(',', '')
    elif ',' in s:
        # Len čiarka: buď desatinný oddeľovač (1234,56) alebo tisícový (1,234)
        parts = s.split(',')
        if len(parts) == 2 and len(parts[1]) <= 2:
            # Pravdepodobne desatinný: 1234,56
            s = s.replace(',', '.')
        elif len(parts) > 2:
            # Viac čiarok = tisícový oddeľovač bez desatinných
            s = s.replace(',', '')
        else:
            # Nejednoznačné, ale v SK/CZ kontexte čiarka = desatinný
            s = s.replace(',', '.')

    try:
        return float(s)
    except ValueError:
        return None


def parse_invoice(text):
    """Parsuje text faktúry a extrahuje kľúčové polia.

    Args:
        text: Celý text extrahovaný z PDF.

    Returns:
        dict s kľúčmi:
            'invoice_number': str alebo None
            'amount_without_vat': float alebo None
            'amount_with_vat': float alebo None
            'warnings': list[str] - varovania o nerozpoznaných poliach
    """
    result = {
        "invoice_number": None,
        "amount_without_vat": None,
        "amount_with_vat": None,
        "warnings": [],
    }

    if not text or not text.strip():
        result["warnings"].append("Prázdny text faktúry")
        return result

    # --- Číslo faktúry ---
    for pattern in INVOICE_NUMBER_PATTERNS:
        match = re.search(pattern, text)
        if match:
            inv_num = match.group(1).strip()
            # Validácia: musí mať aspoň 2 znaky a obsahovať číslo
            if len(inv_num) >= 2 and re.search(r'\d', inv_num):
                result["invoice_number"] = inv_num
                break

    if not result["invoice_number"]:
        result["warnings"].append("Nepodarilo sa rozpoznať číslo faktúry")

    # --- Suma bez DPH ---
    for pattern in AMOUNT_WITHOUT_VAT_PATTERNS:
        match = re.search(pattern, text)
        if match:
            amount = normalize_amount(match.group(1))
            if amount is not None and amount > 0:
                result["amount_without_vat"] = amount
                break

    if result["amount_without_vat"] is None:
        result["warnings"].append("Nepodarilo sa rozpoznať sumu bez DPH")

    # --- Suma s DPH ---
    for pattern in AMOUNT_WITH_VAT_PATTERNS:
        match = re.search(pattern, text)
        if match:
            amount = normalize_amount(match.group(1))
            if amount is not None and amount > 0:
                result["amount_with_vat"] = amount
                break

    if result["amount_with_vat"] is None:
        result["warnings"].append("Nepodarilo sa rozpoznať sumu s DPH")

    # Validácia: suma s DPH by mala byť >= suma bez DPH
    if (result["amount_without_vat"] is not None
            and result["amount_with_vat"] is not None
            and result["amount_with_vat"] < result["amount_without_vat"]):
        result["warnings"].append(
            f"Varovanie: Suma s DPH ({result['amount_with_vat']}) "
            f"je menšia ako suma bez DPH ({result['amount_without_vat']})"
        )

    logger.info(
        f"Parsovanie: číslo={result['invoice_number']}, "
        f"bez DPH={result['amount_without_vat']}, "
        f"s DPH={result['amount_with_vat']}, "
        f"varovania={result['warnings']}"
    )
    return result


def format_amount(amount):
    """Formátuje sumu pre zobrazenie (slovenský formát)."""
    if amount is None:
        return "—"
    return f"{amount:,.2f}".replace(",", " ").replace(".", ",")
