"""Tests du menu, avec téléchargements et backend simulés."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.scripts = self.root/'scripts'
        self.scripts.mkdir()
        self.download = self.scripts/'download'
        self.download.mkdir()
        for name in ('prepare-medias.sh', 'generate-video-subtitles.py',
                     'synchro-whisper-vosk.py', 'reformat-srt.py', 'subtitle_format.py',
                     'media_download_cache.py'):
            shutil.copyfile(SCRIPTS/name, self.scripts/name)
        binary = self.root/'bin'
        binary.mkdir()
        code = '''import sys,json,pathlib,os
tool=pathlib.Path(sys.argv[0]).name
a=sys.argv[1:]
with open(os.environ['COMMAND_LOG'],'a') as log:
 log.write(json.dumps([tool,*a])+'\\n')
if tool=='yt-dlp':
 folder=pathlib.Path(a[a.index('--paths')+1])
 extension='mp3' if '--extract-audio' in a else 'mp4'
 template=a[a.index('--output')+1]
 name='Émission.br.'+extension if template.startswith('%(title)') else template.replace('%(ext)s',extension)
 path=folder/name
 if not path.exists(): path.write_bytes(b'original media')
 if '--print-to-file' in a:
  pathlib.Path(a[a.index('--print-to-file')+2]).write_text(json.dumps(str(path))+'\\n')
elif tool=='ffmpeg': pathlib.Path(a[-1]).touch()
elif tool=='curl':
 path=a[a.index('--output')+1]
 if path!='/dev/null':
  words=[{'word':w,'start':i,'end':i+1} for i,w in enumerate('demat deoch mignoned penaos emañ kont ganeoc’h hiziv'.split())]
  pathlib.Path(path).write_text(json.dumps({'segments':[{'start':0,'end':8,'text':' '.join(w['word'] for w in words)}],'words':words}))
'''
        for tool in ('yt-dlp', 'ffmpeg', 'curl'):
            path = binary/tool
            path.write_text('#!'+sys.executable+'\n'+code)
            path.chmod(0o755)
        self.log = self.root/'commands.jsonl'
        self.env = dict(os.environ, PATH=str(binary)+os.pathsep+os.environ['PATH'], COMMAND_LOG=str(self.log))

    def launch(self, choice, answers):
        result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh')],
                                input=f'{choice}\n'+answers, text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        return result.stdout

    def test_generation_modes(self):
        for choice, extension, count in ((1,'mp4',3),(2,'mp4',0),(3,'mp4',2),
                                         (4,'mp3',0),(5,'mp3',2),(6,'mp3',3)):
            with self.subTest(choice=choice):
                for path in self.download.iterdir():
                    path.unlink()
                self.launch(choice, 'https://youtu.be/test\n')
                self.assertEqual(len(list(self.download.glob('*.'+extension))), 1)
                srts = list(self.download.glob('*.srt'))
                self.assertEqual(len(srts), count)
                for path in srts:
                    self.assertIn('-c35-l1-', path.name)
                    for block in path.read_text().strip().split('\n\n'):
                        lines = block.splitlines()[2:]
                        self.assertEqual(len(lines), 1)
                        self.assertLessEqual(len(lines[0]), 35)

    def test_reformat_modes_and_no_overwrite(self):
        content = '1\n00:00:00,000 --> 00:00:08,000\ndemat deoch mignoned penaos emañ kont ganeoc’h hiziv\n'
        for engine in ('vosk','whisper','whisper-sync'):
            (self.download/f'{engine}-c35-l1-Titre.br.srt').write_text(content)
        for choice, engines in ((7,('vosk',)),(8,('whisper',)),
                                (9,('vosk','whisper')),(10,('whisper-sync',))):
            with self.subTest(choice=choice):
                output = self.launch(choice, '1\n20\n2\n')
                self.assertIn('Maximum characters', output)
                self.assertIn('Maximum lines', output)
                for engine in engines:
                    self.assertTrue((self.download/f'{engine}-c20-l2-Titre.br.srt').exists())
                    self.assertEqual((self.download/f'{engine}-c35-l1-Titre.br.srt').read_text(), content)
        self.assertTrue(list(self.download.glob('*-v2-*.srt')))

    def test_sync_menu(self):
        content = '1\n00:00:00,000 --> 00:00:08,000\ndemat deoch mignoned penaos emañ kont\n'
        for engine in ('vosk', 'whisper'):
            (self.download/f'{engine}-c35-l1-Titre.br.srt').write_text(content)
        self.launch(11, '1\n')
        self.assertTrue((self.download/'whisper-sync-c35-l1-Titre.br.srt').exists())
        self.launch(11, '1\n')
        self.assertTrue((self.download/'whisper-sync-c35-l1-v2-Titre.br.srt').exists())
        for engine in ('vosk', 'whisper'):
            self.assertEqual((self.download/f'{engine}-c35-l1-Titre.br.srt').read_text(), content)

    def test_multiple_mp4_selection(self):
        for name in ('A.mp4', 'B.mp4', 'C.MP4', 'D vidéo.mp4'):
            (self.download/name).touch()
        self.launch(12, '1,99\n1,3, 4,1\n')
        self.assertEqual({p.name for p in self.download.glob('*.mp3')},
                         {'A.mp3', 'C.mp3', 'D vidéo.mp3'})
        self.assertFalse((self.download/'A-v2.mp3').exists())

    def test_multiple_subtitle_selection(self):
        content = '1\n00:00:00,000 --> 00:00:08,000\ndemat deoch mignoned\n'
        for title in ('A', 'B', 'C', 'D'):
            for engine in ('vosk', 'whisper'):
                (self.download/f'{engine}-c35-l1-{title}.br.srt').write_text(content)
        self.launch(9, '1,99\n1,3, 4,1\n20\n2\n')
        for engine in ('vosk', 'whisper'):
            self.assertEqual({p.name for p in self.download.glob(f'{engine}-c20-l2-*.srt')},
                             {f'{engine}-c20-l2-{title}.br.srt' for title in ('A','C','D')})
        self.launch(11, '0\n1,3, 4,1\n')
        self.assertEqual(len(list(self.download.glob('whisper-sync-*.srt'))), 3)

    def test_multiple_generation_selection(self):
        for name in ('A.mp4', 'B.mp4', 'C.mp3', 'D vidéo.mp4'):
            (self.download/name).touch()
        # Le générateur classe par date ; identifier les mêmes entrées que lui.
        videos = sorted([*self.download.glob('*.mp4'), *self.download.glob('*.mp3')],
                        key=lambda p: p.stat().st_mtime, reverse=True)
        result = subprocess.run(['python3', str(self.scripts/'generate-video-subtitles.py')],
                                input='1,99\n1,3, 4,1\n', text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        for engine in ('vosk','whisper'):
            self.assertEqual({p.name for p in self.download.glob(f'{engine}-*.srt')},
                             {f'{engine}-c35-l1-{videos[i].stem}.br.srt' for i in (0,2,3)})

    def test_existing_mp4_complete_pipeline(self):
        for name in ('A vidéo.MP4', 'B.mp4'):
            (self.download/name).touch()
        (self.download/'excluded.mp3').touch()
        # Le mode local ne doit jamais invoquer le téléchargeur.
        downloader = self.root/'bin'/'yt-dlp'
        downloader.write_text('#!'+sys.executable+'\nraise SystemExit(99)\n')
        originals = {p.name: p.read_bytes() for p in self.download.iterdir()}
        self.launch(13, '1,2,1\n')
        for stem in ('A vidéo', 'B'):
            for engine in ('vosk', 'whisper', 'whisper-sync'):
                self.assertTrue((self.download/f'{engine}-c35-l1-{stem}.br.srt').exists())
        self.assertFalse(list(self.download.glob('*excluded*.srt')))
        for name, content in originals.items():
            self.assertEqual((self.download/name).read_bytes(), content)
        result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh'),
                                 '--local-subtitles', '--max-chars', '35', '--max-lines', '1'],
                                input='1,2\n', text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertFalse(list(self.download.glob('whisper-sync-c35-l1-v2-*.srt')))
        self.assertIn('Bypass Whisper Sync', result.stdout)
        self.assertFalse(list(self.download.glob('vosk-c35-l1-v2-*.srt')))

    def test_existing_mp3_complete_pipeline(self):
        nested = self.download/'Une émission'
        nested.mkdir()
        media = [self.download/'A audio.MP3', nested/'B épisode.mp3']
        for path in media:
            path.write_bytes(b'original audio preserved')
        (self.download/'excluded.mp4').touch()
        (self.root/'bin'/'yt-dlp').write_text('#!'+sys.executable+'\nraise SystemExit(99)\n')
        output = self.launch(15, '1,2,1\n')
        self.assertLess(output.index('Transcribing with vosk'), output.index('Transcribing with whisper'))
        originals = {}
        for path in media:
            self.assertEqual(path.read_bytes(), b'original audio preserved')
            for engine in ('vosk', 'whisper', 'whisper-sync'):
                srt = path.parent/f'{engine}-c35-l1-{path.stem}.br.srt'
                self.assertTrue(srt.exists())
                originals[srt] = srt.read_text()
        self.assertFalse(list(self.download.glob('*excluded*.srt')))
        # La relance réutilise les transcriptions sans appeler le backend.
        (self.root/'bin'/'curl').write_text('#!'+sys.executable+'\nraise SystemExit(99)\n')
        result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh'),
                                 '--local-mp3-subtitles', '--max-chars', '35', '--max-lines', '1'],
                                input='1,2\n', text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        for path in media:
            self.assertFalse((path.parent/f'whisper-sync-c35-l1-v2-{path.stem}.br.srt').exists())
        self.assertIn('Bypass Whisper Sync', result.stdout)
        for path, content in originals.items():
            self.assertEqual(path.read_text(), content)

    def test_mp3_filter_rejects_mp4_path(self):
        mp4 = self.download/'video.mp4'
        mp4.touch()
        result = subprocess.run(['python3', str(self.scripts/'generate-video-subtitles.py'),
                                 '--mp3-only', '--align', str(mp4)],
                                text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Invalid media file', result.stderr)
        self.assertFalse(list(self.download.glob('*.srt')))

    def test_local_mp3_no_matching_files(self):
        (self.download/'video.mp4').touch()
        result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh'), '--local-mp3-subtitles'],
                                text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 1)
        self.assertIn('No MP3 files', result.stderr)
        self.assertFalse(list(self.download.glob('*.srt')))

    def test_music_removal_menu_and_flags(self):
        runner = self.scripts/'remove-music-batch.py'
        runner.write_text('import sys\nprint("music runner:", " ".join(sys.argv[1:]))\n')
        for choice, media_type in ((16, 'mp3'), (17, 'mp4')):
            with self.subTest(choice=choice):
                self.assertIn(f'music runner: --interactive --media-type {media_type}',
                              self.launch(choice, ''))
                result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh'),
                                         f'--remove-music-{media_type}'],
                                        text=True, capture_output=True, env=self.env)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f'--interactive --media-type {media_type}', result.stdout)

    def test_music_removal_uses_existing_venv(self):
        binary = self.scripts/'.venv-music'/'bin'
        binary.mkdir(parents=True)
        python = binary/'python'
        python.write_text('#!/bin/sh\nprintf "music venv: %s\\n" "$*"\n')
        python.chmod(0o755)
        self.assertIn('music venv:', self.launch(16, ''))

    def test_music_removal_rejects_url(self):
        result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh'),
                                 '--remove-music-mp4', 'https://example.com/video.mp4'],
                                text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 2)
        self.assertIn('do not provide a URL', result.stderr)

    def test_mp3_single_engine_download_modes(self):
        for choice, engine in ((18, 'vosk'), (19, 'whisper')):
            with self.subTest(choice=choice):
                self.launch(choice, 'https://example.com/audio\n')
                self.assertTrue((self.download/f'{engine}-c35-l1-Émission.br.br.srt').exists())
                calls = [json.loads(line) for line in self.log.read_text().splitlines()]
                transcriptions = [c[-1] for c in calls if c[0] == 'curl' and '--form' in c]
                self.assertEqual(sum(f'engine={engine}' in url for url in transcriptions), 1)
        self.assertFalse(list(self.download.glob('whisper-sync-*.srt')))

    def test_mp3_single_engine_local_modes(self):
        (self.download/'local.mp3').write_bytes(b'original')
        self.launch(20, '1\n')
        self.assertTrue((self.download/'vosk-c35-l1-local.br.srt').exists())
        self.assertFalse(list(self.download.glob('whisper-*.srt')))
        self.launch(21, '1\n')
        self.assertTrue((self.download/'whisper-c35-l1-local.br.srt').exists())
        self.assertFalse(list(self.download.glob('whisper-sync-*.srt')))

    def test_resume_url_skips_download_and_existing_transcriptions(self):
        self.launch(18, 'https://example.com/audio\n')
        vosk = self.download/'vosk-c35-l1-Émission.br.br.srt'
        before = vosk.read_bytes()
        output = self.launch(6, 'https://example.com/audio\n')
        self.assertIn('Bypass download and conversion', output)
        self.assertIn('Bypass vosk', output)
        self.assertEqual(vosk.read_bytes(), before)
        calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual(sum(c[0] == 'yt-dlp' for c in calls), 1)
        urls = [c[-1] for c in calls if c[0] == 'curl' and '--form' in c]
        self.assertEqual(sum('engine=vosk' in url for url in urls), 1)
        self.assertEqual(sum('engine=whisper' in url for url in urls), 1)
        # Après réussite, une relance ne doit exécuter aucun outil coûteux.
        for tool in ('yt-dlp', 'ffmpeg', 'curl'):
            (self.root/'bin'/tool).write_text('#!'+sys.executable+'\nraise SystemExit(99)\n')
        output = self.launch(6, 'https://example.com/audio\n')
        for message in ('Bypass download and conversion', 'Bypass vosk', 'Bypass whisper', 'Bypass Whisper Sync'):
            self.assertIn(message, output)
        self.assertFalse(list(self.download.glob('whisper-sync-c35-l1-v2-*.srt')))

    def test_single_engine_cli_options(self):
        for flag, engine in (('--mp3-vosk', 'vosk'), ('--mp3-whisper', 'whisper')):
            result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh'), flag,
                                     'https://example.com/audio'],
                                    text=True, capture_output=True, env=self.env)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertTrue((self.download/f'{engine}-c35-l1-Émission.br.br.srt').exists())
        (self.download/'local.mp3').write_bytes(b'original')
        result = subprocess.run(['bash', str(self.scripts/'prepare-medias.sh'), '--local-mp3-vosk'],
                                input=str(self.download/'local.mp3')+'\n',
                                text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertTrue((self.download/'vosk-c35-l1-local.br.srt').exists())
        self.assertFalse((self.download/'whisper-c35-l1-local.br.srt').exists())

    def test_empty_transcript_is_regenerated(self):
        media = self.download/'local.mp3'
        media.write_bytes(b'original')
        srt = self.download/'vosk-c35-l1-local.br.srt'
        srt.touch()
        self.launch(20, '1\n')
        self.assertGreater(srt.stat().st_size, 0)

    def test_stale_alignment_is_refreshed_without_transcribing_again(self):
        media = self.download/'local.mp3'
        media.write_bytes(b'original')
        self.launch(15, '1\n')
        aligned = self.download/'whisper-sync-c35-l1-local.br.srt'
        os.utime(aligned, ns=(1, 1))
        (self.root/'bin'/'curl').write_text('#!'+sys.executable+'\nraise SystemExit(99)\n')
        self.launch(15, '1\n')
        self.assertTrue((self.download/'whisper-sync-c35-l1-v2-local.br.srt').exists())

    def test_explicit_overwrite_still_regenerates_selected_engine(self):
        (self.download/'local.mp3').write_bytes(b'original')
        self.launch(20, '1\n')
        result = subprocess.run(['python3', str(self.scripts/'generate-video-subtitles.py'),
                                 str(self.download/'local.mp3'), '--engine', 'vosk', '--overwrite'],
                                text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        urls = [c[-1] for c in calls if c[0] == 'curl' and '--form' in c]
        self.assertEqual(sum('engine=vosk' in url for url in urls), 2)
        self.assertFalse(any('engine=whisper' in url for url in urls))

    def test_radiofrance_direct_mp3_has_short_readable_name(self):
        url = ('https://media.radiofrance-podcast.net/podcast09/'
               '27756-01.12.2026-ITEMA_24773914-2026B21660S0335-NET_29A_'
               '20726BDB-5214-423E-B5CC-6447ABEA5F6F-21-'
               '072656f07cde7c8279d291c3f35c1983.mp3')
        # Le copier-coller Markdown fourni par l'utilisateur reste accepté.
        self.launch(4, f'[{url}]({url})\n')
        media = self.download/'Keleier-2026-12-01-0630.mp3'
        self.assertTrue(media.exists())
        calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        command = next(c for c in calls if c[0] == 'yt-dlp')
        self.assertEqual(command[command.index('--output')+1], 'Keleier-2026-12-01-0630.%(ext)s')
        self.assertIn('--trim-filenames', command)
        self.launch(18, url+'\n')
        self.assertTrue((self.download/'vosk-c35-l1-Keleier-2026-12-01-0630.br.srt').exists())
        calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual(sum(c[0] == 'yt-dlp' for c in calls), 1)


if __name__ == '__main__':
    unittest.main()
