"""Music detection is simulated; a silent MP4 checks real audio/video cuts."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location('remove_music', SCRIPTS/'remove-music-batch.py')
music = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(music)


class MusicRemovalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.commands = []

    def fake_ffmpeg(self, *args):
        self.commands.append([str(arg) for arg in args])
        output = Path(args[-1])
        if output.suffix == '.wav':
            with wave.open(str(output), 'wb') as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b'\0\0' * 16000 * 16)
        else:
            output.write_bytes(b'clean media')

    def test_recursive_selection_excludes_outputs(self):
        nested = self.root/'Une émission'
        nested.mkdir()
        for name in ('audio.MP3', 'audio-sans-musique.mp3', 'video.mp4', 'video-sans-musique.MP4'):
            (nested/name).touch()
        self.assertEqual(music.media_files(self.root, 'mp3'), [nested/'audio.MP3'])
        self.assertEqual(music.media_files(self.root, 'mp4'), [nested/'video.mp4'])

    def test_cuts_and_report_for_both_formats(self):
        for suffix in ('.mp3', '.MP4'):
            with self.subTest(suffix=suffix):
                source = self.root/('Une émission'+suffix)
                source.write_bytes(b'original media')
                with patch.object(music, 'run', self.fake_ffmpeg), patch.object(
                        music, 'detect_yamnet', return_value=[(2, 14, 'music')]):
                    removed = music.process_file(source, object())
                self.assertEqual(removed, 10)
                self.assertEqual(source.read_bytes(), b'original media')
                dest, report_path = music.result_paths(source)
                self.assertEqual(dest.read_bytes(), b'clean media')
                report = json.loads(report_path.read_text())
                self.assertEqual(report['removed'], [[3, 13]])
                self.assertEqual(report['mapping'][-1]['clean_end'], 6)
                command = self.commands[-1]
                filters = command[command.index('-filter_complex')+1]
                self.assertIn('atrim=start=13.000000:end=16.000000', filters)
                if suffix == '.MP4':
                    self.assertIn('trim=start=13.000000:end=16.000000', filters)
                    self.assertIn('concat=n=2:v=1:a=1', filters)
                    self.assertIn('libx264', command)
                else:
                    self.assertIn('concat=n=2:v=0:a=1', filters)
                with patch.object(music, 'run') as run:
                    with self.assertRaises(FileExistsError):
                        music.process_file(source, object())
                    run.assert_not_called()

    def test_no_music_copies_without_reencoding(self):
        source = self.root/'source.mp4'
        source.write_bytes(b'original media')
        with patch.object(music, 'run', self.fake_ffmpeg), patch.object(
                music, 'detect_yamnet', return_value=[(0, 16, 'keep')]):
            self.assertEqual(music.process_file(source, object()), 0)
        self.assertEqual(len(self.commands), 1)
        self.assertEqual(music.result_paths(source)[0].read_bytes(), source.read_bytes())

    def test_existing_report_is_preserved(self):
        source = self.root/'source.mp3'
        source.touch()
        dest, report = music.result_paths(source)
        report.write_text('existing report')
        with self.assertRaises(FileExistsError):
            music.process_file(source, object())
        self.assertEqual(report.read_text(), 'existing report')
        self.assertFalse(dest.exists())

    def test_encoding_failure_leaves_no_partial_result(self):
        source = self.root/'source.mp4'
        source.write_bytes(b'original')
        def fail(*args):
            self.fake_ffmpeg(*args)
            if Path(args[-1]).suffix == '.mp4':
                raise subprocess.CalledProcessError(1, args)
        with patch.object(music, 'run', fail), patch.object(
                music, 'detect_yamnet', return_value=[(2, 14, 'music')]):
            with self.assertRaises(subprocess.CalledProcessError):
                music.process_file(source, object())
        self.assertTrue(all(not p.exists() for p in music.result_paths(source)))
        self.assertEqual(source.read_bytes(), b'original')

    def test_legacy_batch_keeps_original_name_filter(self):
        original = self.root/'BreizhStorming-2026-12-29-1234.mp3'
        original.touch()
        (self.root/'other.mp3').touch()
        with patch.object(sys, 'argv', ['remove-music-batch.py', '--directory', str(self.root)]), \
                patch.object(music.shutil, 'which', return_value='ffmpeg'), \
                patch.object(music, 'load_yamnet', return_value=object()), \
                patch.object(music, 'process_file', return_value=0) as process:
            music.main()
        self.assertEqual(process.call_count, 1)
        self.assertEqual(process.call_args.args[0], original.resolve())

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg/ffprobe unavailable')
    def test_real_mp4_keeps_video_and_audio_synchronized(self):
        source = self.root/'silent test.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                        'color=c=blue:s=32x32:r=12:d=16', '-f', 'lavfi', '-i',
                        'anullsrc=r=16000:cl=mono', '-t', '16', '-c:v', 'libx264',
                        '-c:a', 'aac', str(source)], check=True)
        with patch.object(music, 'detect_yamnet', return_value=[(2, 14, 'music')]):
            music.process_file(source, object())
        dest, _ = music.result_paths(source)
        probe = subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
                                         '-of', 'json', str(dest)], text=True)
        streams = {s['codec_type']: float(s['duration']) for s in json.loads(probe)['streams']}
        self.assertEqual(set(streams), {'video', 'audio'})
        self.assertAlmostEqual(streams['video'], 6, delta=.15)
        self.assertAlmostEqual(streams['audio'], streams['video'], delta=.15)


if __name__ == '__main__':
    unittest.main()
