import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_site  # noqa: E402
import publish_site  # noqa: E402


def git(args, cwd):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {result.stderr}")
    return result.stdout.strip()


class BuildSiteTest(unittest.TestCase):
    def test_copies_only_site_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "site"
            copied = build_site.build_site(output)
            self.assertEqual(copied, list(build_site.SITE_ENTRIES))
            self.assertEqual(sorted(p.name for p in output.iterdir()), sorted(build_site.SITE_ENTRIES))
            self.assertTrue((output / "assets" / "dashboard.js").is_file())
            self.assertTrue((output / ".nojekyll").is_file())
            self.assertFalse((output / "scripts").exists())
            self.assertFalse((output / "projects.example.json").exists())

    def test_replaces_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "site"
            (output / "data").mkdir(parents=True)
            (output / "data" / "old.json").write_text("{}", encoding="utf-8")
            build_site.build_site(output)
            self.assertFalse((output / "data").exists())

    def test_refuses_repository_root(self):
        with self.assertRaises(ValueError):
            build_site.build_site(ROOT)
        for path in [ROOT / "assets" / "nested", ROOT / "assets", ROOT / "scripts", ROOT / "site", ROOT.parent]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                build_site.build_site(path)
        self.assertTrue((ROOT / "assets" / "dashboard.js").is_file())


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        base = Path(self.directory.name)
        self.remote = base / "remote.git"
        self.repo = base / "repo"
        self.site = base / "site"
        git(["init", "--bare", "--initial-branch=main", str(self.remote)], base)
        git(["init", "--initial-branch=main", str(self.repo)], base)
        git(["remote", "add", "origin", str(self.remote)], self.repo)
        (self.repo / "README.md").write_text("main\n", encoding="utf-8")
        git(["add", "."], self.repo)
        git(["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-m", "init"], self.repo)
        git(["push", "origin", "main"], self.repo)
        (self.site / "data").mkdir(parents=True)
        (self.site / "index.html").write_text("<p>site</p>\n", encoding="utf-8")
        (self.site / ".nojekyll").write_text("", encoding="utf-8")
        (self.site / "data" / "status.json").write_text('{"n": 1}\n', encoding="utf-8")

    def remote_files(self, branch="gh-pages"):
        return sorted(git(["ls-tree", "-r", "--name-only", branch], self.remote).splitlines())

    def test_first_publish_creates_branch_with_site_only(self):
        commit = publish_site.publish(self.site, "gh-pages", repo=self.repo)
        self.assertEqual(git(["rev-parse", "gh-pages"], self.remote), commit)
        self.assertEqual(self.remote_files(), [".nojekyll", "data/status.json", "index.html"])
        self.assertEqual(git(["log", "--format=%an", "gh-pages"], self.remote), "project-control-tower")

    def test_main_and_working_tree_are_untouched(self):
        main_before = git(["rev-parse", "main"], self.remote)
        publish_site.publish(self.site, "gh-pages", repo=self.repo)
        self.assertEqual(git(["rev-parse", "main"], self.remote), main_before)
        self.assertEqual(git(["status", "--porcelain"], self.repo), "")
        self.assertEqual(git(["rev-parse", "--abbrev-ref", "HEAD"], self.repo), "main")

    def test_second_publish_appends_and_removes_deleted_files(self):
        first = publish_site.publish(self.site, "gh-pages", repo=self.repo)
        (self.site / "data" / "status.json").write_text('{"n": 2}\n', encoding="utf-8")
        (self.site / ".nojekyll").unlink()
        second = publish_site.publish(self.site, "gh-pages", repo=self.repo)
        self.assertEqual(git(["rev-parse", "gh-pages^"], self.remote), first)
        self.assertEqual(git(["rev-parse", "gh-pages"], self.remote), second)
        self.assertEqual(self.remote_files(), ["data/status.json", "index.html"])
        self.assertEqual(git(["show", "gh-pages:data/status.json"], self.remote), '{"n": 2}')

    def test_unchanged_site_is_not_published_again(self):
        first = publish_site.publish(self.site, "gh-pages", repo=self.repo)
        self.assertIsNone(publish_site.publish(self.site, "gh-pages", repo=self.repo))
        self.assertEqual(git(["rev-parse", "gh-pages"], self.remote), first)

    def test_empty_source_is_an_error(self):
        empty = Path(self.directory.name) / "empty"
        empty.mkdir()
        with self.assertRaises(publish_site.PublishError):
            publish_site.publish(empty, "gh-pages", repo=self.repo)

    def test_main_branch_is_refused(self):
        self.assertEqual(publish_site.main(["--source", str(self.site), "--branch", "main"]), 1)


if __name__ == "__main__":
    unittest.main()
