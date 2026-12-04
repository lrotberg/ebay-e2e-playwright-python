"""Smoke test: the browser setup reaches eBay and the report receives a screenshot.

It checks the test harness, not a requested scenario, so it is marked ``smoke``, not ``e2e``.
"""

import re

import allure
import pytest
from playwright.sync_api import Page, expect

pytestmark = [pytest.mark.smoke, allure.feature("Smoke")]


def test_home_page_opens(page: Page) -> None:
    page.goto("/")

    expect(page).to_have_title(re.compile("eBay"))
    allure.attach(page.screenshot(), name="Home page", attachment_type=allure.attachment_type.PNG)
