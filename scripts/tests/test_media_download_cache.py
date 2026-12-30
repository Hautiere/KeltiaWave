import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media_download_cache as cache


class DownloadCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.url = 'https://example.com/audio?id=1&token=private'

    def test_remember_and_find_organized_media(self):
        media = self.root/'Émission [123].mp3'
        media.write_bytes(b'original media')
        cache.remember(self.root, 'mp3', self.url, media)
        self.assertEqual(cache.lookup(self.root, 'mp3', self.url), media)
        folder = self.root/'Émission'
        folder.mkdir()
        moved = media.rename(folder/media.name)
        self.assertEqual(cache.lookup(self.root, 'mp3', self.url), moved)
        self.assertNotIn('private', (self.root/'.prepare-downloads.json').read_text())
        self.assertIsNone(cache.lookup(self.root, 'mp4', self.url))

    def test_missing_empty_or_ambiguous_media_is_not_reused(self):
        media = self.root/'audio.mp3'
        media.write_bytes(b'original media')
        cache.remember(self.root, 'mp3', self.url, media)
        media.unlink()
        self.assertIsNone(cache.lookup(self.root, 'mp3', self.url))
        for folder in ('one', 'two'):
            path = self.root/folder
            path.mkdir()
            (path/media.name).write_bytes(b'copy')
        self.assertIsNone(cache.lookup(self.root, 'mp3', self.url))
        media.touch()
        self.assertIsNone(cache.lookup(self.root, 'mp3', self.url))

    def test_invalid_or_external_index_is_ignored(self):
        index = self.root/'.prepare-downloads.json'
        index.write_text('broken JSON')
        self.assertIsNone(cache.lookup(self.root, 'mp3', self.url))
        index.write_text(json.dumps({cache.key('mp3', self.url): '../outside.mp3'}))
        self.assertIsNone(cache.lookup(self.root, 'mp3', self.url))

    def test_short_templates_and_invalid_radiofrance_date(self):
        self.assertEqual(cache.output_template('https://example.com/audio'),
                         '%(title).120B [%(id).32B].%(ext)s')
        url = 'https://media.radiofrance-podcast.net/podcast09/27756-30.12.2026-ITEMA_long.mp3?tracking=1'
        self.assertEqual(cache.output_template(url), 'Keleier-2026-12-30-0630.%(ext)s')
        self.assertEqual(cache.output_template(url.replace('30.12', '31.02')),
                         '%(title).120B [%(id).32B].%(ext)s')
        self.assertEqual(cache.output_template(url.replace('27756', '99999')),
                         '%(title).120B [%(id).32B].%(ext)s')


if __name__ == '__main__':
    unittest.main()
