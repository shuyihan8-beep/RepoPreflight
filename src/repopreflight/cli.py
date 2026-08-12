import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from repopreflight.config import ConfigurationError, load_config
from repopreflight.health import check_repository_health
from repopreflight.scanner import scan_repository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repopreflight",
        description="Scan a repository for potentially leaked secrets.",
    )
    parser.add_argument("repository", type=Path, help="Path to the repository to scan")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    repository: Path = args.repository

    if not repository.is_dir():
        build_parser().error(f"repository is not a directory: {repository}")

    try:
        config = load_config(repository)
    except ConfigurationError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 2

    findings = scan_repository(repository, ignored_paths=config.ignore)
    health_results = check_repository_health(repository, config.health)

    print("RepoPreflight")
    print("\nSecrets")
    if findings:
        for finding in findings:
            print(
                f"{finding.path}:{finding.line_number}: "
                f"{finding.rule_id} [{finding.severity}]"
            )
    else:
        print("PASS - No secrets detected")

    print("\nRepository Health")
    for result in health_results:
        print(f"{result.status.upper()} - {result.description}")

    health_failed = any(result.status == "fail" for result in health_results)
    if findings or health_failed:
        overall_result = "FAIL"
    elif any(result.status == "warning" for result in health_results):
        overall_result = "WARNING"
    else:
        overall_result = "PASS"
    print(f"\nOverall result: {overall_result}")

    return 1 if findings or health_failed else 0
