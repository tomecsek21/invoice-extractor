import requests
import logging

logger = logging.getLogger(__name__)


def _extract_site_url(url):
    """Z SharePoint URL vytiahne site URL (bez /Lists/... časti).

    Napr. https://server/sites/Finance/Lists/Faktury
       → https://server/sites/Finance
    """
    url = url.strip().rstrip("/")

    # Odstraň /Lists/... a všetko za tým
    idx = url.lower().find("/lists/")
    if idx != -1:
        url = url[:idx]

    # Odstraň .aspx súbory
    if url.lower().endswith(".aspx"):
        url = url.rsplit("/", 1)[0]

    return url


class SharePointAuth:
    """Autentifikácia pre SharePoint 2013 On-Premises (NTLM/Kerberos)."""

    def __init__(self):
        self.session = None
        self.auth_method = None
        self.site_url = None

    def _test_connection(self, session, site_url):
        """Otestuje pripojenie na SharePoint.

        Skúša viacero endpointov, pretože niektoré môžu byť blokované.
        Vráti (success, message).
        """
        test_endpoints = [
            ("/_api/web/title", "API (web/title)"),
            ("/_api/site", "API (site)"),
            ("/", "Hlavná stránka"),
        ]

        for endpoint, name in test_endpoints:
            test_url = site_url.rstrip("/") + endpoint
            try:
                logger.info(f"Test pripojenia: {test_url}")
                resp = session.get(test_url, timeout=15, allow_redirects=True)
                logger.info(f"  → HTTP {resp.status_code} ({name})")

                if resp.status_code == 200:
                    title = ""
                    try:
                        data = resp.json()
                        title = data.get("d", {}).get("Title", "")
                    except (ValueError, AttributeError):
                        pass

                    return True, f"Pripojené ({name})" + (f" - {title}" if title else "")

                elif resp.status_code == 401:
                    return False, f"Neautorizované (401) - skúste NTLM s menom a heslom"

                elif resp.status_code == 403:
                    # 403 na /_api/ ale 200 na / = API je blokované ale site funguje
                    if endpoint == "/":
                        return False, (
                            "Stránka sa otvára (200), ale API prístup je "
                            "blokovaný (403). Kontaktujte SharePoint admina."
                        )
                    # Skúsime ďalší endpoint
                    logger.warning(f"  403 na {endpoint}, skúšam ďalší...")
                    continue

            except requests.exceptions.ConnectionError as e:
                return False, f"Nedá sa pripojiť na server: {e}"
            except requests.exceptions.Timeout:
                return False, f"Timeout - server neodpovedá"
            except Exception as e:
                logger.warning(f"  Chyba na {endpoint}: {e}")
                continue

        return False, "Všetky testovacie endpointy zlyhali (403)"

    def connect_sso(self, sharepoint_url):
        """Pokus o SSO prihlásenie cez Windows Negotiate/Kerberos.

        Args:
            sharepoint_url: Akýkoľvek SharePoint URL (aj s /Lists/...).

        Returns:
            (success: bool, message: str)
        """
        site_url = _extract_site_url(sharepoint_url)
        logger.info(f"SSO pripojenie na: {site_url} (z URL: {sharepoint_url})")

        try:
            from requests_negotiate_sspi import HttpNegotiateAuth

            session = requests.Session()
            session.auth = HttpNegotiateAuth()
            session.headers.update({
                "Accept": "application/json;odata=verbose",
            })
            session.verify = False

            success, msg = self._test_connection(session, site_url)

            if success:
                self.session = session
                self.auth_method = "SSO (Negotiate)"
                self.site_url = site_url
                logger.info(f"SSO úspešné: {msg}")
                return True, f"SSO: {msg}"
            else:
                return False, f"SSO: {msg}"

        except ImportError:
            logger.warning("requests_negotiate_sspi nie je nainštalované")
            return False, "SSO knižnica nie je dostupná (requests_negotiate_sspi)"
        except Exception as e:
            logger.warning(f"SSO chyba: {e}")
            return False, f"SSO chyba: {e}"

    def connect_ntlm(self, sharepoint_url, domain, username, password):
        """Prihlásenie cez NTLM.

        Args:
            sharepoint_url: Akýkoľvek SharePoint URL.
            domain: Windows doména (napr. 'PWC') alebo prázdne.
            username: Meno alebo email (napr. 'tomas' alebo 'tomas@pwc.com').
            password: Heslo.

        Returns:
            (success: bool, message: str)
        """
        site_url = _extract_site_url(sharepoint_url)
        logger.info(f"NTLM pripojenie na: {site_url}")

        try:
            from requests_ntlm import HttpNtlmAuth

            # Ak je username email, použi priamo (bez domény)
            if "@" in username:
                auth_user = username
            elif domain:
                auth_user = f"{domain}\\{username}"
            else:
                auth_user = username

            logger.info(f"NTLM user: {auth_user}")

            session = requests.Session()
            session.auth = HttpNtlmAuth(auth_user, password)
            session.headers.update({
                "Accept": "application/json;odata=verbose",
            })
            session.verify = False

            success, msg = self._test_connection(session, site_url)

            if success:
                self.session = session
                self.auth_method = "NTLM"
                self.site_url = site_url
                logger.info(f"NTLM úspešné: {msg}")
                return True, f"NTLM: {msg}"
            else:
                return False, f"NTLM: {msg}"

        except ImportError:
            return False, "NTLM knižnica nie je nainštalované (requests_ntlm)"
        except Exception as e:
            logger.warning(f"NTLM chyba: {e}")
            return False, f"NTLM chyba: {e}"

    def disconnect(self):
        """Odpojenie a vymazanie session."""
        if self.session:
            self.session.close()
        self.session = None
        self.auth_method = None
        self.site_url = None

    def is_connected(self):
        return self.session is not None

    def get_session(self):
        return self.session
