"""Unit tests for load_settings: layering of profile, ``.env`` and environment, and rejected values."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import allure
import pytest
import yaml

import config.settings as settings_module
from config.settings import PROFILE_ENV_VAR, SETTING_ENV_VARS, Settings, SettingsError, load_settings

pytestmark = [pytest.mark.unit, allure.feature("Settings")]

ENV_NAMES = [*SETTING_ENV_VARS.values(), PROFILE_ENV_VAR]
REAL_PROFILES_DIR = settings_module.PROFILES_DIR


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Run each test with none of the setting variables set and no ``.env`` file.

    Each variable is set and then deleted through ``monkeypatch``, so it is recorded
    even when it was not set before. At teardown ``monkeypatch`` restores the original
    state, which also removes values that ``load_dotenv`` wrote during the test.

    Returns:
        The temporary folder that stands in for the project root.
    """
    for name in ENV_NAMES:
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    monkeypatch.setattr(settings_module, "PROJECT_ROOT", tmp_path)
    return tmp_path


@pytest.fixture
def write_profile(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[[str, str], None]:
    """Point the profiles folder at a temporary one and return a function that writes a profile."""
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    monkeypatch.setattr(settings_module, "PROFILES_DIR", profiles)

    def write(name: str, text: str) -> None:
        (profiles / f"{name}.yaml").write_text(text, encoding="utf-8")

    return write


@pytest.mark.parametrize("profile", ["local", "ci"])
def test_project_profile_values_are_applied(profile: str) -> None:
    expected = yaml.safe_load((REAL_PROFILES_DIR / f"{profile}.yaml").read_text(encoding="utf-8"))

    settings = load_settings(profile)

    assert settings.profile == profile
    for key, value in expected.items():
        assert getattr(settings, key) == value, key


def test_default_profile_is_local() -> None:
    assert load_settings().profile == "local"


def test_test_profile_variable_selects_the_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEST_PROFILE", "ci")

    assert load_settings().profile == "ci"


def test_profile_argument_wins_over_test_profile_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEST_PROFILE", "ci")

    assert load_settings("local").profile == "local"


def test_class_defaults_fill_keys_the_profile_omits(write_profile: Callable[[str, str], None]) -> None:
    write_profile("minimal", "max_pages: 2\n")

    settings = load_settings("minimal")

    assert settings.max_pages == 2
    assert settings.base_url == Settings().base_url
    assert settings.timeout_ms == Settings().timeout_ms


@pytest.mark.parametrize(
    ("variable", "raw", "attribute", "expected"),
    [
        pytest.param("MAX_PAGES", "7", "max_pages", 7, id="integer"),
        pytest.param("HEADLESS", "false", "headless", False, id="boolean-false"),
        pytest.param("HEADLESS", "YES", "headless", True, id="boolean-yes-any-case"),
        pytest.param("LOG_LEVEL", "debug", "log_level", "DEBUG", id="log-level-any-case"),
        pytest.param("BASE_URL", "https://example.test", "base_url", "https://example.test", id="text"),
    ],
)
def test_environment_variable_overrides_profile(
    monkeypatch: pytest.MonkeyPatch, variable: str, raw: str, attribute: str, expected: Any
) -> None:
    monkeypatch.setenv(variable, raw)

    assert getattr(load_settings("local"), attribute) == expected


def test_dotenv_file_overrides_profile(isolated_env: Path) -> None:
    (isolated_env / ".env").write_text("MAX_PAGES=4\n", encoding="utf-8")

    assert load_settings("local").max_pages == 4


def test_shell_variable_wins_over_dotenv_file(isolated_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (isolated_env / ".env").write_text("MAX_PAGES=4\n", encoding="utf-8")
    monkeypatch.setenv("MAX_PAGES", "9")

    assert load_settings("local").max_pages == 9


@pytest.mark.parametrize(
    ("variable", "raw", "message"),
    [
        pytest.param("MAX_PAGES", "abc", "must be an integer", id="integer-not-a-number"),
        pytest.param("MAX_PAGES", "0", "must be positive", id="integer-zero"),
        pytest.param("TIMEOUT_MS", "1.5", "must be an integer", id="integer-decimal"),
        pytest.param("SLOW_MO", "-1", "must not be negative", id="slow-mo-negative"),
        pytest.param("HEADLESS", "maybe", "must be a boolean", id="boolean-unknown-word"),
        pytest.param("LOG_LEVEL", "verbose", "log_level must be one of", id="log-level-unknown"),
    ],
)
def test_invalid_environment_value_is_rejected(
    monkeypatch: pytest.MonkeyPatch, variable: str, raw: str, message: str
) -> None:
    monkeypatch.setenv(variable, raw)

    with pytest.raises(SettingsError, match=message):
        load_settings("local")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("headless: [\n", "not valid YAML", id="broken-yaml"),
        pytest.param("colour: red\n", "Unknown keys", id="unknown-key"),
        pytest.param("timeout_ms: 1.5\n", "must be an integer", id="integer-decimal"),
        pytest.param("headless: maybe\n", "must be a boolean", id="boolean-unknown-word"),
        pytest.param("- a\n", "must be a mapping", id="not-a-mapping"),
    ],
)
def test_invalid_profile_file_is_rejected(
    write_profile: Callable[[str, str], None], text: str, message: str
) -> None:
    write_profile("broken", text)

    with pytest.raises(SettingsError, match=message):
        load_settings("broken")


def test_missing_profile_is_rejected() -> None:
    with pytest.raises(SettingsError, match="not found"):
        load_settings("staging")
