import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from repopreflight.cli import main
from repopreflight.scanner import scan_repository


OPENAI_TEST_KEY = "sk-proj-" + "a" * 24
GITHUB_TEST_TOKEN = "ghp_" + "b" * 36
AWS_TEST_ACCESS_KEY_ID = "AKIA" + "C" * 16


class RepositoryTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.repository = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def write(self, relative_path: str, content: str) -> None:
        path = self.repository / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


class ScannerTests(RepositoryTestCase):
    def test_detects_every_supported_secret_type_with_metadata(self) -> None:
        self.write(
            "settings.env",
            "\n".join(
                (
                    "DEBUG=true",
                    "API_KEY=test_secret_123",
                    f"OPENAI_API_KEY={OPENAI_TEST_KEY}",
                    f"GITHUB_TOKEN={GITHUB_TEST_TOKEN}",
                    f"AWS_ACCESS_KEY_ID={AWS_TEST_ACCESS_KEY_ID}",
                )
            ),
        )

        findings = scan_repository(self.repository)

        self.assertEqual(
            [
                (str(finding.path), finding.line_number, finding.rule_id, finding.severity)
                for finding in findings
            ],
            [
                ("settings.env", 2, "generic-api-key", "high"),
                ("settings.env", 3, "openai-api-key", "critical"),
                ("settings.env", 4, "github-personal-access-token", "critical"),
                ("settings.env", 5, "aws-access-key-id", "critical"),
            ],
        )

    def test_detects_all_generic_assignment_names(self) -> None:
        self.write(
            "generic.env",
            "API_KEY=test_api_value\n"
            "API_TOKEN=test_token_value\n"
            "SECRET_KEY=test_secret_value\n",
        )

        findings = scan_repository(self.repository)

        self.assertEqual([finding.rule_id for finding in findings], ["generic-api-key"] * 3)

    def test_ordinary_configuration_text_does_not_trigger(self) -> None:
        self.write(
            "notes.txt",
            "Use API_KEY=... in your environment.\n"
            "API_KEY=\n"
            "API_TOKEN=TODO\n"
            "The prefix sk-short is only documentation.\n"
            "An AWS identifier can start with AKIA.\n",
        )

        self.assertEqual(scan_repository(self.repository), [])

    def test_ignored_directories_are_not_scanned(self) -> None:
        for ignored in (".git", "node_modules", ".venv", "dist", "build"):
            self.write(f"{ignored}/secret.env", "API_KEY=test_secret_123\n")

        self.assertEqual(scan_repository(self.repository), [])


class CliTests(RepositoryTestCase):
    def run_cli(self) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = main([str(self.repository)])
        return exit_code, output.getvalue()

    def test_clean_repository_returns_zero(self) -> None:
        self.write("README.md", "Nothing to see here.\n")

        exit_code, output = self.run_cli()

        self.assertEqual(exit_code, 0)
        self.assertIn("PASS - No secrets detected", output)
        self.assertIn("Overall result: WARNING", output)

    def test_repository_with_secret_returns_one_and_prints_metadata(self) -> None:
        self.write("settings.env", "DEBUG=true\nAPI_KEY=test_secret_123\n")

        exit_code, output = self.run_cli()

        self.assertEqual(exit_code, 1)
        self.assertIn("settings.env:2: generic-api-key [high]", output)
        self.assertIn("Overall result: FAIL", output)

    def test_multiple_findings_are_reported(self) -> None:
        self.write(
            "credentials.txt",
            f"OPENAI_API_KEY={OPENAI_TEST_KEY}\nGITHUB_TOKEN={GITHUB_TEST_TOKEN}\n",
        )

        exit_code, output = self.run_cli()

        self.assertEqual(exit_code, 1)
        self.assertIn("credentials.txt:1: openai-api-key [critical]", output)
        self.assertIn("credentials.txt:2: github-personal-access-token [critical]", output)


if __name__ == "__main__":
    unittest.main()
