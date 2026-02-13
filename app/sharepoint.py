import os
import re
import tempfile
import logging

logger = logging.getLogger(__name__)


class SharePointClient:
    """Klient pre SharePoint 2013 On-Premises REST API."""

    def __init__(self, session):
        """
        Args:
            session: requests.Session s nastavenou autentifikáciou.
        """
        self.session = session

    def parse_sharepoint_url(self, url):
        """Parsuje SharePoint URL a vráti site_url a relatívnu cestu.

        Podporované formáty:
        - https://server/sites/SiteName/Lists/ListName
        - https://server/SiteName/Lists/ListName/AllItems.aspx
        - https://server/sites/SiteName/SubSite/Lists/ListName

        Returns:
            dict s kľúčmi 'site_url', 'list_name', alebo None ak sa nedá rozparsovať.
        """
        url = url.strip().rstrip("/")

        # Odstraň AllItems.aspx alebo iné .aspx na konci
        url = re.sub(r'/[^/]+\.aspx$', '', url)

        # Hľadáme /Lists/NazovListu v URL
        lists_match = re.search(r'^(https?://[^/]+(?:/[^/]+)*?)/Lists/([^/]+)', url, re.IGNORECASE)
        if lists_match:
            site_url = lists_match.group(1)
            list_name = lists_match.group(2)
            # URL-decode list name
            from urllib.parse import unquote
            list_name = unquote(list_name)
            return {"site_url": site_url, "list_name": list_name}

        # Fallback: posledná časť URL je názov listu, zvyšok je site
        # napr. https://server/SiteName/Folder1/Folder2
        parts = url.split("/")
        if len(parts) >= 4:
            list_name = parts[-1]
            site_url = "/".join(parts[:-1])
            from urllib.parse import unquote
            return {"site_url": site_url, "list_name": unquote(list_name)}

        return None

    def get_list_items(self, site_url, list_name, top=500):
        """Získa položky zo SharePoint listu.

        Args:
            site_url: URL SharePoint site (napr. https://server/sites/SiteName).
            list_name: Názov listu.
            top: Max počet položiek.

        Returns:
            list[dict] - položky listu s Id, Title a ďalšími stĺpcami.
        """
        api_url = (
            f"{site_url.rstrip('/')}/_api/web/lists/getbytitle('{list_name}')"
            f"/items?$top={top}&$select=Id,Title"
        )

        items = []
        while api_url:
            logger.info(f"GET {api_url}")
            resp = self.session.get(api_url, timeout=30)
            resp.raise_for_status()

            data = resp.json()
            results = data.get("d", {}).get("results", [])
            items.extend(results)

            # Pagination
            api_url = data.get("d", {}).get("__next", None)

        logger.info(f"Načítaných {len(items)} položiek z listu '{list_name}'")
        return items

    def get_item_attachments(self, site_url, list_name, item_id):
        """Získa zoznam príloh pre položku listu.

        Returns:
            list[dict] s kľúčmi 'FileName', 'ServerRelativeUrl'.
        """
        api_url = (
            f"{site_url.rstrip('/')}/_api/web/lists/getbytitle('{list_name}')"
            f"/items({item_id})/AttachmentFiles"
        )

        logger.info(f"GET attachments pre item {item_id}")
        resp = self.session.get(api_url, timeout=30)
        resp.raise_for_status()

        data = resp.json()
        attachments = data.get("d", {}).get("results", [])
        return attachments

    def download_attachment(self, site_url, list_name, item_id, filename, dest_dir=None):
        """Stiahne prílohu a uloží ju do dest_dir.

        Args:
            site_url: URL SharePoint site.
            list_name: Názov listu.
            item_id: ID položky.
            filename: Názov prílohy.
            dest_dir: Cieľový adresár. Ak None, použije tempdir.

        Returns:
            Cesta k stiahnutému súboru.
        """
        api_url = (
            f"{site_url.rstrip('/')}/_api/web/lists/getbytitle('{list_name}')"
            f"/items({item_id})/AttachmentFiles('{filename}')/$value"
        )

        logger.info(f"Sťahujem prílohu: {filename} (item {item_id})")
        resp = self.session.get(api_url, timeout=60)
        resp.raise_for_status()

        if dest_dir is None:
            dest_dir = tempfile.mkdtemp(prefix="invoice_")
        os.makedirs(dest_dir, exist_ok=True)

        file_path = os.path.join(dest_dir, filename)
        with open(file_path, "wb") as f:
            f.write(resp.content)

        logger.info(f"Stiahnuté: {file_path} ({len(resp.content)} bytes)")
        return file_path

    def get_all_pdf_attachments(self, site_url, list_name, progress_callback=None):
        """Získa všetky PDF prílohy zo všetkých položiek listu.

        Args:
            site_url: URL SharePoint site.
            list_name: Názov listu.
            progress_callback: Voliteľná funkcia (current, total, message) pre progress.

        Returns:
            list[dict] s kľúčmi:
                'item_id', 'item_title', 'filename', 'file_path'
        """
        items = self.get_list_items(site_url, list_name)
        total = len(items)
        results = []

        for i, item in enumerate(items):
            item_id = item["Id"]
            item_title = item.get("Title", f"Item {item_id}")

            if progress_callback:
                progress_callback(i, total, f"Spracovávam položku {i+1}/{total}: {item_title}")

            try:
                attachments = self.get_item_attachments(site_url, list_name, item_id)
            except Exception as e:
                logger.warning(f"Chyba pri načítaní príloh pre item {item_id}: {e}")
                continue

            for att in attachments:
                fname = att.get("FileName", "")
                if fname.lower().endswith(".pdf"):
                    try:
                        file_path = self.download_attachment(
                            site_url, list_name, item_id, fname
                        )
                        results.append({
                            "item_id": item_id,
                            "item_title": item_title,
                            "filename": fname,
                            "file_path": file_path,
                        })
                    except Exception as e:
                        logger.warning(f"Chyba pri sťahovaní {fname}: {e}")

        if progress_callback:
            progress_callback(total, total, f"Hotovo: {len(results)} PDF súborov stiahnutých")

        return results
