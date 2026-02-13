import requests
import logging

logger = logging.getLogger(__name__)


class SharePointAuth:
    """Autentifikácia pre SharePoint 2013 On-Premises (NTLM/Kerberos)."""

    def __init__(self):
        self.session = None
        self.auth_method = None

    def connect_sso(self, test_url):
        """Pokus o SSO prihlásenie cez Windows Negotiate/Kerberos.

        Args:
            test_url: SharePoint site URL pre overenie pripojenia.

        Returns:
            (success: bool, message: str)
        """
        try:
            from requests_negotiate_sspi import HttpNegotiateAuth

            session = requests.Session()
            session.auth = HttpNegotiateAuth()
            session.headers.update({
                "Accept": "application/json;odata=verbose",
            })
            session.verify = False

            api_url = test_url.rstrip("/") + "/_api/web/title"
            resp = session.get(api_url, timeout=15)

            if resp.status_code == 200:
                self.session = session
                self.auth_method = "SSO (Negotiate)"
                title = ""
                try:
                    title = resp.json()["d"]["Title"]
                except (KeyError, ValueError):
                    pass
                logger.info(f"SSO pripojenie úspešné: {title}")
                return True, f"Pripojené cez SSO (site: {title})"
            else:
                logger.warning(f"SSO zlyhalo: HTTP {resp.status_code}")
                return False, f"SSO zlyhalo: HTTP {resp.status_code}"

        except ImportError:
            logger.warning("requests_negotiate_sspi nie je nainštalované")
            return False, "SSO knižnica nie je dostupná"
        except Exception as e:
            logger.warning(f"SSO chyba: {e}")
            return False, f"SSO chyba: {e}"

    def connect_ntlm(self, test_url, domain, username, password):
        """Prihlásenie cez NTLM (doména\\username + heslo).

        Args:
            test_url: SharePoint site URL pre overenie pripojenia.
            domain: Windows doména (napr. 'CORP').
            username: Používateľské meno.
            password: Heslo.

        Returns:
            (success: bool, message: str)
        """
        try:
            from requests_ntlm import HttpNtlmAuth

            session = requests.Session()
            session.auth = HttpNtlmAuth(f"{domain}\\{username}", password)
            session.headers.update({
                "Accept": "application/json;odata=verbose",
            })
            session.verify = False

            api_url = test_url.rstrip("/") + "/_api/web/title"
            resp = session.get(api_url, timeout=15)

            if resp.status_code == 200:
                self.session = session
                self.auth_method = "NTLM"
                title = ""
                try:
                    title = resp.json()["d"]["Title"]
                except (KeyError, ValueError):
                    pass
                logger.info(f"NTLM pripojenie úspešné: {title}")
                return True, f"Pripojené cez NTLM (site: {title})"
            elif resp.status_code == 401:
                return False, "Nesprávne prihlasovacie údaje (401 Unauthorized)"
            else:
                return False, f"NTLM zlyhalo: HTTP {resp.status_code}"

        except ImportError:
            return False, "requests_ntlm nie je nainštalované"
        except Exception as e:
            logger.warning(f"NTLM chyba: {e}")
            return False, f"NTLM chyba: {e}"

    def disconnect(self):
        """Odpojenie a vymazanie session."""
        if self.session:
            self.session.close()
        self.session = None
        self.auth_method = None

    def is_connected(self):
        return self.session is not None

    def get_session(self):
        return self.session
