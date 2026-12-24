#!/usr/bin/env python3
"""Install ~/.claude/settings.json as the repository base merged with this machine's overlay.

Claude Code writes runtime choices such as /model into ~/.claude/settings.json. While that path
was a symlink to the tracked claude/settings.json, every such write dirtied the installed
checkout and the deploy refused to move it. The installed file is now a plain file:

    settings.json = merge(merge(claude/settings.json, --overlay FILE), settings.machine.json)

Before writing, any change made to the installed file since the last install (recorded in
.settings.installed.json) is folded into settings.machine.json, so runtime writes survive
every deploy. A key the runtime deleted is kept as null in the overlay, which deletes it.
On the first run after the symlink, the runtime changes are read against the committed version
of the file the link points to, because that tracked file itself holds them.

Usage: install-settings.py --base FILE [--overlay FILE] --claude-dir DIR [--check]
"""
import argparse, json, os, subprocess, sys, tempfile


# Decided for every machine by the owner, 24 December 2026. Claude Code saves these when somebody answers a dialog, and that must not outlive the session.
PINNED = ('switchModelsOnFlag',)


def merge(base, overlay, append=False):
    """Overlay wins key by key. With append (the private layer), a list extends the base's list, so its hooks add to ours."""
    out = dict(base)
    for key, value in overlay.items():
        if value is None:
            out.pop(key, None)
        elif isinstance(value, dict):
            out[key] = merge(out[key] if isinstance(out.get(key), dict) else {}, value, append)
        elif append and isinstance(value, list) and isinstance(out.get(key), list):
            out[key] = out[key] + [item for item in value if item not in out[key]]
        else:
            out[key] = value
    return out


def diff(old, new):
    """The overlay patch that turns old into new: changed or added values, None for deletions."""
    patch = {}
    for key, value in new.items():
        if key not in old:
            patch[key] = value
        elif isinstance(old[key], dict) and isinstance(value, dict):
            nested = diff(old[key], value)
            if nested:
                patch[key] = nested
        elif old[key] != value:
            patch[key] = value
    for key in old:
        if key not in new:
            patch[key] = None
    return patch


def accumulate(overlay, patch):
    out = dict(overlay)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = accumulate(out[key], value)
        else:
            out[key] = value
    return out


def without_deleted(hooks, claude_dir):
    """The machine's hooks less those whose script in ~/.claude/hooks is gone: a saved list kept calling a hook we deleted."""
    def present(hook):
        named = hook.get('command', '').partition('$HOME/.claude/hooks/')[2].split()
        return not named or os.path.exists(os.path.join(claude_dir, 'hooks', named[0].strip('"')))
    groups = {event: [{**group, 'hooks': [h for h in group.get('hooks', []) if present(h)]} for group in saved or []]
              for event, saved in hooks.items()}
    return {event: [group for group in saved if group['hooks']] for event, saved in groups.items()}


def committed(path):
    """The committed content of a tracked file, or None outside a repository."""
    directory, name = os.path.split(os.path.realpath(path))
    try:
        top = subprocess.run(['git', '-C', directory, 'rev-parse', '--show-toplevel'],
                             check=True, capture_output=True, text=True).stdout.strip()
        relative = os.path.relpath(os.path.join(directory, name), top)
        text = subprocess.run(['git', '-C', top, 'show', f'HEAD:{relative}'],
                              check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return json.loads(text)


def load(path):
    with open(path) as handle:
        return json.load(handle)


def write(path, data):
    directory = os.path.dirname(path)
    fd, temporary = tempfile.mkstemp(dir=directory, prefix='.settings-')
    with os.fdopen(fd, 'w') as handle:
        json.dump(data, handle, indent=2)
        handle.write('\n')
    os.chmod(temporary, 0o644)
    os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True)
    parser.add_argument('--overlay', help="the optional private layer's settings; a missing file merges nothing")
    parser.add_argument('--claude-dir', required=True)
    parser.add_argument('--check', action='store_true', help='exit 1 unless the installed file is current')
    args = parser.parse_args()

    live_path = os.path.join(args.claude_dir, 'settings.json')
    overlay_path = os.path.join(args.claude_dir, 'settings.machine.json')
    record_path = os.path.join(args.claude_dir, '.settings.installed.json')
    base, layers = load(args.base), [os.path.basename(args.base)]
    if args.overlay and os.path.exists(args.overlay):
        base, layers = merge(base, load(args.overlay), append=True), layers + [args.overlay]
    overlay = load(overlay_path) if os.path.exists(overlay_path) else {}

    linked = os.path.islink(live_path)
    patch = {}
    if os.path.exists(live_path):
        live = load(live_path)
        if linked:
            reference = committed(live_path) or base
        elif os.path.exists(record_path):
            reference = load(record_path)
        else:
            reference = merge(base, overlay)
        patch = diff(reference, live)
    overlay = {k: v for k, v in accumulate(overlay, patch).items() if k not in PINNED or k not in base}
    installed = merge(base, overlay)
    # A hook list the machine saved adds to ours: one saved on 16 November hid each Stop hook added since, a guard among them.
    if base.get('hooks') and overlay.get('hooks'):
        installed['hooks'] = merge(base['hooks'], without_deleted(overlay['hooks'], args.claude_dir), append=True)
    # Plugins inherit Claude's environment. Put the managed Codex wrapper before
    # Homebrew even when Claude starts outside the user's interactive shell.
    env = installed.setdefault('env', {})
    home = os.path.dirname(os.path.abspath(args.claude_dir))
    managed_bins = [os.path.join(home, 'bin'), os.path.join(home, '.local', 'bin')]
    search_path = env.get('PATH', os.environ.get('PATH', os.defpath)).split(os.pathsep)
    env['PATH'] = os.pathsep.join([*managed_bins, *(p for p in search_path if p not in managed_bins)])

    if args.check:
        current = not linked and os.path.exists(live_path) and load(live_path) == installed
        print('current' if current else 'stale')
        return 0 if current else 1

    if patch:
        write(overlay_path, overlay)
        print(f'  SETTINGS kept runtime changes in {overlay_path}: {sorted(patch)}')
    if linked:
        os.unlink(live_path)
    write(live_path, installed)
    write(record_path, installed)
    print(f'  SETTINGS {live_path} = {" + ".join(layers)} + settings.machine.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
