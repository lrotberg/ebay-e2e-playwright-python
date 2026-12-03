"""Typed run settings, layered from a YAML profile, a ``.env`` file and environment variables.

Precedence, lowest to highest:

1. Defaults declared on :class:`Settings`.
2. ``config/profiles/<TEST_PROFILE>.yaml`` (``TEST_PROFILE`` defaults to ``local``).
3. ``.env`` in the project root, if present. It never overrides a variable already set.
4. Environment variables set in the shell.

Every setting can be overridden by the upper-case environment variable of the same
name, for example ``HEADLESS=true`` or ``MAX_PAGES=3``.

A profile only labels or tunes a run (headless, timeouts, paging cap, log level).
Code must never branch on the profile name.
"""

import os
from dataclasses import dataclass, fields
from functools import cache
from typing import Any, get_type_hints

import yaml
from dotenv import load_dotenv

from config.paths import PROFILES_DIR, PROJECT_ROOT

PROFILE_ENV_VAR = "TEST_PROFILE"
"""Environment variable that selects the profile."""

DEFAULT_PROFILE = "local"
"""Profile used when ``TEST_PROFILE`` is not set."""

_TRUE_VALUES = {"1", "true", "yes", "on"}
_FALSE_VALUES = {"0", "false", "no", "off"}
_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


class SettingsError(Exception):
    """Raised when a profile is missing, has an unknown key, or a value is invalid."""


@dataclass(frozen=True)
class Settings:
    """Settings for one test run.

    Attributes:
        profile: Name of the active profile. Shown in the report, never branched on.
        base_url: eBay home page the flow starts from.
        locale: Browser locale. Pinned so prices and labels render in one language.
        currency: Currency the prices are expected in, as an ISO 4217 code.
        headless: Run the browser without a window.
        slow_mo: Delay in milliseconds added to every browser action.
        timeout_ms: Default timeout for locator actions and assertions.
        navigation_timeout_ms: Timeout for page loads and navigations.
        viewport_width: Browser viewport width in pixels.
        viewport_height: Browser viewport height in pixels.
        max_pages: Most result pages the search may walk through.
        log_level: Python logging level name.
    """

    profile: str = DEFAULT_PROFILE
    base_url: str = "https://www.ebay.com"
    locale: str = "en-US"
    currency: str = "USD"
    headless: bool = True
    slow_mo: int = 0
    timeout_ms: int = 10_000
    navigation_timeout_ms: int = 30_000
    viewport_width: int = 1440
    viewport_height: int = 900
    max_pages: int = 5
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        """Normalize the log level to upper case, then reject values that would make a run meaningless."""
        object.__setattr__(self, "log_level", self.log_level.upper())
        for name in ("timeout_ms", "navigation_timeout_ms", "viewport_width", "viewport_height", "max_pages"):
            if getattr(self, name) <= 0:
                raise SettingsError(f"{name} must be positive, got {getattr(self, name)}")
        if self.slow_mo < 0:
            raise SettingsError(f"slow_mo must not be negative, got {self.slow_mo}")
        if self.log_level not in _LOG_LEVELS:
            raise SettingsError(f"log_level must be one of {sorted(_LOG_LEVELS)}, got {self.log_level!r}")


SETTING_ENV_VARS: dict[str, str] = {
    field.name: field.name.upper() for field in fields(Settings) if field.name != "profile"
}
"""Every setting a profile or the environment can set, mapped to the variable that overrides it.

``profile`` is not listed: it is chosen by :data:`PROFILE_ENV_VAR`, not set as a value.

Example:
    >>> SETTING_ENV_VARS["max_pages"]
    'MAX_PAGES'
"""


def load_settings(profile: str | None = None) -> Settings:
    """Build settings from the profile file, ``.env`` and environment variables.

    Args:
        profile: Profile name to load. When omitted, ``TEST_PROFILE`` is used,
            then :data:`DEFAULT_PROFILE`.

    Returns:
        The resolved, validated settings.

    Raises:
        SettingsError: When the profile file is missing, is not valid YAML, contains
            an unknown key, or a value cannot be converted to the setting's type.

    Example:
        >>> load_settings("ci").max_pages
        3
    """
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    name = profile or os.getenv(PROFILE_ENV_VAR) or DEFAULT_PROFILE
    profile_values = _read_profile(name)

    types = get_type_hints(Settings)
    values: dict[str, Any] = {"profile": name}
    for setting, env_var in SETTING_ENV_VARS.items():
        env_value = os.getenv(env_var)
        if env_value is not None:
            values[setting] = _coerce(setting, env_value, types[setting])
        elif setting in profile_values:
            values[setting] = _coerce(setting, profile_values[setting], types[setting])
    return Settings(**values)


@cache
def get_settings() -> Settings:
    """Return the settings for this process, loading them on the first call.

    Returns:
        The same :class:`Settings` instance on every call.
    """
    return load_settings()


def _read_profile(name: str) -> dict[str, Any]:
    """Read ``config/profiles/<name>.yaml`` and reject keys that are not settings."""
    path = PROFILES_DIR / f"{name}.yaml"
    if not path.is_file():
        available = sorted(p.stem for p in PROFILES_DIR.glob("*.yaml"))
        raise SettingsError(f"Profile {name!r} not found at {path}. Available: {available}")

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as error:
        raise SettingsError(f"Profile {path} is not valid YAML: {error}") from error
    if not isinstance(data, dict):
        raise SettingsError(f"Profile {path} must be a mapping of setting names to values")

    unknown = set(data) - SETTING_ENV_VARS.keys()
    if unknown:
        raise SettingsError(f"Unknown keys in {path}: {sorted(unknown)}")
    return data


def _coerce(name: str, value: Any, target: type) -> Any:
    """Convert a YAML or environment value to the setting's declared type."""
    if target is bool:
        if isinstance(value, bool):
            return value
        text = str(value).strip().lower()
        if text in _TRUE_VALUES:
            return True
        if text in _FALSE_VALUES:
            return False
        raise SettingsError(f"{name} must be a boolean, got {value!r}")

    if target is int:
        if isinstance(value, bool) or (isinstance(value, float) and not value.is_integer()):
            raise SettingsError(f"{name} must be an integer, got {value!r}")
        try:
            return int(value)
        except (TypeError, ValueError):
            raise SettingsError(f"{name} must be an integer, got {value!r}") from None

    return str(value)
