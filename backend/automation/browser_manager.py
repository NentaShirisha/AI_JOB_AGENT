from threading import Lock

from .exceptions import AutomationUnavailable


class BrowserManager:
    """Owns one visible local browser for user-assisted public-page navigation."""

    def __init__(self):
        self._lock = Lock()
        self._playwright = None
        self._browser = None

    def open_public_listing(self, url: str) -> dict[str, str]:
        if not url.startswith(("http://", "https://")):
            raise AutomationUnavailable("Only public HTTP(S) listing URLs can be opened.")
        with self._lock:
            try:
                from playwright.sync_api import sync_playwright

                if self._browser is None or not self._browser.is_connected():
                    self._playwright = sync_playwright().start()
                    self._browser = self._playwright.chromium.launch(headless=False)
                page = self._browser.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                return {"url": page.url, "title": page.title()}
            except Exception as exc:
                raise AutomationUnavailable(
                    "Could not open the listing with Playwright. Install the browser with "
                    "'playwright install chromium' and check the URL."
                ) from exc


browser_manager = BrowserManager()
