"""Shared pytest fixtures: the run settings and the browser setup built from them.

pytest-playwright provides the ``browser``, ``context`` and ``page`` fixtures. The
fixtures here feed them the active profile's settings, so every test gets the same
locale, viewport, timeouts and headed or headless mode.
"""

from typing import Any

import pytest
from playwright.sync_api import BrowserContext, expect

from config.settings import Settings, get_settings


@pytest.fixture(scope="session")
def settings() -> Settings:
    """Return the settings of the active profile (``TEST_PROFILE``, default ``local``)."""
    return get_settings()


@pytest.fixture(scope="session")
def browser_type_launch_args(
    browser_type_launch_args: dict[str, Any], pytestconfig: pytest.Config, settings: Settings
) -> dict[str, Any]:
    """Launch the browser headed or headless, and with ``slow_mo``, as the settings say.

    The ``--headed`` command-line flag still forces a visible browser.
    eBay answers a headless browser with 403, so both profiles run headed; CI uses
    a virtual display (``xvfb-run``).
    """
    headless = settings.headless and not pytestconfig.getoption("headed")
    return {**browser_type_launch_args, "headless": headless, "slow_mo": settings.slow_mo}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any], settings: Settings) -> dict[str, Any]:
    """Open every browser context with the configured base URL, locale and viewport.

    The locale is pinned so prices and labels render in one language and currency.
    """
    return {
        **browser_context_args,
        "base_url": settings.base_url,
        "locale": settings.locale,
        "viewport": {"width": settings.viewport_width, "height": settings.viewport_height},
    }


@pytest.fixture(scope="session", autouse=True)
def assertion_timeout(settings: Settings) -> None:
    """Make Playwright's ``expect`` assertions wait up to the configured timeout."""
    expect.set_options(timeout=settings.timeout_ms)


@pytest.fixture
def context(context: BrowserContext, settings: Settings) -> BrowserContext:
    """Apply the configured timeouts to the context, so pages opened in new tabs get them too."""
    context.set_default_timeout(settings.timeout_ms)
    context.set_default_navigation_timeout(settings.navigation_timeout_ms)
    return context
