import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import yaml

from repopreflight.cli import main


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class GitHubActionTests(unittest.TestCase):
    def test_action_metadata_and_default_path(self) -> None:
        action_path = PROJECT_ROOT / "action.yml"

        self.assertTrue(action_path.is_file())
        metadata = yaml.safe_load(action_path.read_text(encoding="utf-8"))
        self.assertEqual(metadata["name"], "RepoPreflight")
        self.assertEqual(metadata["inputs"]["path"]["default"], ".")
        self.assertEqual(metadata["runs"]["using"], "composite")

    def test_action_installs_its_source_and_invokes_existing_cli(self) -> None:
        action_text = (PROJECT_ROOT / "action.yml").read_text(encoding="utf-8")

        self.assertIn("github.action_path", action_text)
        self.assertIn('python -m pip install "$REPO_PREFLIGHT_ACTION_PATH"', action_text)
        self.assertIn('repopreflight "$REPO_PREFLIGHT_SCAN_PATH"', action_text)
        self.assertNotIn("scan_repository", action_text)

    def test_self_test_workflow_is_read_only_and_uses_local_action(self) -> None:
        workflow_text = (
            PROJECT_ROOT / ".github" / "workflows" / "repopreflight.yml"
        ).read_text(encoding="utf-8")

        self.assertIn("actions/checkout@v7", workflow_text)
        self.assertIn("uses: ./", workflow_text)
        self.assertIn("contents: read", workflow_text)
        self.assertNotIn("pull_request_target", workflow_text)

    def test_cli_smoke_test_safe_repository_returns_zero(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository = Path(directory)
            for filename in ("README.md", "LICENSE", ".gitignore"):
                (repository / filename).write_text("safe\n", encoding="utf-8")

            with contextlib.redirect_stdout(io.StringIO()):
                exit_code = main([str(repository)])

            self.assertEqual(exit_code, 0)

    def test_cli_smoke_test_secret_repository_returns_one(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository = Path(directory)
            (repository / "secret.env").write_text(
                "API_KEY=" + "test_secret_123" + "\n", encoding="utf-8"
            )

            with contextlib.redirect_stdout(io.StringIO()):
                exit_code = main([str(repository)])

            self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()
