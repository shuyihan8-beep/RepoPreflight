from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml


CONFIG_FILENAME = ".repopreflight.yml"
HEALTH_CHECK_IDS = ("readme", "license", "gitignore")
SEVERITIES = {"warning", "fail"}


class ConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class HealthCheckConfig:
    enabled: bool = True
    severity: str = "warning"


@dataclass(frozen=True)
class HealthConfig:
    readme: HealthCheckConfig = field(default_factory=HealthCheckConfig)
    license: HealthCheckConfig = field(default_factory=HealthCheckConfig)
    gitignore: HealthCheckConfig = field(default_factory=HealthCheckConfig)


@dataclass(frozen=True)
class RepoPreflightConfig:
    health: HealthConfig = field(default_factory=HealthConfig)
    ignore: tuple[str, ...] = ()


def _parse_health_check(check_id: str, value: Any) -> HealthCheckConfig:
    if isinstance(value, bool):
        return HealthCheckConfig(enabled=value)
    if not isinstance(value, dict):
        raise ConfigurationError(
            f"health.{check_id} must be a boolean or a mapping"
        )

    unknown_keys = set(value) - {"enabled", "severity"}
    if unknown_keys:
        raise ConfigurationError(
            f"health.{check_id} contains unknown key: {sorted(unknown_keys)[0]}"
        )

    enabled = value.get("enabled", True)
    severity = value.get("severity", "warning")
    if not isinstance(enabled, bool):
        raise ConfigurationError(f"health.{check_id}.enabled must be a boolean")
    if severity not in SEVERITIES:
        raise ConfigurationError(
            f"health.{check_id}.severity must be one of: fail, warning"
        )
    return HealthCheckConfig(enabled=enabled, severity=severity)


def _parse_ignore(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ConfigurationError("ignore must be a list of relative paths")

    paths: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ConfigurationError("ignore entries must be non-empty strings")
        normalized = item.strip().replace("\\", "/").rstrip("/")
        path = PurePosixPath(normalized)
        if path.is_absolute() or normalized == "." or ".." in path.parts:
            raise ConfigurationError(f"ignore path must stay inside the repository: {item}")
        paths.append(path.as_posix())
    return tuple(paths)


def load_config(repository: Path) -> RepoPreflightConfig:
    config_path = repository / CONFIG_FILENAME
    if not config_path.exists():
        return RepoPreflightConfig()

    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ConfigurationError(f"cannot parse {CONFIG_FILENAME}: {error}") from error

    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ConfigurationError(f"{CONFIG_FILENAME} must contain a mapping")

    unknown_keys = set(data) - {"health", "ignore"}
    if unknown_keys:
        raise ConfigurationError(
            f"unknown configuration key: {sorted(unknown_keys)[0]}"
        )

    health_data = data.get("health", {})
    if health_data is None:
        health_data = {}
    if not isinstance(health_data, dict):
        raise ConfigurationError("health must be a mapping")

    unknown_health = set(health_data) - set(HEALTH_CHECK_IDS)
    if unknown_health:
        raise ConfigurationError(
            f"unknown health check: {sorted(unknown_health)[0]}"
        )

    checks = {
        check_id: _parse_health_check(check_id, health_data.get(check_id, {}))
        for check_id in HEALTH_CHECK_IDS
    }
    return RepoPreflightConfig(
        health=HealthConfig(**checks),
        ignore=_parse_ignore(data.get("ignore", [])),
    )
