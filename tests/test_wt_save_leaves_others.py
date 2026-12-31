import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "claude" / "tools" / "wt-save"
SAID = "LEFT ALONE: it belongs to another runner, or the check gave no answer"


class WtSaveLeavesOthersTest(unittest.TestCase):
    def test_a_folder_the_check_names_or_cannot_judge_is_left_alone_and_any_other_is_saved(self):
        for check, left in (('sh -c "echo another"', True), ("false", True), ("no-such-command", True), ("true", False)):
            with self.subTest(check=check), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                folder, origin = base / "pool" / "work", base / "origin.git"
                config = base / "private" / "claude" / "config" / "wt.env"
                config.parent.mkdir(parents=True)
                config.write_text(f"WT_LEAVE_CHECK=({check})\n")
                env = {"PATH": os.environ["PATH"], "HOME": str(base), "TMPDIR": str(base), "GIT_CONFIG_GLOBAL": "/dev/null",
                       "DOTFILES_PRIVATE": str(base / "private"), "WT_SAVE_POOLS": str(base / "pool")}

                def git(*args):
                    return subprocess.run(["git", *args], check=True, env=env, capture_output=True, text=True).stdout.strip()

                def files():
                    return {path: (path.stat().st_mtime_ns, path.read_bytes())
                            for root in (folder, origin) for path in root.rglob("*") if path.is_file()}

                git("init", "-q", "--bare", str(origin))
                git("init", "-q", "-b", "topic", str(folder))
                for key, value in (("user.name", "t"), ("user.email", "t@example.invalid"), ("remote.origin.url", str(origin))):
                    git("-C", str(folder), "config", key, value)
                (folder / "note").write_text("half-written\n")
                before = files()
                listed = subprocess.run([str(SCRIPT), "--all"], env=env, capture_output=True, text=True)
                self.assertEqual(listed.returncode, 0, listed.stderr)
                self.assertEqual("1 left alone: they belong to another runner" in listed.stdout, left, listed.stdout)
                saved = subprocess.run([str(SCRIPT), str(folder)], env=env, capture_output=True, text=True)
                self.assertEqual(saved.returncode, 0, saved.stderr)
                self.assertEqual(SAID in saved.stdout, left, saved.stdout)
                if left:
                    self.assertEqual(files(), before)
                    self.assertFalse((base / "attic").exists())
                else:
                    self.assertIn("committed, pushed", saved.stdout)
                    self.assertEqual(git("-C", str(origin), "show", "topic:note"), "half-written")


if __name__ == "__main__":
    unittest.main()
