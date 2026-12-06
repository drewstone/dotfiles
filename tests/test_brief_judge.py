"""The report skill's brief-judge reads its level-three anchors from the climb rubric."""
import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / 'claude' / 'skills' / 'report' / 'scripts' / 'brief-judge'


def load():
    loader = importlib.machinery.SourceFileLoader('brief_judge', str(SKILL))
    spec = importlib.util.spec_from_loader('brief_judge', loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class BriefJudge(unittest.TestCase):
    def test_level_three_is_read_from_the_climb_rubric(self):
        bj = load()
        anchors = bj.load_anchors()
        self.assertEqual(sorted(anchors), sorted(key for key, *_ in bj.DIMENSIONS))
        for key, text in anchors.items():
            self.assertNotRegex(text, r'\]\(|\]\[|`', f'{key} keeps Markdown link syntax')
        self.assertIn('Feynman', anchors['refutation'])
        prompt = bj.build_prompt('Status: all good.', '[page structure] markdown', None, anchors)
        for text in anchors.values():
            self.assertIn(text, prompt)
        self.assertNotIn(' 3: ', ' '.join(levels for *_, levels in bj.DIMENSIONS))

    def test_a_rubric_missing_a_level_three_line_stops_the_judge(self):
        bj = load()
        text = bj.RUBRIC.read_text()
        start = text.index('\n   **3:**', text.index('**Shape:**'))
        with tempfile.TemporaryDirectory() as tmp:
            rubric = Path(tmp) / 'climb.md'
            rubric.write_text(text[:start] + text[text.index('\n', start + 1):])
            with self.assertRaisesRegex(ValueError, r"no '3:' line for Shape$"):
                bj.load_anchors(rubric)


if __name__ == '__main__':
    unittest.main()


class LedgerRows(unittest.TestCase):
    """brief-judge reads the ledger as climb-log writes it: history lines, then one file per row in a git checkout."""

    def test_last_score_and_confidence_read_lines_and_row_files(self):
        bj = load()

        def score(rid, total, verdict):
            return {'id': rid, 'layer': 'operator', 'hill': 'deliverable score', 'lever': 'deliverable',
                    'result': {'total': total}, 'outcome': {'verdict': verdict}}
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / '.agent' / 'climb.jsonl'
            ledger.parent.mkdir()
            ledger.write_text(__import__('json').dumps(score('old', 18, 'miss')) + '\n')
            self.assertEqual((bj.last_score(ledger), bj.judge_confidence(ledger)), (18, round(1 / 3, 3)))
            rows = ledger.with_suffix('')
            rows.mkdir()
            (rows / '20261206T200000000000Z-000-a.json').write_text(__import__('json').dumps(score('a', 22, 'hit')))
            (rows / '20261206T200001000000Z-000-b.json').write_text(__import__('json').dumps(score('b', 25, 'hit')))
            self.assertEqual((bj.last_score(ledger), bj.judge_confidence(ledger)), (25, round(3 / 5, 3)))
            ledger.unlink()  # a checkout that only has row files
            self.assertEqual(bj.last_score(ledger), 25)
