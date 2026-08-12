import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from repopreflight.cli import main
from repopreflight.health import check_repository_health


class HealthCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.repository = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def touch(self, name: str, content: str = "placeholder\n") -> None:
        (self.repository / name).write_text(content, encoding="utf-8")

    def results_by_id(self):
        return {result.id: result for result in check_repository_health(self.repository)}

    def run_cli(self) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = main([str(self.repository)])
        return exit_code, output.getvalue()

    def test_all_health_files_pass(self) -> None:
        for name in ("README.md", "LICENSE", ".gitignore"):
            self.touch(name)

        results = self.results_by_id()

        self.assertEqual(set(results), {"readme", "license", "gitignore"})
        self.assertTrue(all(result.status == "pass" for result in results.values()))
        self.assertTrue(all(result.severity == "warning" for result in results.values()))

    def test_missing_readme_warns(self) -> None:
        self.touch("LICENSE")
        self.touch(".gitignore")

        self.assertEqual(self.results_by_id()["readme"].status, "warning")

    def test_missing_license_warns(self) -> None:
        self.touch("README.rst")
        self.touch(".gitignore")

        self.assertEqual(self.results_by_id()["license"].status, "warning")

    def test_missing_gitignore_warns(self) -> None:
        self.touch("README.txt")
        self.touch("COPYING")

        self.assertEqual(self.results_by_id()["gitignore"].status, "warning")

    def test_multiple_missing_health_files_warn(self) -> None:
        results = self.results_by_id()

        self.assertEqual(
            [result.id for result in results.values() if result.status == "warning"],
            ["readme", "license", "gitignore"],
        )

    def test_health_warnings_keep_cli_exit_code_zero(self) -> None:
        exit_code, output = self.run_cli()

        self.assertEqual(exit_code, 0)
        self.assertIn("WARNING - README missing", output)
        self.assertIn("WARNING - LICENSE missing", output)
        self.assertIn("WARNING - .gitignore missing", output)
        self.assertIn("Overall result: WARNING", output)

    def test_secret_still_returns_exit_code_one(self) -> None:
        self.touch("secrets.env", "API_KEY=test_secret_123\n")

        exit_code, output = self.run_cli()

        self.assertEqual(exit_code, 1)
        self.assertIn("Secrets", output)
        self.assertIn("Repository Health", output)
        self.assertIn("Overall result: FAIL", output)

    def test_cli_reports_all_health_checks_as_passing(self) -> None:
        for name in ("README", "LICENSE.txt", ".gitignore"):
            self.touch(name)

        exit_code, output = self.run_cli()

        self.assertEqual(exit_code, 0)
        self.assertIn("PASS - README found", output)
        self.assertIn("PASS - LICENSE found", output)
        self.assertIn("PASS - .gitignore found", output)
        self.assertIn("Overall result: PASS", output)
