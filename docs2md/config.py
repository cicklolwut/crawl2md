"""
Configuration handling for docs2md.

Supports loading configuration from:
1. TOML config files (docs2md.toml)
2. Environment variables (DOCS2MD_*)
3. CLI arguments

Precedence (highest to lowest): CLI > Environment > Config file > Defaults
"""

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

if sys.version_info >= (3, 11):
    import tomllib
else:
    try:
        import tomli as tomllib
    except ImportError:
        tomllib = None  # type: ignore


@dataclass
class Config:
    """Configuration container for docs2md."""

    start_url: Optional[str] = None
    base_url: Optional[str] = None
    output: str = "docs-md"
    tags: List[str] = field(default_factory=list)
    restrict_prefix: Optional[str] = None
    exclude_patterns: List[str] = field(default_factory=list)
    delay: float = 0.3
    max_pages: Optional[int] = None
    no_frontmatter: bool = False
    user_agent: str = "docs2md/0.1.0 (Documentation Crawler)"
    verbose: bool = False
    ui_mode: str = "plain"
    dedupe: bool = False
    dedupe_scope: str = "body"
    scroll_lines: int = 0  # 0 means auto (half-page), >0 means fixed step
    max_log_lines: int = 0  # 0 means unlimited, >0 means max buffer size


def find_config_file() -> Optional[Path]:
    """
    Search for docs2md.toml in standard locations.

    Search order:
    1. Current working directory
    2. $XDG_CONFIG_HOME/docs2md/docs2md.toml
    3. $HOME/.config/docs2md/docs2md.toml

    Returns the first found config file path, or None if not found.
    """
    cwd_config = Path.cwd() / "docs2md.toml"
    if cwd_config.is_file():
        return cwd_config

    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config_home:
        xdg_config = Path(xdg_config_home) / "docs2md" / "docs2md.toml"
        if xdg_config.is_file():
            return xdg_config

    home = os.environ.get("HOME")
    if home:
        home_config = Path(home) / ".config" / "docs2md" / "docs2md.toml"
        if home_config.is_file():
            return home_config

    return None


