import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { chmodSync, existsSync, lstatSync, mkdtempSync, mkdirSync, readdirSync, readFileSync, readlinkSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import test from 'node:test'

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')

function withHome(run) {
  const home = mkdtempSync(join(tmpdir(), 'skills-test-'))
  try {
    run(home)
  } finally {
    rmSync(home, { recursive: true, force: true })
  }
}

function installerEnv(home) {
  const bin = join(home, 'bin')
  mkdirSync(bin)
  const codex = join(bin, 'codex')
  writeFileSync(codex, `#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
path = Path(os.environ['CODEX_HOME']) / 'hooks.json'
for line in sys.stdin:
    if json.loads(line).get('id') != 2:
        continue
    # Like Codex, hooks/list reports every command hook the home's hooks.json registers, under its event name.
    registered = json.loads(path.read_text())['hooks'] if path.exists() else {}
    hooks = [{'sourcePath': str(path), 'eventName': event[0].lower() + event[1:], 'handlerType': 'command',
              'command': hook['command'], 'timeoutSec': hook.get('timeout'),
              'key': hook['command'], 'currentHash': 'sha256:fixture'}
             for event in ('PreToolUse', 'PostToolUse') for group in registered.get(event, []) for hook in group['hooks']]
    print(json.dumps({'jsonrpc': '2.0', 'id': 2, 'result': {'data': [{'hooks': hooks}]}}), flush=True)
`)
  chmodSync(codex, 0o755)
  return {
    ...process.env,
    HOME: home,
    PATH: `${bin}:/usr/local/bin:/usr/bin:/bin`,
    AGENT_RUNTIME_SKILLS_REGISTRY: 'http://127.0.0.1:9',
    RUNTIME_SKILLS_PACKAGE: '@acme/runtime',
  }
}

function writeSkill(root, name, description) {
  const directory = join(root, name)
  mkdirSync(directory, { recursive: true })
  writeFileSync(
    join(directory, 'SKILL.md'),
    `---\nname: ${name}\ndescription: ${description}\n---\n\n# ${name}\n`,
  )
  return directory
}

// Runtime skills come from a published version in a store. Offline, the installer keeps the version it already has;
// a store link whose skill is no longer linked (the skip list) is retired, and a link elsewhere is left alone.
test('installer links Runtime skills from the store and retires skipped ones', () => {
  withHome((home) => {
    const store = join(home, '.local', 'share', 'runtime-skills')
    const release = join(store, '0.999.0')
    for (const name of ['profile-authoring', 'supervise']) writeSkill(join(release, 'skills'), name, 'Runtime')
    writeFileSync(join(release, 'manifest.json'), JSON.stringify({
      version: '0.999.0', integrity: 'sha512-test', skills: { 'profile-authoring': {}, supervise: {} },
    }))
    symlinkSync('0.999.0', join(store, 'current'))
    const elsewhere = writeSkill(join(home, 'elsewhere'), 'local-runtime', 'Not from the store')
    for (const harness of ['.claude', '.codex']) {
      const root = join(home, harness, 'skills')
      mkdirSync(root, { recursive: true })
      symlinkSync(`${join(store, 'current', 'skills', 'supervise')}/`, join(root, 'supervise'))
      symlinkSync(elsewhere, join(root, 'local-runtime'))
    }

    const result = spawnSync('bash', [join(repoRoot, 'claude', 'install.sh')], { encoding: 'utf8', env: installerEnv(home) })
    assert.equal(result.status, 0, result.stderr)
    assert.match(result.stdout, /Runtime skills: version 0\.999\.0/)
    assert.match(result.stderr, /keeping installed \S+@0\.999\.0/)
    for (const harness of ['.claude', '.codex']) {
      const root = join(home, harness, 'skills')
      assert.equal(readlinkSync(join(root, 'profile-authoring')), `${join(store, 'current', 'skills', 'profile-authoring')}/`)
      assert.throws(() => readlinkSync(join(root, 'supervise')), { code: 'ENOENT' })
      assert.equal(readlinkSync(join(root, 'local-runtime')), elsewhere)
    }
  })
})

// The private layer (a repository shaped like this one at DOTFILES_PRIVATE) is optional. Present, the installer links its
// skills (one of a public name replaces it), hooks, tools, instructions, guard config and directive variants, and merges
// its settings overlay, whose hooks add to ours; once the checkout is gone, the next install leaves exactly the links and
// settings of an install that never had it.
test('installer attaches the optional private layer and detaches it without a trace', () => {
  withHome((home) => {
    const env = installerEnv(home)
    const install = () => {
      const result = spawnSync('bash', [join(repoRoot, 'claude', 'install.sh')], { encoding: 'utf8', env })
      assert.equal(result.status, 0, result.stderr)
      return result.stdout
    }
    const links = () => execFileSync('find', [home, '-type', 'l'], { encoding: 'utf8' }).trim().split('\n').sort().map((l) => `${l} -> ${readlinkSync(l)}`)
    const settings = () => JSON.parse(readFileSync(join(home, '.claude', 'settings.json'), 'utf8'))
    const at = (...path) => readlinkSync(join(home, ...path))
    mkdirSync(join(home, '.pi', 'agent'), { recursive: true })
    install()
    const [without, plain] = [links(), settings()]

    const root = join(home, '.local', 'share', 'dotfiles-private'), layer = join(root, 'claude')
    const [privateOnly, reflect] = ['private-only', 'reflect'].map((name) => writeSkill(join(layer, 'skills'), name, 'Private'))
    const guard = { matcher: 'Bash', hooks: [{ type: 'command', command: '$HOME/.claude/hooks/private-guard' }] }
    const files = { 'tools/private-tool': '#!/bin/sh\n', 'hooks/private-guard': '#!/bin/sh\n', 'directives/variants/private-variant.md': 'PRIVATE\n',
      'directives/active': 'private-variant\n', 'AGENTS.md': '# Private rules\n', 'guard-config.json': '{}\n',
      'settings.json': JSON.stringify({ privateLayer: true, hooks: { PreToolUse: [guard] } }) }
    for (const [name, body] of Object.entries(files)) {
      mkdirSync(dirname(join(layer, name)), { recursive: true })
      writeFileSync(join(layer, name), body, { mode: 0o755 })
    }
    assert.match(install(), /PRIVATE skill 'reflect' replaces the public one/)
    for (const harness of ['.claude', '.codex']) assert.deepEqual([at(harness, 'skills', 'private-only'), at(harness, 'skills', 'reflect')], [`${privateOnly}/`, `${reflect}/`])
    assert.equal(at('.pi', 'agent', 'skills', 'reflect'), reflect)
    assert.equal(at('bin', 'private-tool'), join(layer, 'tools', 'private-tool'))
    assert.equal(at('.claude', 'AGENTS.private.md'), join(layer, 'AGENTS.md'))
    for (const name of ['hooks/private-guard', 'guard-config.json', 'directives/active', 'directives/variants/private-variant.md']) assert.equal(at('.claude', name), join(layer, name))
    assert.equal(at('.claude', 'directives', 'variants', 'evidence-lead-v1.md'), join(repoRoot, 'claude', 'directives', 'variants', 'evidence-lead-v1.md'))
    assert.deepEqual(settings(), { ...plain, privateLayer: true, hooks: { ...plain.hooks, PreToolUse: [...plain.hooks.PreToolUse, guard] } })

    rmSync(root, { recursive: true })
    install()
    assert.deepEqual([links(), settings()], [without, plain])
  })
})

// Agents run the linked tools and hooks while an install runs, so a link is never absent: one that already names its
// source stays as it is, and a changed one is replaced by rename. Removing each link and making it again left a
// command missing in between, and a call that landed there ended with "command not found".
test('a reinstall never removes a link that stays installed', () => {
  withHome((home) => {
    const env = installerEnv(home)
    const install = () => {
      const result = spawnSync('bash', [join(repoRoot, 'claude', 'install.sh')], { encoding: 'utf8', env })
      assert.equal(result.status, 0, result.stderr)
    }
    install()
    const kept = join(home, 'bin', 'skills'), tool = join(home, 'bin', 'wf'), skill = join(home, '.claude', 'skills', 'reflect')
    const stamp = (path) => [lstatSync(path).ino, lstatSync(path).mtimeMs]
    const before = stamp(kept)
    // Two links name something else: a tool, and a skill whose old target is a directory.
    const stale = writeSkill(join(home, 'stale'), 'reflect', 'An older copy')
    writeFileSync(join(stale, 'wf'), '#!/bin/sh\n', { mode: 0o755 })
    for (const [target, path] of [[join(stale, 'wf'), tool], [stale, skill]]) {
      rmSync(path)
      symlinkSync(target, path)
    }
    // Every removal the installer makes goes through rm. This one records its arguments, then removes.
    const removed = join(home, 'removed')
    writeFileSync(join(home, 'bin', 'rm'), `#!/bin/sh\nprintf '%s\\n' "$@" >> '${removed}'\nexec /bin/rm "$@"\n`, { mode: 0o755 })
    install()
    assert.deepEqual(stamp(kept), before, 'a link that already names its source was made again')
    assert.equal(readlinkSync(tool), join(repoRoot, 'claude', 'tools', 'wf'))
    assert.equal(readlinkSync(skill), `${join(repoRoot, 'claude', 'skills', 'reflect')}/`)
    assert.deepEqual(readdirSync(stale).sort(), ['SKILL.md', 'wf'], 'the new link went into the old target directory')
    const gone = existsSync(removed) ? readFileSync(removed, 'utf8').split('\n') : []
    assert.deepEqual([kept, tool, skill].filter((path) => gone.includes(path)), [], 'a live link was removed before its replacement existed')
  })
})
