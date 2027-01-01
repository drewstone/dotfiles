#!/usr/bin/env node

import fs from 'node:fs'
import path from 'node:path'

const args = process.argv.slice(2)
const json = args.includes('--json')
const maxIndex = args.indexOf('--max')
const max = maxIndex >= 0 ? Number(args[maxIndex + 1]) : 250
const targets = args.filter((arg, index) => {
  if (arg === '--json') return false
  if (arg === '--max') return false
  if (maxIndex >= 0 && index === maxIndex + 1) return false
  return true
})

if (targets.length === 0) {
  console.error('Usage: scan-docs-slop.mjs [--json] [--max N] <file-or-dir>...')
  process.exit(2)
}

const excludedDirs = new Set([
  '.git',
  '.next',
  'dist',
  'node_modules',
  'out',
  'public',
  '.turbo',
])

const extensions = new Set(['.md', '.mdx', '.txt'])

const boundarySeparationContext =
  /\b(raw protocol|protocol fallback|without implying any protocol guarantee|chain\/indexer|live operator|operator endpoint|product\/API-key|hosted app owns|protocol page owns|generic protocol route|raw service state)\b/i

// The word rules below are house style. Counted on public pull requests, docs and posts, these words are as common in
// people's text as in agents', so a match says the sentence can be better, never who wrote it.
const rules = [
  {
    id: 'boundary-hosted-protocol',
    severity: 'high',
    pattern:
      /\b(protocol|onchain|decentralized|trustless)\b.*\b(hosted|cloud)\b|\b(hosted|cloud)\b.*\b(protocol|onchain|decentralized|trustless)\b/i,
    message:
      'Check protocol-vs-hosted-infra boundary. Name what the protocol enforces and what hosted infrastructure does.',
  },
  {
    id: 'claim-secure-without-mechanism',
    severity: 'high',
    pattern:
      /\b(secure|verifiable|auditable|trustless|decentralized|production-grade|enterprise-grade)\b/i,
    exclude:
      /\b(private key|private keys|private storage|keep .* private|privacy pool|secure-code-execution|url=|name=)\b/i,
    message:
      'Load-bearing claim. Make sure the same paragraph names the mechanism, source of truth, or limitation.',
  },
  {
    id: 'coming-soon-live-state',
    severity: 'high',
    pattern: /\b(coming soon|planned|roadmap|will support|will allow|will add)\b/i,
    message:
      'Launch-state claim. Verify whether this is still future tense or already shipped.',
  },
  {
    id: 'throat-clearing',
    severity: 'medium',
    pattern:
      /\b(here'?s what|here'?s why|here'?s the|at its core|it'?s worth noting|let'?s dive|let'?s unpack|the bottom line|make no mistake|let me be clear|at the end of the day|when it comes to|in today'?s world|going forward|in conclusion|what most people (?:get wrong|miss))\b/i,
    message: 'Throat-clearing phrase. Cut to the fact or instruction.',
  },
  {
    id: 'inflated-adjective',
    severity: 'medium',
    pattern:
      /\b(seamless|robust|powerful|comprehensive|cutting-edge|state-of-the-art|groundbreaking|revolutionary|game-changing|world-class|best-in-class|next-generation)\b/i,
    message: 'Inflated adjective. Replace with the mechanism, number, or concrete capability.',
  },
  {
    id: 'jargon',
    severity: 'medium',
    pattern:
      /\b(landscape|paradigm|synergy|holistic|delve|unlock|showcase|leverage|foster|utilize|facilitate|empower|streamline|tapestry|multifaceted|meticulous|intricate|paramount|transformative|elevate|embark|supercharge|ever-evolving|testament|pivotal|myriad)\b/i,
    message: 'Stock word. Use the plain word the sentence was avoiding.',
  },
  {
    id: 'negative-parallelism',
    severity: 'medium',
    pattern:
      /\b(not just|more than just|not merely|isn'?t just|is not just|not only)\b/i,
    message: 'Formulaic contrast. State the positive claim directly.',
  },
  {
    id: 'em-dash',
    severity: 'medium',
    pattern: /—/,
    message: 'Em dash in prose. Replace with a period, comma, colon, or rewrite.',
  },
]

// Checks on a whole file, for text of 60 words or more. The cut points pick drafts to reread; they are not targets for a
// writer. Share of files each one flags, agents' then people's, counted on public text in December 2026:
//   packed-prose  pull requests 73%, 8%   docs 39%, 8%   posts 11%, 5%
//   absolutes     pull requests 24%, 14%  docs 37%, 6%   posts 23%, 2%, and 18% of passages from old books
//   heavy-bold    pull requests 20%, 6%   docs 36%, 12%  posts 17%, 4%
const countRules = [
  {
    id: 'packed-prose',
    severity: 'medium',
    pattern: /\b(of|to|that|which|it|is|was|be|this|there)\b/gi,
    withoutCode: true,
    flagged: (perThousand) => perThousand <= 60,
    worst: (a, b) => a - b,
    message:
      'Packed prose: the small words that join a sentence are missing. Rewrite what you have to read twice as whole sentences, starting here. Adding words to pass does not help.',
  },
  {
    id: 'absolutes',
    severity: 'medium',
    pattern: /\b(every|never|nothing|nobody|no one|only|exactly|always|none)\b/gi,
    flagged: (perThousand) => perThousand > 12,
    worst: (a, b) => b - a,
    message:
      'Many absolutes. Look for one exception to each "every", "never", "always" and "nothing", starting here, and name it if it exists.',
  },
  {
    id: 'heavy-bold',
    severity: 'medium',
    pattern: /\*\*[^*\n]{2,80}\*\*/g,
    flagged: (perThousand) => perThousand > 20,
    worst: (a, b) => b - a,
    message: 'Heavy bold. Put the point where the sentence starts and keep bold for the few things a reader scans for.',
  },
]

const wordCount = (text) => (text.match(/[A-Za-z][A-Za-z'’-]*/g) ?? []).length

/** Prose only, with line numbers kept: front matter, comments, code blocks, quotes, tables and link targets go. */
function proseOf(text) {
  const blank = (match) => match.replace(/[^\n]/g, ' ')
  return text
    .replace(/\r/g, '')
    .replace(/^---\n[\s\S]*?\n---\n/, blank)
    .replace(/<!--[\s\S]*?-->/g, blank)
    .replace(/^[ \t]*(```|~~~)[\s\S]*?(?:^[ \t]*\1|$(?![\s\S]))/gm, blank)
    .replace(/!\[[^\]\n]*\]\([^)\n]*\)/g, ' ')
    .replace(/\[([^\]\n]+)\]\([^)\n]+\)/g, '$1')
    .replace(/https?:\/\/\S+/g, ' ')
    .replace(/<[^>\n]{1,200}>/g, ' ')
    .replace(/^[ \t]*(>|\||import |export ).*$/gm, '')
}

const withoutCode = (text) =>
  text.replace(/`[^`\n]*`/g, ' ').replace(/\S*[_/#@\d]\S*|\b\w*[a-z][A-Z]\w*\b/g, ' ')

function countFindings(file, text) {
  const prose = proseOf(text)
  if (wordCount(prose) < 60) return []

  const paragraphs = []
  prose.split('\n').forEach((line, index, lines) => {
    if (line.trim() === '') return
    if (index === 0 || lines[index - 1].trim() === '') paragraphs.push({ line: index + 1, text: '' })
    paragraphs.at(-1).text += `${line}\n`
  })
  const long = paragraphs.filter((paragraph) => wordCount(paragraph.text) >= 20)
  const rate = (rule, part) => {
    const read = rule.withoutCode ? withoutCode(part) : part
    return ((read.match(rule.pattern) ?? []).length * 1000) / Math.max(1, wordCount(read))
  }

  return countRules
    .filter((rule) => rule.flagged(rate(rule, prose)))
    .map((rule) => {
      const [start] = (long.length > 0 ? long : paragraphs).toSorted((a, b) =>
        rule.worst(rate(rule, a.text), rate(rule, b.text)),
      )
      return {
        file,
        line: start.line,
        severity: rule.severity,
        rule: rule.id,
        message: rule.message,
        text: text.split(/\r?\n/)[start.line - 1].trim(),
      }
    })
}

function walk(target) {
  const absolute = path.resolve(target)
  if (!fs.existsSync(absolute)) return []

  const stat = fs.statSync(absolute)
  if (stat.isFile()) {
    return extensions.has(path.extname(absolute)) ? [absolute] : []
  }

  if (!stat.isDirectory()) return []

  const entries = fs.readdirSync(absolute, { withFileTypes: true })
  const files = []

  for (const entry of entries) {
    if (entry.isDirectory() && excludedDirs.has(entry.name)) continue
    files.push(...walk(path.join(absolute, entry.name)))
  }

  return files
}

function scanFile(file) {
  const text = fs.readFileSync(file, 'utf8')
  const lines = text.split(/\r?\n/)
  const findings = countFindings(file, text)
  let inFence = false

  lines.forEach((line, index) => {
    const trimmed = line.trim()
    if (/^(```|~~~)/.test(trimmed)) {
      inFence = !inFence
      return
    }
    if (inFence) return
    if (trimmed.startsWith('import ') || trimmed.startsWith('export ')) return
    if (trimmed.startsWith('<') && trimmed.endsWith('>')) return

    for (const rule of rules) {
      if (rule.exclude?.test(line)) continue
      if (rule.pattern.test(line)) {
        if (rule.id === 'boundary-hosted-protocol') {
          const start = Math.max(0, index - 2)
          const end = Math.min(lines.length, index + 3)
          const context = lines.slice(start, end).join('\n')
          if (boundarySeparationContext.test(context)) continue
        }

        findings.push({
          file,
          line: index + 1,
          severity: rule.severity,
          rule: rule.id,
          message: rule.message,
          text: line.trim(),
        })
      }
    }
  })

  return findings
}

const files = [...new Set(targets.flatMap(walk))].sort()
const findings = files.flatMap(scanFile)
const severityRank = { high: 0, medium: 1, low: 2 }
findings.sort((a, b) => {
  const severity = severityRank[a.severity] - severityRank[b.severity]
  if (severity !== 0) return severity
  const file = a.file.localeCompare(b.file)
  if (file !== 0) return file
  return a.line - b.line
})

const limited = findings.slice(0, max)

if (json) {
  console.log(
    JSON.stringify(
      {
        scannedFiles: files.length,
        findingCount: findings.length,
        emittedCount: limited.length,
        findings: limited,
      },
      null,
      2,
    ),
  )
} else {
  const counts = findings.reduce(
    (acc, finding) => {
      acc[finding.severity] += 1
      return acc
    },
    { high: 0, medium: 0, low: 0 },
  )

  console.log(
    `Scanned ${files.length} files. Findings: ${findings.length} (${counts.high} high, ${counts.medium} medium, ${counts.low} low).`,
  )

  for (const finding of limited) {
    const relative = path.relative(process.cwd(), finding.file)
    console.log(
      `${finding.severity.toUpperCase()} ${relative}:${finding.line} ${finding.rule} - ${finding.message}`,
    )
    console.log(`  ${finding.text}`)
  }

  if (limited.length < findings.length) {
    console.log(`... ${findings.length - limited.length} more findings hidden. Re-run with --max ${findings.length}.`)
  }
}