def load_config_file(path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Load configuration from a TOML file.

    Args:
        path: Explicit path to config file. If None, searches standard locations.

    Returns:
        Dictionary of configuration values from the [docs2md] table,
        or empty dict if no config file found or tomllib not available.
    """
    if tomllib is None:
        return {}

    if path is None:
        path = find_config_file()

    if path is None or not path.is_file():
        return {}

    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
        return data.get("docs2md", {})
    except tomllib.TOMLDecodeError as e:
        print(f"Warning: TOML syntax error in {path}: {e}", file=sys.stderr)
        return {}
    except Exception:
        return {}


def parse_bool_env(value: str) -> bool:
    """Parse a boolean from an environment variable string."""
    return value.lower() in ("1", "true", "yes", "on")


def load_env_config() -> Dict[str, Any]:
    """
    Load configuration from environment variables.

    Supported variables:
    - DOCS2MD_START_URL
    - DOCS2MD_BASE_URL
    - DOCS2MD_OUTPUT
    - DOCS2MD_TAGS (comma-separated)
    - DOCS2MD_RESTRICT_PREFIX
    - DOCS2MD_EXCLUDE_PATTERNS (comma-separated)
    - DOCS2MD_DELAY
    - DOCS2MD_MAX_PAGES
    - DOCS2MD_NO_FRONTMATTER
    - DOCS2MD_USER_AGENT
    - DOCS2MD_VERBOSE
    - DOCS2MD_UI_MODE
    - DOCS2MD_DEDUPE
    - DOCS2MD_DEDUPE_SCOPE
    - DOCS2MD_SCROLL_LINES
    - DOCS2MD_MAX_LOG_LINES

    Returns:
        Dictionary of configuration values from environment.
    """
    config: Dict[str, Any] = {}

    if "DOCS2MD_START_URL" in os.environ:
        config["start_url"] = os.environ["DOCS2MD_START_URL"]

    if "DOCS2MD_BASE_URL" in os.environ:
        config["base_url"] = os.environ["DOCS2MD_BASE_URL"]

    if "DOCS2MD_OUTPUT" in os.environ:
        config["output"] = os.environ["DOCS2MD_OUTPUT"]

    if "DOCS2MD_TAGS" in os.environ:
        tags_str = os.environ["DOCS2MD_TAGS"].strip()
        if tags_str:
            config["tags"] = [t.strip() for t in tags_str.split(",") if t.strip()]

    if "DOCS2MD_RESTRICT_PREFIX" in os.environ:
        config["restrict_prefix"] = os.environ["DOCS2MD_RESTRICT_PREFIX"]

    if "DOCS2MD_EXCLUDE_PATTERNS" in os.environ:
        patterns_str = os.environ["DOCS2MD_EXCLUDE_PATTERNS"].strip()
        if patterns_str:
            config["exclude_patterns"] = [p.strip() for p in patterns_str.split(",") if p.strip()]

    if "DOCS2MD_DELAY" in os.environ:
        try:
            delay = float(os.environ["DOCS2MD_DELAY"])
            if delay >= 0:
                config["delay"] = delay
        except ValueError:
            pass

    if "DOCS2MD_MAX_PAGES" in os.environ:
        try:
            max_pages = int(os.environ["DOCS2MD_MAX_PAGES"])
            if max_pages > 0:
                config["max_pages"] = max_pages
        except ValueError:
            pass

    if "DOCS2MD_NO_FRONTMATTER" in os.environ:
        config["no_frontmatter"] = parse_bool_env(os.environ["DOCS2MD_NO_FRONTMATTER"])

    if "DOCS2MD_USER_AGENT" in os.environ:
        config["user_agent"] = os.environ["DOCS2MD_USER_AGENT"]

    if "DOCS2MD_VERBOSE" in os.environ:
        config["verbose"] = parse_bool_env(os.environ["DOCS2MD_VERBOSE"])

    if "DOCS2MD_UI_MODE" in os.environ:
        config["ui_mode"] = os.environ["DOCS2MD_UI_MODE"]

    if "DOCS2MD_DEDUPE" in os.environ:
        config["dedupe"] = parse_bool_env(os.environ["DOCS2MD_DEDUPE"])

    if "DOCS2MD_DEDUPE_SCOPE" in os.environ:
        config["dedupe_scope"] = os.environ["DOCS2MD_DEDUPE_SCOPE"]

    if "DOCS2MD_SCROLL_LINES" in os.environ:
        try:
            scroll_lines = int(os.environ["DOCS2MD_SCROLL_LINES"])
            if scroll_lines >= 0:  # Accept 0 or positive
                config["scroll_lines"] = scroll_lines
        except ValueError:
            pass  # Ignore invalid values, keep default

    if "DOCS2MD_MAX_LOG_LINES" in os.environ:
        try:
            max_log_lines = int(os.environ["DOCS2MD_MAX_LOG_LINES"])
            if max_log_lines >= 0:  # Accept 0 (unlimited) or positive
                config["max_log_lines"] = max_log_lines
        except ValueError:
            pass  # Ignore invalid values, keep default

    return config


def merge_configs(
    file_config: Dict[str, Any], env_config: Dict[str, Any], cli_config: Dict[str, Any]
) -> Config:
    """
    Merge configuration from all sources with proper precedence.

    Precedence (highest to lowest): CLI > Environment > Config file > Defaults

    Args:
        file_config: Configuration from TOML file
        env_config: Configuration from environment variables
        cli_config: Configuration from CLI arguments

    Returns:
        Merged Config object with final values.
    """
    config = Config()

    for key, value in file_config.items():
        if hasattr(config, key) and value is not None:
            if key == "delay" and isinstance(value, (int, float)):
                if value >= 0:
                    setattr(config, key, value)
            elif key == "max_pages" and isinstance(value, int):
                if value > 0:
                    setattr(config, key, value)
            else:
                setattr(config, key, value)

    for key, value in env_config.items():
        if hasattr(config, key) and value is not None:
            setattr(config, key, value)

    for key, value in cli_config.items():
        if hasattr(config, key) and value is not None:
            setattr(config, key, value)

    return config


def resolve_config(cli_args: Dict[str, Any]) -> Config:
    """
    Resolve final configuration from all sources.

    Args:
        cli_args: Dictionary of CLI argument values (may contain None for unset options)

    Returns:
        Final merged Config object.
    """
    file_config = load_config_file()
    env_config = load_env_config()

    cli_config = {k: v for k, v in cli_args.items() if v is not None}

    if "tags" in cli_config and cli_config["tags"] == []:
        del cli_config["tags"]

    if "exclude_patterns" in cli_config and cli_config["exclude_patterns"] == []:
        del cli_config["exclude_patterns"]

    return merge_configs(file_config, env_config, cli_config)
