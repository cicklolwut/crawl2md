"""Unit tests for config extensions (ui_mode, dedupe, dedupe_scope)."""

import os

import pytest

from docs2md.config import Config, load_env_config, merge_configs, parse_bool_env


def test_config_new_fields_defaults():
    """Verify ui_mode, dedupe, dedupe_scope default values."""
    config = Config()
    assert config.ui_mode == "plain"
    assert config.dedupe is False
    assert config.dedupe_scope == "body"


def test_config_ui_mode_values():
    """Verify ui_mode accepts valid values."""
    config = Config(ui_mode="plain")
    assert config.ui_mode == "plain"

    config = Config(ui_mode="curses")
    assert config.ui_mode == "curses"


def test_config_dedupe_values():
    """Verify dedupe accepts boolean values."""
    config = Config(dedupe=False)
    assert config.dedupe is False

    config = Config(dedupe=True)
    assert config.dedupe is True


def test_config_dedupe_scope_values():
    """Verify dedupe_scope accepts valid values."""
    config = Config(dedupe_scope="body")
    assert config.dedupe_scope == "body"


def test_parse_bool_env():
    """Verify parse_bool_env correctly parses various string values."""
    assert parse_bool_env("1") is True
    assert parse_bool_env("true") is True
    assert parse_bool_env("True") is True
    assert parse_bool_env("TRUE") is True
    assert parse_bool_env("yes") is True
    assert parse_bool_env("YES") is True
    assert parse_bool_env("on") is True
    assert parse_bool_env("ON") is True

    assert parse_bool_env("0") is False
    assert parse_bool_env("false") is False
    assert parse_bool_env("False") is False
    assert parse_bool_env("no") is False
    assert parse_bool_env("off") is False
    assert parse_bool_env("") is False
    assert parse_bool_env("random") is False


def test_load_env_config_ui_mode(monkeypatch):
    """Verify DOCS2MD_UI_MODE env var is loaded."""
    monkeypatch.setenv("DOCS2MD_UI_MODE", "curses")
    config = load_env_config()
    assert config["ui_mode"] == "curses"


def test_load_env_config_dedupe(monkeypatch):
    """Verify DOCS2MD_DEDUPE env var is loaded."""
    monkeypatch.setenv("DOCS2MD_DEDUPE", "true")
    config = load_env_config()
    assert config["dedupe"] is True

    monkeypatch.setenv("DOCS2MD_DEDUPE", "false")
    config = load_env_config()
    assert config["dedupe"] is False


def test_load_env_config_dedupe_scope(monkeypatch):
    """Verify DOCS2MD_DEDUPE_SCOPE env var is loaded."""
    monkeypatch.setenv("DOCS2MD_DEDUPE_SCOPE", "body")
    config = load_env_config()
    assert config["dedupe_scope"] == "body"


def test_merge_configs_precedence():
    """Verify CLI args override env vars override config file."""
    file_config = {"ui_mode": "plain", "dedupe": False, "dedupe_scope": "body"}
    env_config = {"ui_mode": "curses", "dedupe": True}
    cli_config = {"dedupe": False}

    config = merge_configs(file_config, env_config, cli_config)

    # CLI wins for dedupe
    assert config.dedupe is False
    # Env wins for ui_mode (no CLI override)
    assert config.ui_mode == "curses"
    # File wins for dedupe_scope (no env or CLI override)
    assert config.dedupe_scope == "body"


def test_merge_configs_all_new_fields():
    """Verify all new fields can be set via merge."""
    file_config = {}
    env_config = {}
    cli_config = {"ui_mode": "curses", "dedupe": True, "dedupe_scope": "body"}

    config = merge_configs(file_config, env_config, cli_config)

    assert config.ui_mode == "curses"
    assert config.dedupe is True
    assert config.dedupe_scope == "body"


def test_config_with_all_fields():
    """Verify Config works with all fields including new ones."""
    config = Config(
        start_url="https://example.com",
        base_url="https://example.com",
        output="test-output",
        tags=["tag1", "tag2"],
        restrict_prefix="/docs",
        delay=0.5,
        max_pages=100,
        no_frontmatter=True,
        user_agent="test-agent",
        verbose=True,
        ui_mode="curses",
        dedupe=True,
        dedupe_scope="body",
    )

    assert config.start_url == "https://example.com"
    assert config.base_url == "https://example.com"
    assert config.output == "test-output"
    assert config.tags == ["tag1", "tag2"]
    assert config.restrict_prefix == "/docs"
    assert config.delay == 0.5
    assert config.max_pages == 100
    assert config.no_frontmatter is True
    assert config.user_agent == "test-agent"
    assert config.verbose is True
    assert config.ui_mode == "curses"
    assert config.dedupe is True
    assert config.dedupe_scope == "body"


def test_env_config_multiple_fields(monkeypatch):
    """Verify multiple env vars load correctly together."""
    monkeypatch.setenv("DOCS2MD_START_URL", "https://test.com")
    monkeypatch.setenv("DOCS2MD_UI_MODE", "curses")
    monkeypatch.setenv("DOCS2MD_DEDUPE", "1")
    monkeypatch.setenv("DOCS2MD_DEDUPE_SCOPE", "body")
    monkeypatch.setenv("DOCS2MD_DELAY", "1.5")

    config = load_env_config()

    assert config["start_url"] == "https://test.com"
    assert config["ui_mode"] == "curses"
    assert config["dedupe"] is True
    assert config["dedupe_scope"] == "body"
    assert config["delay"] == 1.5
