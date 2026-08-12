import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from preshipcheck.cli import main
from preshipcheck.config import ConfigurationError, load_config
from preshipcheck.health import check_repository_health
from preshipcheck.scanner import scan_repository


class ConfigurationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.repository = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write(self, relative_path: str, content: str = "placeholder\n") -> None:
        path = self.repository / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def configured_results(self):
        config = load_config(self.repository)
        return check_repository_health(self.repository, config.health)

    def run_cli(self) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = main([str(self.repository)])
        return exit_code, stdout.getvalue(), stderr.getvalue()

    def test_no_configuration_file_uses_defaults(self) -> None:
        config = load_config(self.repository)

        self.assertEqual(config.ignore, ())
        self.assertTrue(config.health.readme.enabled)
        self.assertEqual(config.health.readme.severity, "warning")
        self.assertEqual(
            [result.status for result in self.configured_results()],
            ["warning", "warning", "warning"],
        )

    def test_legacy_configuration_filename_is_not_loaded(self) -> None:
        legacy_name = "." + "repo" + "preflight.yml"
        self.write(legacy_name, "health:\n  readme: false\n")

        config = load_config(self.repository)

        self.assertTrue(config.health.readme.enabled)

    def test_readme_check_can_be_disabled_with_boolean(self) -> None:
        self.write(".preshipcheck.yml", "health:\n  readme: false\n")

        self.assertNotIn("readme", [result.id for result in self.configured_results()])

    def test_license_check_can_be_disabled(self) -> None:
        self.write(
            ".preshipcheck.yml",
            "health:\n  license:\n    enabled: false\n",
        )

        self.assertNotIn("license", [result.id for result in self.configured_results()])

    def test_gitignore_check_can_be_disabled(self) -> None:
        self.write(".preshipcheck.yml", "health:\n  gitignore: false\n")

        self.assertNotIn("gitignore", [result.id for result in self.configured_results()])

    def test_warning_severity_does_not_fail(self) -> None:
        self.write(
            ".preshipcheck.yml",
            "health:\n  readme:\n    severity: warning\n",
        )

        exit_code, output, error = self.run_cli()

        self.assertEqual(exit_code, 0)
        self.assertIn("WARNING - README missing", output)
        self.assertEqual(error, "")

    def test_fail_severity_is_reflected_in_health_result(self) -> None:
        self.write(
            ".preshipcheck.yml",
            "health:\n  gitignore:\n    enabled: true\n    severity: fail\n",
        )

        result = next(
            result for result in self.configured_results() if result.id == "gitignore"
        )

        self.assertEqual((result.status, result.severity), ("fail", "fail"))

    def test_fail_level_health_issue_returns_one(self) -> None:
        self.write(
            ".preshipcheck.yml",
            "health:\n  gitignore:\n    enabled: true\n    severity: fail\n",
        )

        exit_code, output, error = self.run_cli()

        self.assertEqual(exit_code, 1)
        self.assertIn("FAIL - .gitignore missing", output)
        self.assertIn("Overall result: FAIL", output)
        self.assertEqual(error, "")

    def test_custom_ignored_directory_is_not_scanned(self) -> None:
        self.write(".preshipcheck.yml", "ignore:\n  - fixtures/\n")
        self.write("fixtures/secret.env", "API_KEY=test_secret_123\n")
        config = load_config(self.repository)

        self.assertEqual(
            scan_repository(self.repository, ignored_paths=config.ignore),
            [],
        )

    def test_custom_ignored_file_is_not_scanned(self) -> None:
        self.write(".preshipcheck.yml", "ignore:\n  - local-config.txt\n")
        self.write("local-config.txt", "API_KEY=test_secret_123\n")
        config = load_config(self.repository)

        self.assertEqual(
            scan_repository(self.repository, ignored_paths=config.ignore),
            [],
        )

    def test_invalid_yaml_returns_configuration_error(self) -> None:
        self.write(".preshipcheck.yml", "health: [\n")

        exit_code, output, error = self.run_cli()

        self.assertEqual(exit_code, 2)
        self.assertEqual(output, "")
        self.assertIn("Configuration error: cannot parse .preshipcheck.yml", error)

    def test_invalid_severity_returns_configuration_error(self) -> None:
        self.write(
            ".preshipcheck.yml",
            "health:\n  readme:\n    severity: critical\n",
        )

        exit_code, output, error = self.run_cli()

        self.assertEqual(exit_code, 2)
        self.assertEqual(output, "")
        self.assertIn("health.readme.severity must be one of: fail, warning", error)

    def test_secret_scanning_behavior_is_unchanged(self) -> None:
        self.write("README.md")
        self.write("LICENSE")
        self.write(".gitignore", "*.pyc\n")
        self.write("secret.env", "API_KEY=test_secret_123\n")

        exit_code, output, _ = self.run_cli()

        self.assertEqual(exit_code, 1)
        self.assertIn("secret.env:1: generic-api-key [high]", output)

    def test_default_cli_behavior_remains_backward_compatible(self) -> None:
        exit_code, output, error = self.run_cli()

        self.assertEqual(exit_code, 0)
        self.assertIn("WARNING - README missing", output)
        self.assertIn("WARNING - LICENSE missing", output)
        self.assertIn("WARNING - .gitignore missing", output)
        self.assertIn("Overall result: WARNING", output)
        self.assertEqual(error, "")

    def test_invalid_ignore_path_is_rejected(self) -> None:
        self.write(".preshipcheck.yml", "ignore:\n  - ../outside\n")

        with self.assertRaises(ConfigurationError):
            load_config(self.repository)
