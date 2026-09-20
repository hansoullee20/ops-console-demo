import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.workspace_safety import (
    assert_neutral_workspace,
    assert_project_root_isolated,
    environment_main,
    find_git_boundary,
    inspect_execution_boundary,
)


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True, check=True)
    return proc.stdout.strip()


def init_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init")
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "Template Test")
    (path / "tracked.txt").write_text("tracked\n", encoding="utf-8")
    git(path, "add", "tracked.txt")
    git(path, "commit", "-m", "initial")


@unittest.skipUnless(shutil.which("git"), "Git is required for boundary tests")
class WorkspaceSafetyTests(unittest.TestCase):
    def test_neutral_non_git_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            root.mkdir()
            self.assertEqual(assert_neutral_workspace(root), root.resolve())
            info = inspect_execution_boundary(root)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "NOT_A_GIT_PROJECT")

    def test_normal_repository_root_is_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            init_repo(repo)
            info = inspect_execution_boundary(repo, current_path=repo)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "SAFE")
            self.assertEqual(Path(info["GIT_TOPLEVEL"]), repo.resolve())
            self.assertEqual(info["GIT_MARKER"], "DIRECTORY")
            self.assertFalse(info["WORKTREE_DIRTY"])

    def test_child_directory_inside_repository_uses_project_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            init_repo(repo)
            child = repo / "a" / "b"
            child.mkdir(parents=True)
            info = inspect_execution_boundary(repo, current_path=child)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "SAFE")
            self.assertEqual(Path(info["CURRENT_PATH"]), child.resolve())

    def test_unintended_nested_repository_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp) / "outer"
            init_repo(outer)
            inner = outer / "inner"
            init_repo(inner)
            info = inspect_execution_boundary(inner, current_path=inner)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "UNSAFE_NESTED_PROJECT")
            with self.assertRaises(RuntimeError):
                assert_project_root_isolated(inner)

    def test_project_nested_inside_worktree_git_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "worktree"
            project = parent / "core" / "new-project"
            project.mkdir(parents=True)
            (parent / ".git").write_text("gitdir: /tmp/example\n", encoding="utf-8")
            (project / ".git").mkdir()
            self.assertEqual(find_git_boundary(project, include_self=False), parent.resolve())
            with self.assertRaises(RuntimeError):
                assert_project_root_isolated(project)

    def test_real_git_worktree_reports_gitfile(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            worktree = Path(tmp) / "worktree"
            init_repo(repo)
            git(repo, "worktree", "add", "-b", "test-worktree", str(worktree))
            info = inspect_execution_boundary(worktree, current_path=worktree)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "SAFE")
            self.assertEqual(info["GIT_MARKER"], "GITFILE")
            self.assertTrue(info["GIT_DIR"])
            self.assertTrue(info["GIT_COMMON_DIR"])

    def test_dirty_clean_branch_and_head_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            init_repo(repo)
            clean = inspect_execution_boundary(repo, current_path=repo)
            self.assertFalse(clean["WORKTREE_DIRTY"])
            self.assertTrue(clean["BRANCH"])
            self.assertEqual(clean["HEAD_SHA"], git(repo, "rev-parse", "HEAD"))
            (repo / "tracked.txt").write_text("changed\n", encoding="utf-8")
            dirty = inspect_execution_boundary(repo, current_path=repo)
            self.assertTrue(dirty["WORKTREE_DIRTY"])

    def test_no_gh_installed_is_reported_without_affecting_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            init_repo(repo)
            real_which = shutil.which

            def which(name: str):
                if name == "gh":
                    return None
                return real_which(name)

            with mock.patch("scripts.workspace_safety.shutil.which", side_effect=which):
                info = inspect_execution_boundary(repo, current_path=repo, network=True)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "SAFE")
            self.assertFalse(info["GH_AVAILABLE"])
            self.assertFalse(info["NETWORK_EXECUTION_AVAILABLE"])

    def test_environment_json_output_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            init_repo(repo)
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                rc = environment_main(["--json"], project_root=repo, current_path=repo)
            self.assertEqual(rc, 0)
            parsed = json.loads(buffer.getvalue())
            self.assertEqual(parsed["EXECUTION_BOUNDARY"], "SAFE")


    def test_unrelated_repository_current_path_is_unresolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            unrelated = Path(tmp) / "unrelated"
            init_repo(project)
            init_repo(unrelated)
            info = inspect_execution_boundary(project, current_path=unrelated)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "UNRESOLVED")
            self.assertEqual(Path(info["GIT_TOPLEVEL"]), project.resolve())

    def test_unrelated_worktree_current_path_is_unresolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            source = Path(tmp) / "source"
            unrelated_worktree = Path(tmp) / "unrelated-worktree"
            init_repo(project)
            init_repo(source)
            git(source, "worktree", "add", "-b", "unrelated-worktree", str(unrelated_worktree))
            info = inspect_execution_boundary(project, current_path=unrelated_worktree)
            self.assertEqual(info["EXECUTION_BOUNDARY"], "UNRESOLVED")
            self.assertEqual(Path(info["GIT_TOPLEVEL"]), project.resolve())

    def test_independent_project_root_is_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            init_repo(project)
            self.assertEqual(assert_project_root_isolated(project), project.resolve())


if __name__ == "__main__":
    unittest.main()
