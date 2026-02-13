import json
import os


class ConfigManager:
    """Správa konfigurácií aplikácie a kategórií faktúr."""

    def __init__(self):
        self.app_dir = os.path.join(os.getenv("APPDATA", "."), "InvoiceExtractor")
        os.makedirs(self.app_dir, exist_ok=True)

        self.config_path = os.path.join(self.app_dir, "config.json")
        self.categories_path = os.path.join(self.app_dir, "categories.json")
        self.config = self._load_json(self.config_path)
        self.categories = self._load_json(self.categories_path)

    def _load_json(self, path):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}
        return {}

    def _save_json(self, path, data):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # --- App config ---

    def get_sharepoint_url(self):
        return self.config.get("sharepoint_url", "")

    def set_sharepoint_url(self, url):
        self.config["sharepoint_url"] = url
        self._save_json(self.config_path, self.config)

    def get_last_export_dir(self):
        return self.config.get("last_export_dir", "")

    def set_last_export_dir(self, path):
        self.config["last_export_dir"] = path
        self._save_json(self.config_path, self.config)

    def get_credentials(self):
        """Vráti uložené credentials (doména, username) - heslo sa neukladá."""
        return {
            "domain": self.config.get("domain", ""),
            "username": self.config.get("username", ""),
        }

    def set_credentials(self, domain, username):
        self.config["domain"] = domain
        self.config["username"] = username
        self._save_json(self.config_path, self.config)

    # --- Kategórie faktúr ---

    def get_category(self, invoice_number=None, supplier=None):
        """Vráti uloženú kategóriu pre faktúru/dodávateľa alebo 'Štandard'."""
        if invoice_number and invoice_number in self.categories:
            return self.categories[invoice_number]
        if supplier and supplier in self.categories:
            return self.categories[supplier]
        return "Štandard"

    def set_category(self, key, category):
        """Uloží kategóriu pre číslo faktúry alebo dodávateľa."""
        self.categories[key] = category
        self._save_json(self.categories_path, self.categories)

    def get_all_categories(self):
        return dict(self.categories)
