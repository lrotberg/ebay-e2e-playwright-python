"""Shared pytest fixtures: the run settings and the browser setup built from them.

pytest-playwright provides the ``browser``, ``context`` and ``page`` fixtures. The
fixtures here feed them the active profile's settings, so every test gets the same
locale, maximized window, timeouts and headed or headless mode.

When a browser test fails, pytest-playwright keeps a screenshot and a trace
(``--screenshot=only-on-failure`` and ``--tracing=retain-on-failure`` in
``pyproject.toml``), and :func:`pytest_runtest_makereport` attaches both to the
Allure report.
"""

import logging
from collections.abc import Generator
from pathlib import Path
from typing import Any

import allure
import pytest
from playwright.sync_api import BrowserContext, expect

from config.settings import Settings, get_settings

PROJECT_LOGGER = "ebay"
"""Parent logger of the project's modules; its level comes from the ``log_level`` setting."""

PLAYWRIGHT_TRACE_TYPE = "application/vnd.allure.playwright-trace"
"""Allure 3 content type that opens an attached trace.zip in the Playwright trace viewer."""


def pytest_configure(config: pytest.Config) -> None:
    """Set the project logger to the configured level before tests are collected.

    pytest captures the records for each test, and Allure attaches them as the
    test's ``log``.
    """
    logging.getLogger(PROJECT_LOGGER).setLevel(get_settings().log_level)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Attach the screenshot and trace that pytest-playwright kept for a failed test.

    pytest-playwright saves them while it builds the teardown report and lists them
    in ``report.user_properties``, with paths relative to the folder pytest was
    started from.
    """
    report = yield
    if report.when == "teardown":
        start_dir = item.config.invocation_params.dir
        for kind, path in report.user_properties:
            file = Path(start_dir, path)
            if kind == "playwright_screenshot":
                allure.attach.file(file, name="Screenshot on failure", attachment_type=allure.attachment_type.PNG)
            elif kind == "playwright_trace":
                allure.attach.file(file, name="Playwright trace", attachment_type=PLAYWRIGHT_TRACE_TYPE, extension="zip")
    return report


@pytest.fixture(scope="session")
def settings() -> Settings:
    """Return the settings of the active profile (``TEST_PROFILE``, default ``local``)."""
    return get_settings()


@pytest.fixture(scope="session")
def browser_type_launch_args(
    browser_type_launch_args: dict[str, Any], pytestconfig: pytest.Config, settings: Settings
) -> dict[str, Any]:
    """Launch the browser maximized, headed or headless, and with ``slow_mo``, as the settings say.

    The ``--headed`` command-line flag still forces a visible browser.
    eBay answers a headless browser with 403, so both profiles run headed; CI uses
    a virtual display (``xvfb-run``).
    """
    headless = settings.headless and not pytestconfig.getoption("headed")
    args = [*browser_type_launch_args.get("args", []), "--start-maximized"]
    return {**browser_type_launch_args, "headless": headless, "slow_mo": settings.slow_mo, "args": args}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any], settings: Settings) -> dict[str, Any]:
    """Open every browser context with the configured base URL and locale, filling the maximized window.

    ``no_viewport`` lets the page take the window's size instead of a fixed one
    (decision 27). The locale is pinned so labels render in one language. It does
    not set the currency: eBay picks that from the country the tests run from.
    """
    return {
        **browser_context_args,
        "base_url": settings.base_url,
        "locale": settings.locale,
        "no_viewport": True,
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
