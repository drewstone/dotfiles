import os
import subprocess
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "claude" / "tools"


class WtNewAsksCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.config = self.base / "private" / "claude" / "config" / "wt.env"
        self.config.parent.mkdir(parents=True)
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.base), "TMPDIR": str(self.base), "GIT_CONFIG_GLOBAL": "/dev/null",
                    "DOTFILES_PRIVATE": str(self.base / "private"), "WT_NEW_POOL": str(self.base / "pool")}
        self.git("init", "-q", "--bare", "-b", "main", str(self.base / "origin.git"))
        for name in ("work", "other"):
            folder = self.base / name
            self.git("init", "-q", "-b", "main", str(folder))
            for key, value in (("user.name", "t"), ("user.email", "t@example.invalid"), ("remote.origin.url", str(self.base / "origin.git"))):
                self.git("-C", str(folder), "config", key, value)
            self.git("-C", str(folder), "commit", "-q", "--allow-empty", "-m", name)
        self.git("-C", str(self.base / "work"), "push", "-q", "origin", "main")
        for args in (("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"), ("fetch", "-q", "origin"),
                     ("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")):
            self.git("-C", str(self.base / "work"), *args)

    def git(self, *args):
        return subprocess.run(["git", *args], check=True, env=self.env, capture_output=True, text=True).stdout.strip()

    def run_tool(self, name, *args, **env):
        return subprocess.run([str(TOOLS / name), *args], env={**self.env, **env}, capture_output=True, text=True)

    def test_a_repository_the_check_names_or_cannot_judge_gets_no_fetch_and_no_worktree(self):
        work = self.base / "work"
        for check, refused in (('sh -c "echo another"', True), ("false", True), ("no-such-command", True), ("true", False)):
            with self.subTest(check=check):
                self.config.write_text(f"WT_LEAVE_CHECK=({check})\n")
                (work / ".git" / "FETCH_HEAD").unlink(missing_ok=True)
                made = self.run_tool("wt-new", str(work), "topic")
                self.assertEqual(made.returncode != 0, refused, made.stderr)
                self.assertEqual("belongs to another runner" in made.stderr, refused, made.stderr)
                self.assertEqual((work / ".git" / "FETCH_HEAD").exists(), not refused)
                self.assertEqual((self.base / "pool" / "work-topic").exists(), not refused)

    def test_where_a_check_was_installed_neither_tool_goes_on_without_one(self):
        work, note = self.base / "work", self.base / ".local/state/wt/leave-check-required"
        install = (TOOLS.parent / "install.sh").read_text()
        start = install.index("if (WT_LEAVE_CHECK=;")
        block = install[start:install.index("\nfi\n", start) + 4]
        for named, wanted in (("", False), ("WT_LEAVE_CHECK=(true)\n", True)):
            self.config.write_text(named)
            subprocess.run(["bash", "-euo", "pipefail", "-c", block], check=True,
                           env={**self.env, "LAYER": str(self.config.parents[1])})
            self.assertEqual(note.exists(), wanted)
        self.config.unlink()
        (work / "dirty").write_text("kept back\n")
        made, saved = self.run_tool("wt-new", str(work), "topic"), self.run_tool("wt-save", str(work))
        self.assertNotEqual(made.returncode, 0)
        why = f"the settings name no check and this machine had one; run claude/install.sh, or remove {note} if no check is wanted here"
        self.assertIn(why, made.stderr)
        self.assertFalse((self.base / "pool").exists())
        self.assertIn(f"LEFT ALONE: {why}", saved.stdout, saved.stderr)
        self.assertEqual(self.git("-C", str(work), "log", "-1", "--format=%s"), "work")

    def test_both_tools_use_the_folder_they_are_given_whatever_the_environment_names(self):
        self.config.write_text("")
        left = {"GIT_DIR": str(self.base / "other" / ".git"), "GIT_WORK_TREE": str(self.base / "other")}
        made = self.run_tool("wt-new", str(self.base / "work"), "topic", **left)
        self.assertEqual(made.returncode, 0, made.stderr)
        tree = self.base / "pool" / "work-topic"
        self.assertEqual(self.git("-C", str(tree), "log", "-1", "--format=%s"), "work")
        (tree / "note").write_text("kept\n")
        saved = self.run_tool("wt-save", str(tree), **left)
        self.assertIn("committed, pushed", saved.stdout, saved.stderr)
        self.assertEqual(self.git("-C", str(self.base / "origin.git"), "show", "topic:note"), "kept")


if __name__ == "__main__":
    unittest.main()
