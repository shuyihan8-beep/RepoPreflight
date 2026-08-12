from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Sequence

from repopreflight.rules import RULES, Rule


IGNORED_DIRECTORIES = frozenset({".git", "node_modules", ".venv", "dist", "build"})


@dataclass(frozen=True)
class Finding:
    path: Path
    line_number: int
    rule_id: str
    severity: str


def _text_lines(path: Path) -> Iterator[tuple[int, str]]:
    try:
        with path.open("r", encoding="utf-8", errors="strict") as handle:
            for line_number, line in enumerate(handle, start=1):
                yield line_number, line
    except (OSError, UnicodeDecodeError):
        return


def _is_ignored(path: Path, repository: Path, additional_paths: Sequence[str]) -> bool:
    relative = path.relative_to(repository)
    if any(part in IGNORED_DIRECTORIES for part in relative.parts):
        return True
    relative_name = relative.as_posix()
    return any(
        relative_name == ignored or relative_name.startswith(f"{ignored}/")
        for ignored in additional_paths
    )


def scan_repository(
    repository: Path,
    rules: Sequence[Rule] = RULES,
    ignored_paths: Sequence[str] = (),
) -> list[Finding]:
    repository = repository.resolve()
    findings: list[Finding] = []

    for path in repository.rglob("*"):
        if not path.is_file():
            continue
        if _is_ignored(path, repository, ignored_paths):
            continue

        for line_number, line in _text_lines(path):
            for rule in rules:
                if rule.pattern.search(line):
                    findings.append(
                        Finding(
                            path=path.relative_to(repository),
                            line_number=line_number,
                            rule_id=rule.id,
                            severity=rule.severity,
                        )
                    )

    return findings
