class AutomationUnavailable(Exception):
    """Raised when the local Playwright browser cannot be started."""


class AutomationNotPermitted(Exception):
    """Raised when an action would exceed the human-approved workflow."""
