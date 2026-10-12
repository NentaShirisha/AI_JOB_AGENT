import logging

from django.conf import settings

from applications.models import Application

from .browser_manager import browser_manager
from .exceptions import AutomationNotPermitted, AutomationUnavailable

logger = logging.getLogger(__name__)


class ApplicationAssistant:
    def open_for_manual_submission(self, application: Application) -> dict[str, str | bool]:
        if application.status != Application.Status.APPROVED:
            raise AutomationNotPermitted(
                "Approve the application draft before opening it for manual submission."
            )
        if not application.job.url:
            raise AutomationNotPermitted("This job does not have a public listing URL.")
        if not settings.BROWSER_AUTOMATION:
            # Hosted server: no screen to open a browser on, so the user's browser opens the link.
            return {
                "opened": False,
                "url": application.job.url,
                "manual_submission_required": True,
                "warning": "The listing opened in a new tab. Review and submit there yourself.",
            }
        try:
            opened = browser_manager.open_public_listing(application.job.url)
        except AutomationUnavailable as exc:
            logger.warning("Browser helper failed, falling back to a new tab: %s", exc)
            return {
                "opened": False,
                "url": application.job.url,
                "manual_submission_required": True,
                "warning": "The listing opened in a new tab. Review and submit there yourself.",
            }
        return {
            "opened": True,
            "manual_submission_required": True,
            "warning": "Review and submit manually. No form fields were filled or submitted.",
            **opened,
        }
