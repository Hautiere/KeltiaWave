import importlib.util
from pathlib import Path
import tempfile
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

SPEC = importlib.util.spec_from_file_location('synchro', Path(__file__).resolve().parents[1] / 'synchro-whisper-vosk.py')
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


class AlignmentTests(unittest.TestCase):
    def test_format_limits_and_text_preserved(self):
        from subtitle_format import text_blocks
        text = ' '.join(['brezhoneg'] * 31)
        for words, lines in [(5, 1), (12, 2), (3, 3)]:
            blocks = text_blocks(text, words, lines)
            self.assertTrue(all(len(block.split()) <= words for block in blocks))
            self.assertTrue(all(len(block.splitlines()) <= lines for block in blocks))
            self.assertEqual(' '.join(' '.join(block.split()) for block in blocks), text)

    def test_existing_results_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            prefix = str(Path(folder)/'émission.br')
            first, report = sync.result_paths(prefix)
            first.write_text('original')
            second, report2 = sync.result_paths(prefix)
            self.assertEqual(second.name, 'whisper-sync-c35-l1-v2-émission.br.srt')
            report2.write_text('rapport existant')
            third, _ = sync.result_paths(prefix)
            self.assertEqual(third.name, 'whisper-sync-c35-l1-v3-émission.br.srt')
            self.assertEqual(first.read_text(), 'original')

    def test_shift_preserves_text(self):
        cues = [dict(start=5, end=7, text='Demat deoc’h,\nmignoned !')]
        words = sync.tokens([dict(start=6, end=8, text="demat deoc'h mignoned")])
        result, report = sync.align(cues, words)
        self.assertEqual(result[0], dict(start=6, end=8, text=cues[0]['text']))
        self.assertEqual(report[0]['status'], 'recalé')

    def test_unrelated_keeps_original(self):
        cues = [dict(start=5, end=7, text='Demat deoc’h mignoned')]
        result, _ = sync.align(cues, sync.tokens([dict(start=6, end=8, text='autre phrase différente')]))
        self.assertEqual(result, cues)

    def test_distant_repeated_phrase_not_used(self):
        cues = [dict(start=5, end=7, text='demat deoch')]
        result, _ = sync.align(cues, sync.tokens([dict(start=100, end=102, text='demat deoch')]))
        self.assertEqual(result, cues)

    def test_conflict_reverts(self):
        cues = [dict(start=5, end=7, text='demat deoch mignoned'),
                dict(start=7, end=9, text='unrelated words here')]
        result, report = sync.align(cues, sync.tokens([dict(start=6, end=8, text='demat deoch mignoned')]))
        self.assertEqual(result, cues)
        self.assertIn('conflit', report[0]['status'])

    def test_srt_roundtrip_and_word_json(self):
        cues = [dict(start=3600, end=3602.123, text='Demat\ndeoc’h !')]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.srt'
            path.write_text(sync.write_srt(cues), encoding='utf-8')
            self.assertEqual(sync.read_srt(path), cues)
            path = Path(folder)/'test.json'
            path.write_text('{"words":[{"word":"demat", "start":1.2,"end":1.5}]}')
            words, _ = sync.load_vosk(path)
            self.assertEqual(words[0]['start'], 1.2)


if __name__ == '__main__':
    unittest.main()
