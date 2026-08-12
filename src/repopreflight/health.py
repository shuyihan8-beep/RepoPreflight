from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from repopreflight.config import HealthCheckConfig, HealthConfig


@dataclass(frozen=True)
class HealthCheckResult:
    id: str
    description: str
    status: str
    severity: str


def _result(
    check_id: str,
    label: str,
    found: bool,
    config: HealthCheckConfig,
) -> HealthCheckResult:
    return HealthCheckResult(
        id=check_id,
        description=f"{label} {'found' if found else 'missing'}",
        status="pass" if found else config.severity,
        severity=config.severity,
    )


def check_repository_health(
    repository: Path,
    config: Optional[HealthConfig] = None,
) -> list[HealthCheckResult]:
    config = config or HealthConfig()
    root_files = {
        path.name.lower()
        for path in repository.iterdir()
        if path.is_file()
    }

    readme_found = bool(
        root_files.intersection({"readme.md", "readme.rst", "readme.txt", "readme"})
    )
    license_found = bool(
        root_files.intersection({"license", "license.md", "license.txt", "copying"})
    )
    gitignore_found = ".gitignore" in root_files

    checks = (
        ("readme", "README", readme_found, config.readme),
        ("license", "LICENSE", license_found, config.license),
        ("gitignore", ".gitignore", gitignore_found, config.gitignore),
    )
    return [
        _result(check_id, label, found, check_config)
        for check_id, label, found, check_config in checks
        if check_config.enabled
    ]
