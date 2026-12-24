"""~/.claude/settings.json is the repository base merged with the machine overlay, and runtime writes survive installs."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'claude' / 'install-settings.py'


def run(base, claude_dir, *extra):
    return subprocess.run([sys.executable, str(SCRIPT), '--base', str(base), '--claude-dir', str(claude_dir), *extra],
                          capture_output=True, text=True)


class InstallSettingsTest(unittest.TestCase):
    def test_a_dialog_answer_cannot_turn_automatic_model_switching_back_on(self):
        """It did on one host on 24 December 2026: the saved answer went into the overlay and outranked the repository."""
        with tempfile.TemporaryDirectory() as tmp:
            home, base = Path(tmp) / '.claude', Path(tmp) / 'settings.json'
            home.mkdir()
            base.write_text(json.dumps({'switchModelsOnFlag': False}))
            run(base, home)
            live = home / 'settings.json'
            live.write_text(json.dumps({**json.loads(live.read_text()), 'switchModelsOnFlag': True, 'theme': 'dark'}))
            self.assertEqual(run(base, home).returncode, 0)
            installed = json.loads(live.read_text())
            self.assertEqual((installed['switchModelsOnFlag'], installed['theme']), (False, 'dark'))

    def test_runtime_writes_survive_the_symlink_migration_and_later_base_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            repo, home = tmp / 'repo', tmp / 'home' / '.claude'
            (repo / 'claude').mkdir(parents=True)
            home.mkdir(parents=True)
            base = repo / 'claude' / 'settings.json'
            base.write_text(json.dumps({'model': 'opus[1m]', 'hooks': {'Stop': 1}, 'modelSettings': {'a': {'effort': 'xhigh'}}}))
            git = ['git', '-c', 'core.hooksPath=/dev/null', '-C', str(repo)]
            subprocess.run([*git, 'init', '-q'], check=True)
            subprocess.run([*git, 'add', '-A'], check=True)
            subprocess.run([*git, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'base'], check=True)

            # Claude Code wrote /model through the old symlink into the tracked file.
            os.symlink(base, home / 'settings.json')
            base.write_text(json.dumps({'model': 'opus', 'hooks': {'Stop': 1},
                                        'modelSettings': {'a': {'effort': 'xhigh'}, 'b': {'effort': 'xhigh'}}}))
            r = run(base, home)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertFalse((home / 'settings.json').is_symlink())
            self.assertEqual(json.loads((home / 'settings.machine.json').read_text()),
                             {'model': 'opus', 'modelSettings': {'b': {'effort': 'xhigh'}}})

            # The tracked file goes back to its commit; the installed file keeps the machine's choices.
            subprocess.run([*git, 'checkout', '-q', '--', 'claude/settings.json'], check=True)
            self.assertEqual(run(base, home).returncode, 0)
            installed = json.loads((home / 'settings.json').read_text())
            self.assertEqual(installed['model'], 'opus')
            self.assertEqual(installed['modelSettings'], {'a': {'effort': 'xhigh'}, 'b': {'effort': 'xhigh'}})

            # A later runtime write, and a deletion, survive a base change; the base change still lands.
            live = json.loads((home / 'settings.json').read_text())
            live['model'] = 'sonnet'
            del live['modelSettings']['a']
            (home / 'settings.json').write_text(json.dumps(live))
            self.assertEqual(run(base, home, '--check').returncode, 0)
            base.write_text(json.dumps({'model': 'opus[1m]', 'hooks': {'Stop': 2}, 'modelSettings': {'a': {'effort': 'xhigh'}}}))
            self.assertEqual(run(base, home, '--check').returncode, 1)
            self.assertEqual(run(base, home).returncode, 0)
            self.assertEqual(json.loads((home / 'settings.json').read_text()),
                             {'model': 'sonnet', 'hooks': {'Stop': 2}, 'modelSettings': {'b': {'effort': 'xhigh'}},
                              'env': {'PATH': os.pathsep.join([str(home.parent / 'bin'), str(home.parent / '.local/bin'), os.environ['PATH']])}})
            self.assertEqual(run(base, home, '--check').returncode, 0)

    def test_plugin_path_uses_wrapper_before_homebrew_and_keeps_machine_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / '.claude'
            home.mkdir()
            base = Path(tmp) / 'base.json'
            base.write_text('{}')
            (home / 'settings.machine.json').write_text(json.dumps({'env': {'PATH': '/opt/homebrew/bin:/private/bin'}}))
            self.assertEqual(run(base, home).returncode, 0)
            env = json.loads((home / 'settings.json').read_text())['env']
            self.assertEqual(env['PATH'], f'{home.parent}/bin:{home.parent}/.local/bin:/opt/homebrew/bin:/private/bin')
            self.assertEqual(run(base, home).returncode, 0)
            self.assertEqual(json.loads((home / 'settings.json').read_text())['env'], env)


    def test_private_layer_overlay_adds_hooks_and_plugins_without_replacing_ours(self):
        with tempfile.TemporaryDirectory() as tmp:
            home, base, layer = Path(tmp) / '.claude', Path(tmp) / 'base.json', Path(tmp) / 'layer.json'
            home.mkdir()
            ours = {'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'public-guard'}]}
            theirs = {'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'private-guard'}]}
            base.write_text(json.dumps({'hooks': {'PreToolUse': [ours]}, 'enabledPlugins': {'a@public': True}}))
            layer.write_text(json.dumps({'hooks': {'PreToolUse': [theirs]}, 'enabledPlugins': {'b@private': True}}))
            for _ in range(2):  # a second install changes nothing and duplicates nothing
                self.assertEqual(run(base, home, '--overlay', str(layer)).returncode, 0)
                installed = json.loads((home / 'settings.json').read_text())
                self.assertEqual(installed['hooks'], {'PreToolUse': [ours, theirs]})
                self.assertEqual(installed['enabledPlugins'], {'a@public': True, 'b@private': True})
            self.assertFalse((home / 'settings.machine.json').exists())

    def test_a_hook_list_the_machine_saved_never_hides_one_of_ours_nor_keeps_one_we_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            home, base = Path(tmp) / '.claude', Path(tmp) / 'base.json'
            home.mkdir()
            old, guard, local, kept, deleted = ({'hooks': [{'type': 'command', 'command': c}]} for c in (
                'old', 'guard', 'local', '$HOME/.claude/hooks/kept.py --stop', '$HOME/.claude/hooks/deleted.py'))
            (home / 'hooks').mkdir()
            (home / 'hooks' / 'kept.py').touch()
            (home / 'hooks' / 'deleted.py').symlink_to(home / 'gone.py')  # the installer prunes dead links after the settings
            (home / 'settings.machine.json').write_text(json.dumps({'hooks': {'Stop': [old, local, kept, deleted]}}))
            base.write_text(json.dumps({'hooks': {'Stop': [guard, old]}}))
            for _ in range(2):
                self.assertEqual(run(base, home).returncode, 0)
                self.assertEqual(json.loads((home / 'settings.json').read_text())['hooks'], {'Stop': [guard, old, local, kept]})

if __name__ == '__main__':
    unittest.main()
