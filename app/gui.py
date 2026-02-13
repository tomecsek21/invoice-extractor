import os
import threading
import logging
import tkinter as tk
from tkinter import filedialog, ttk
from datetime import datetime

import customtkinter as ctk

from app.auth import SharePointAuth
from app.sharepoint import SharePointClient
from app.pdf_extractor import extract_text_from_pdf, check_ocr_available
from app.invoice_parser import parse_invoice, format_amount
from app.excel_export import export_to_excel
from app.config_manager import ConfigManager

logger = logging.getLogger(__name__)

# Téma
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

CATEGORIES = ["Štandard", "Stravovanie"]


class InvoiceExtractorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Invoice Extractor - SharePoint PDF")
        self.geometry("1100x750")
        self.minsize(900, 600)

        self.config_mgr = ConfigManager()
        self.auth = SharePointAuth()
        self.sp_client = None
        self.invoices_data = []  # Výsledky spracovania
        self.pdf_files = []  # Stiahnuté PDF info

        self._build_ui()
        self._check_ocr_status()

    # ─────────────────────────────────────────────
    # UI BUILD
    # ─────────────────────────────────────────────

    def _build_ui(self):
        # Hlavný kontajner
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- Top bar (auth status) ---
        self.top_frame = ctk.CTkFrame(self)
        self.top_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        self.top_frame.grid_columnconfigure(1, weight=1)

        self.auth_status_label = ctk.CTkLabel(
            self.top_frame, text="● Nepripojené", text_color="red", font=("", 13)
        )
        self.auth_status_label.grid(row=0, column=0, padx=10, pady=8)

        self.auth_info_label = ctk.CTkLabel(
            self.top_frame, text="", font=("", 11), text_color="gray"
        )
        self.auth_info_label.grid(row=0, column=1, padx=5, pady=8, sticky="w")

        self.disconnect_btn = ctk.CTkButton(
            self.top_frame, text="Odpojiť", width=80, fg_color="gray",
            command=self._disconnect, state="disabled"
        )
        self.disconnect_btn.grid(row=0, column=2, padx=10, pady=8)

        # --- Hlavný obsah (tabview) ---
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        self.tab_connect = self.tabview.add("Pripojenie")
        self.tab_process = self.tabview.add("Spracovanie")
        self.tab_log = self.tabview.add("Log")

        self._build_connect_tab()
        self._build_process_tab()
        self._build_log_tab()

    def _build_connect_tab(self):
        tab = self.tab_connect
        tab.grid_columnconfigure(0, weight=1)

        # SSO sekcia
        sso_frame = ctk.CTkFrame(tab)
        sso_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        sso_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(sso_frame, text="SharePoint URL:", font=("", 13, "bold")).grid(
            row=0, column=0, padx=10, pady=(15, 5), sticky="w"
        )
        self.sp_url_entry = ctk.CTkEntry(
            sso_frame, placeholder_text="https://server.company.com/sites/SiteName/Lists/ListName",
            width=500
        )
        self.sp_url_entry.grid(row=0, column=1, padx=10, pady=(15, 5), sticky="ew")
        saved_url = self.config_mgr.get_sharepoint_url()
        if saved_url:
            self.sp_url_entry.insert(0, saved_url)

        self.sso_btn = ctk.CTkButton(
            sso_frame, text="Pripojiť cez SSO (Windows)", font=("", 14),
            height=40, command=self._connect_sso
        )
        self.sso_btn.grid(row=1, column=0, columnspan=2, padx=10, pady=15)

        # NTLM sekcia
        ntlm_frame = ctk.CTkFrame(tab)
        ntlm_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        ntlm_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(ntlm_frame, text="Manuálne prihlásenie (ak SSO nefunguje)",
                     font=("", 12, "bold")).grid(
            row=0, column=0, columnspan=2, padx=10, pady=(10, 5), sticky="w"
        )

        ctk.CTkLabel(ntlm_frame, text="Doména:").grid(row=1, column=0, padx=10, pady=3, sticky="e")
        self.domain_entry = ctk.CTkEntry(ntlm_frame, placeholder_text="nechaj prázdne ak sa prihlasuješ emailom", width=350)
        self.domain_entry.grid(row=1, column=1, padx=10, pady=3, sticky="w")

        ctk.CTkLabel(ntlm_frame, text="Meno/Email:").grid(row=2, column=0, padx=10, pady=3, sticky="e")
        self.username_entry = ctk.CTkEntry(ntlm_frame, placeholder_text="meno@firma.com alebo DOMENA\\meno", width=350)
        self.username_entry.grid(row=2, column=1, padx=10, pady=3, sticky="w")

        ctk.CTkLabel(ntlm_frame, text="Heslo:").grid(row=3, column=0, padx=10, pady=3, sticky="e")
        self.password_entry = ctk.CTkEntry(ntlm_frame, show="*", width=200)
        self.password_entry.grid(row=3, column=1, padx=10, pady=3, sticky="w")

        # Naplnenie uložených credentials
        creds = self.config_mgr.get_credentials()
        if creds.get("domain"):
            self.domain_entry.insert(0, creds["domain"])
        if creds.get("username"):
            self.username_entry.insert(0, creds["username"])

        self.ntlm_btn = ctk.CTkButton(
            ntlm_frame, text="Pripojiť cez NTLM", height=35,
            command=self._connect_ntlm
        )
        self.ntlm_btn.grid(row=4, column=0, columnspan=2, padx=10, pady=15)

        # OCR status
        self.ocr_status_frame = ctk.CTkFrame(tab)
        self.ocr_status_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=10)
        self.ocr_status_label = ctk.CTkLabel(
            self.ocr_status_frame, text="OCR status: overujem...", font=("", 11)
        )
        self.ocr_status_label.grid(row=0, column=0, padx=10, pady=8)

    def _build_process_tab(self):
        tab = self.tab_process
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        # Horné ovládanie
        ctrl_frame = ctk.CTkFrame(tab)
        ctrl_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        ctrl_frame.grid_columnconfigure(2, weight=1)

        self.load_btn = ctk.CTkButton(
            ctrl_frame, text="Načítať faktúry zo SharePointu",
            command=self._load_invoices, state="disabled"
        )
        self.load_btn.grid(row=0, column=0, padx=10, pady=8)

        ctk.CTkLabel(ctrl_frame, text="Predvolená kategória:").grid(
            row=0, column=1, padx=(20, 5), pady=8
        )
        self.default_category_var = ctk.StringVar(value="Štandard")
        self.default_category_combo = ctk.CTkComboBox(
            ctrl_frame, values=CATEGORIES, variable=self.default_category_var,
            width=140, state="readonly"
        )
        self.default_category_combo.grid(row=0, column=2, padx=5, pady=8, sticky="w")

        # Progress
        self.progress_frame = ctk.CTkFrame(tab)
        self.progress_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        self.progress_frame.grid_columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame)
        self.progress_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 2))
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(
            self.progress_frame, text="Pripravené", font=("", 11)
        )
        self.progress_label.grid(row=1, column=0, padx=10, pady=(2, 8))

        # Tabuľka výsledkov
        table_frame = ctk.CTkFrame(tab)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("filename", "invoice_num", "without_vat", "with_vat", "accounting", "category", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("filename", text="Súbor")
        self.tree.heading("invoice_num", text="Číslo faktúry")
        self.tree.heading("without_vat", text="Bez DPH")
        self.tree.heading("with_vat", text="S DPH")
        self.tree.heading("accounting", text="Na účtovanie")
        self.tree.heading("category", text="Kategória")
        self.tree.heading("status", text="Status")

        self.tree.column("filename", width=180)
        self.tree.column("invoice_num", width=130)
        self.tree.column("without_vat", width=100, anchor="e")
        self.tree.column("with_vat", width=100, anchor="e")
        self.tree.column("accounting", width=110, anchor="e")
        self.tree.column("category", width=100)
        self.tree.column("status", width=120)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Dvojklik na zmenu kategórie
        self.tree.bind("<Double-1>", self._on_tree_double_click)

        # Spodné tlačidlá
        bottom_frame = ctk.CTkFrame(tab)
        bottom_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=(5, 10))

        self.process_btn = ctk.CTkButton(
            bottom_frame, text="Spracovať PDF (extrahovať údaje)",
            command=self._process_invoices, state="disabled"
        )
        self.process_btn.grid(row=0, column=0, padx=10, pady=8)

        self.export_btn = ctk.CTkButton(
            bottom_frame, text="Exportovať do Excel",
            command=self._export_excel, state="disabled", fg_color="green"
        )
        self.export_btn.grid(row=0, column=1, padx=10, pady=8)

    def _build_log_tab(self):
        tab = self.tab_log
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.log_text = ctk.CTkTextbox(tab, font=("Consolas", 11))
        self.log_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        clear_btn = ctk.CTkButton(tab, text="Vyčistiť log", width=100, command=self._clear_log)
        clear_btn.grid(row=1, column=0, padx=10, pady=(0, 10))

    # ─────────────────────────────────────────────
    # LOGGING
    # ─────────────────────────────────────────────

    def _log(self, msg, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] {level}: {msg}\n"
        self.log_text.insert("end", line)
        self.log_text.see("end")
        logger.info(msg)

    def _clear_log(self):
        self.log_text.delete("1.0", "end")

    # ─────────────────────────────────────────────
    # AUTH
    # ─────────────────────────────────────────────

    def _get_site_url(self):
        url = self.sp_url_entry.get().strip()
        if not url:
            return None, None
        sp_client = SharePointClient(None)
        parsed = sp_client.parse_sharepoint_url(url)
        if parsed:
            return parsed["site_url"], parsed["list_name"]
        return url, None

    def _connect_sso(self):
        site_url, _ = self._get_site_url()
        if not site_url:
            self._log("Zadajte SharePoint URL", "ERROR")
            return

        self._log(f"Pripájam sa cez SSO na {site_url}...")
        self.sso_btn.configure(state="disabled")

        def do_connect():
            success, msg = self.auth.connect_sso(site_url)
            self.after(0, lambda: self._on_connected(success, msg))

        threading.Thread(target=do_connect, daemon=True).start()

    def _connect_ntlm(self):
        site_url, _ = self._get_site_url()
        if not site_url:
            self._log("Zadajte SharePoint URL", "ERROR")
            return

        domain = self.domain_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self._log("Vyplňte meno/email a heslo", "ERROR")
            return

        self._log(f"Pripájam sa cez NTLM ({domain}\\{username})...")
        self.ntlm_btn.configure(state="disabled")

        def do_connect():
            success, msg = self.auth.connect_ntlm(site_url, domain, username, password)
            if success:
                self.config_mgr.set_credentials(domain, username)
            self.after(0, lambda: self._on_connected(success, msg))

        threading.Thread(target=do_connect, daemon=True).start()

    def _on_connected(self, success, message):
        self.sso_btn.configure(state="normal")
        self.ntlm_btn.configure(state="normal")

        if success:
            self.sp_client = SharePointClient(self.auth.get_session())
            self.auth_status_label.configure(text="● Pripojené", text_color="green")
            self.auth_info_label.configure(text=message)
            self.disconnect_btn.configure(state="normal")
            self.load_btn.configure(state="normal")
            self.config_mgr.set_sharepoint_url(self.sp_url_entry.get().strip())
            self._log(f"Pripojené: {message}")
            # Prepni na tab Spracovanie
            self.tabview.set("Spracovanie")
        else:
            self.auth_status_label.configure(text="● Nepripojené", text_color="red")
            self.auth_info_label.configure(text=message)
            self._log(f"Pripojenie zlyhalo: {message}", "ERROR")

    def _disconnect(self):
        self.auth.disconnect()
        self.sp_client = None
        self.auth_status_label.configure(text="● Nepripojené", text_color="red")
        self.auth_info_label.configure(text="")
        self.disconnect_btn.configure(state="disabled")
        self.load_btn.configure(state="disabled")
        self.process_btn.configure(state="disabled")
        self.export_btn.configure(state="disabled")
        self._log("Odpojené")

    # ─────────────────────────────────────────────
    # LOAD INVOICES FROM SHAREPOINT
    # ─────────────────────────────────────────────

    def _load_invoices(self):
        if not self.sp_client:
            self._log("Nie ste pripojení", "ERROR")
            return

        url = self.sp_url_entry.get().strip()
        parsed = self.sp_client.parse_sharepoint_url(url)
        if not parsed:
            self._log("Nepodarilo sa rozparsovať SharePoint URL", "ERROR")
            return

        site_url = parsed["site_url"]
        list_name = parsed["list_name"]

        self._log(f"Načítavam faktúry z listu '{list_name}'...")
        self.load_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Načítavam...")

        def progress_cb(current, total, msg):
            if total > 0:
                self.after(0, lambda: self.progress_bar.set(current / total))
            self.after(0, lambda: self.progress_label.configure(text=msg))

        def do_load():
            try:
                files = self.sp_client.get_all_pdf_attachments(
                    site_url, list_name, progress_callback=progress_cb
                )
                self.after(0, lambda: self._on_invoices_loaded(files))
            except Exception as e:
                self.after(0, lambda: self._on_load_error(str(e)))

        threading.Thread(target=do_load, daemon=True).start()

    def _on_invoices_loaded(self, files):
        self.pdf_files = files
        self.load_btn.configure(state="normal")
        self.progress_bar.set(1)

        # Vyčisti tabuľku
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.invoices_data = []
        default_cat = self.default_category_var.get()

        for f in files:
            inv_data = {
                "item_id": f["item_id"],
                "item_title": f["item_title"],
                "filename": f["filename"],
                "file_path": f["file_path"],
                "invoice_number": "",
                "amount_without_vat": None,
                "amount_with_vat": None,
                "category": self.config_mgr.get_category(
                    supplier=f.get("item_title")
                ) if f.get("item_title") else default_cat,
                "status": "Čaká na spracovanie",
            }
            self.invoices_data.append(inv_data)

            self.tree.insert("", "end", iid=str(f["item_id"]), values=(
                f["filename"],
                "",  # invoice_num
                "",  # without_vat
                "",  # with_vat
                "",  # accounting
                inv_data["category"],
                "Čaká na spracovanie",
            ))

        self._log(f"Načítaných {len(files)} PDF faktúr")
        if files:
            self.process_btn.configure(state="normal")
        self.progress_label.configure(text=f"Načítaných {len(files)} faktúr")

    def _on_load_error(self, error_msg):
        self.load_btn.configure(state="normal")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Chyba pri načítaní")
        self._log(f"Chyba: {error_msg}", "ERROR")

    # ─────────────────────────────────────────────
    # PROCESS PDFs
    # ─────────────────────────────────────────────

    def _process_invoices(self):
        if not self.invoices_data:
            self._log("Žiadne faktúry na spracovanie", "ERROR")
            return

        self.process_btn.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Spracovávam PDF...")

        def do_process():
            total = len(self.invoices_data)
            for i, inv in enumerate(self.invoices_data):
                self.after(0, lambda i=i, t=total: (
                    self.progress_bar.set((i) / t),
                    self.progress_label.configure(
                        text=f"Spracovávam {i+1}/{t}: {inv['filename']}"
                    )
                ))

                try:
                    text = extract_text_from_pdf(inv["file_path"])
                    parsed = parse_invoice(text)

                    inv["invoice_number"] = parsed["invoice_number"] or ""
                    inv["amount_without_vat"] = parsed["amount_without_vat"]
                    inv["amount_with_vat"] = parsed["amount_with_vat"]
                    inv["status"] = "OK" if parsed["invoice_number"] else "Čiastočne"

                    if parsed["warnings"]:
                        inv["status"] = "Varovanie"
                        for w in parsed["warnings"]:
                            self.after(0, lambda w=w, fn=inv["filename"]:
                                       self._log(f"{fn}: {w}", "WARN"))

                    # Uloží kategóriu
                    if inv["invoice_number"]:
                        self.config_mgr.set_category(inv["invoice_number"], inv["category"])

                except Exception as e:
                    inv["status"] = f"Chyba: {e}"
                    self.after(0, lambda e=e, fn=inv["filename"]:
                               self._log(f"Chyba pri {fn}: {e}", "ERROR"))

                # Aktualizácia tabuľky
                self.after(0, lambda inv=inv: self._update_tree_row(inv))

            self.after(0, lambda: self._on_processing_done())

        threading.Thread(target=do_process, daemon=True).start()

    def _update_tree_row(self, inv):
        item_id = str(inv["item_id"])
        if self.tree.exists(item_id):
            cat = inv["category"]
            accounting = inv["amount_without_vat"]

            self.tree.item(item_id, values=(
                inv["filename"],
                inv["invoice_number"],
                format_amount(inv["amount_without_vat"]),
                format_amount(inv["amount_with_vat"]),
                format_amount(accounting),
                cat,
                inv["status"],
            ))

    def _on_processing_done(self):
        self.process_btn.configure(state="normal")
        self.export_btn.configure(state="normal")
        self.progress_bar.set(1)
        ok_count = sum(1 for inv in self.invoices_data if inv["status"] == "OK")
        self.progress_label.configure(
            text=f"Hotovo: {ok_count}/{len(self.invoices_data)} úspešne spracovaných"
        )
        self._log(f"Spracovanie dokončené: {ok_count}/{len(self.invoices_data)} OK")

    # ─────────────────────────────────────────────
    # CATEGORY CHANGE
    # ─────────────────────────────────────────────

    def _on_tree_double_click(self, event):
        """Dvojklik na riadok → zmena kategórie."""
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        column = self.tree.identify_column(event.x)
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return

        # Stĺpec #6 = category
        if column == "#6":
            # Nájdi inv_data
            inv = next((x for x in self.invoices_data if str(x["item_id"]) == item_id), None)
            if not inv:
                return

            current = inv["category"]
            new_cat = "Stravovanie" if current == "Štandard" else "Štandard"
            inv["category"] = new_cat

            if inv["invoice_number"]:
                self.config_mgr.set_category(inv["invoice_number"], new_cat)

            self._update_tree_row(inv)
            self._log(f"Kategória zmenená: {inv['filename']} → {new_cat}")

    # ─────────────────────────────────────────────
    # EXCEL EXPORT
    # ─────────────────────────────────────────────

    def _export_excel(self):
        if not self.invoices_data:
            self._log("Žiadne dáta na export", "ERROR")
            return

        last_dir = self.config_mgr.get_last_export_dir() or os.path.expanduser("~")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"faktury_export_{timestamp}.xlsx"

        file_path = filedialog.asksaveasfilename(
            title="Uložiť Excel súbor",
            initialdir=last_dir,
            initialfile=default_name,
            filetypes=[("Excel súbory", "*.xlsx"), ("Všetky súbory", "*.*")],
            defaultextension=".xlsx",
        )

        if not file_path:
            return

        self.config_mgr.set_last_export_dir(os.path.dirname(file_path))

        try:
            export_data = []
            for inv in self.invoices_data:
                export_data.append({
                    "invoice_number": inv["invoice_number"],
                    "amount_without_vat": inv["amount_without_vat"],
                    "amount_with_vat": inv["amount_with_vat"],
                    "category": inv["category"],
                    "filename": inv["filename"],
                })

            result_path = export_to_excel(export_data, file_path)
            self._log(f"Excel exportovaný: {result_path}")

            # Otvorenie súboru
            if os.path.exists(result_path):
                os.startfile(result_path)

        except Exception as e:
            self._log(f"Chyba pri exporte: {e}", "ERROR")

    # ─────────────────────────────────────────────
    # OCR CHECK
    # ─────────────────────────────────────────────

    def _check_ocr_status(self):
        def do_check():
            status = check_ocr_available()
            self.after(0, lambda: self._display_ocr_status(status))

        threading.Thread(target=do_check, daemon=True).start()

    def _display_ocr_status(self, status):
        parts = []
        if status["tesseract"]:
            langs = ", ".join(status["languages"][:8])
            parts.append(f"Tesseract: OK (jazyky: {langs})")
        else:
            parts.append("Tesseract: NENÁJDENÝ - OCR nebude fungovať")

        if status["poppler"]:
            parts.append("Poppler: OK")
        else:
            parts.append("Poppler: NENÁJDENÝ - skenované PDF nebudú fungovať")

        text = "OCR status: " + " | ".join(parts)
        color = "green" if status["tesseract"] and status["poppler"] else "orange"
        self.ocr_status_label.configure(text=text, text_color=color)
