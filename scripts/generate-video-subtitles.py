#!/usr/bin/env python3
"""Generate two Breton SRTs using the local KeltiaWave backend."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from subtitle_format import choose_files, identify_name, positive_int, text_blocks, subtitle_path


def to_srt(segments, max_words=14, max_lines=1, max_chars=35):
    def timestamp(milliseconds):
        seconds, ms = divmod(milliseconds, 1000)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"

    cues = []
    previous_end = 0
    for segment in segments:
        text = " ".join(str(segment.get("text", "")).split())
        if not text:
            continue
        start, end = float(segment["start"]), float(segment["end"])
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            raise ValueError("Invalid timestamp in server response")
        start_ms = max(previous_end, round(start * 1000))
        end_ms = round(end * 1000)
        if end_ms <= start_ms:
            raise ValueError("Overlapping or excessively short segments in server response")
        blocks = text_blocks(text, max_words, max_lines, max_chars)
        if end_ms - start_ms < len(blocks):
            raise ValueError("Segment too short for its text")
        weights = [len(block.replace("\n", " ").split()) for block in blocks]
        total, elapsed = sum(weights), 0
        for block, weight in zip(blocks, weights):
            a = start_ms + round((end_ms - start_ms) * elapsed / total)
            elapsed += weight
            b = start_ms + round((end_ms - start_ms) * elapsed / total)
            cues.append(f"{len(cues) + 1}\n{timestamp(a)} --> {timestamp(b)}\n{block}\n")
        previous_end = end_ms
    if not cues:
        raise ValueError("No timestamped segments received; no SRT created")
    return "\n".join(cues)


def choose_video(mp4_only=False, mp3_only=False):
    folder = Path(__file__).resolve().parent / "download"
    extensions = (".mp4",) if mp4_only else (".mp3",) if mp3_only else (".mp4", ".mp3")
    videos = sorted((p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in
                     extensions),
                    key=lambda p: p.stat().st_mtime, reverse=True) if folder.is_dir() else []
    if not videos:
        raise OSError(f"No {'/'.join(ext[1:].upper() for ext in extensions)} files in {folder}")
    for i, video in enumerate(videos, 1):
        print(f"{i}. {video.relative_to(folder)}")
    return choose_files(videos, 'Numbers (e.g. 1,3,4) or video/audio path: ', allow_path=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", nargs="?", type=Path, help="When omitted: interactive selection in scripts/download")
    parser.add_argument("--api-url", default="http://127.0.0.1:8100", help="Backend origin (local by default)")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing SRTs")
    parser.add_argument('--engine', choices=('vosk', 'whisper', 'both'), default='both',
                        help='Transcribe with Vosk, Whisper, or both (default)')
    parser.add_argument('--max-words', type=positive_int, default=14, help='Maximum words per subtitle (14)')
    parser.add_argument('--max-lines', type=positive_int, default=1, help='Maximum lines per subtitle (1)')
    parser.add_argument('--max-chars', type=positive_int, default=35, help='Maximum characters per line (35, except longer words)')
    parser.add_argument('--align', action='store_true', help='After generation, align Whisper SRT timings to Vosk')
    media_filter = parser.add_mutually_exclusive_group()
    media_filter.add_argument('--mp4-only', action='store_true', help='Only list and accept MP4 files')
    media_filter.add_argument('--mp3-only', action='store_true', help='Only list and accept MP3 files')
    parser.add_argument("--mp3", action="store_true", help="Also extract MP3 beside each MP4; preserve existing MP3")
    args = parser.parse_args()
    if args.align and args.engine == 'vosk':
        parser.error('--align requires Whisper; use --engine both or --engine whisper')
    videos = [args.video] if args.video else choose_video(args.mp4_only, args.mp3_only)
    videos = [video.expanduser().resolve() for video in videos]
    for video in videos:
        if (not video.is_file()
                or (args.mp4_only and video.suffix.lower() != '.mp4')
                or (args.mp3_only and video.suffix.lower() != '.mp3')):
            parser.error(f"Invalid media file: {video}")
    results = []
    for video in videos:
        if args.mp3:
            mp3 = video.with_suffix('.mp3')
            if mp3.exists():
                print(f"Bypass MP3 extraction: file already exists, preserved: {mp3}")
            else:
                if not shutil.which('ffmpeg'):
                    parser.error('Missing dependency: ffmpeg')
                conversion = subprocess.run([
                    'ffmpeg', '-nostdin', '-n', '-i', str(video), '-map', '0:a:0',
                    '-vn', '-codec:a', 'libmp3lame', '-q:a', '0', str(mp3),
                ])
                if conversion.returncode:
                    mp3.unlink(missing_ok=True)
                    results.append(1)
                    continue
                print(f"MP3 saved: {mp3}")
        result = generate_file(args, parser, video)
        if result == 0 and args.align:
            whisper = subtitle_path(video.parent, 'whisper', f'{video.stem}.br', args.max_chars, args.max_lines)
            inputs = [whisper, subtitle_path(video.parent, 'vosk', f'{video.stem}.br', args.max_chars, args.max_lines)]
            inputs += [inputs[-1].with_suffix('.json')]
            newest_input = max((p.stat().st_mtime_ns for p in inputs if p.is_file()), default=0)
            cached = [p for p in video.parent.glob('*.srt')
                      if identify_name(p) == ('whisper-sync', f'{video.stem}.br', args.max_chars, args.max_lines)
                      and p.stat().st_size > 0 and p.stat().st_mtime_ns >= newest_input]
            if cached and not args.overwrite:
                print(f"Bypass Whisper Sync: result already exists, preserved: {max(cached, key=lambda p: p.stat().st_mtime_ns)}")
                results.append(result)
                continue
            result = subprocess.run([
                sys.executable, str(Path(__file__).with_name('synchro-whisper-vosk.py')), str(whisper),
                '--max-words', str(args.max_words), '--max-lines', str(args.max_lines),
                '--max-chars', str(args.max_chars),
            ]).returncode
        results.append(result)
    return 1 if any(results) else 0


def generate_file(args, parser, video):
    if not video.is_file():
        parser.error(f"Media file not found: {video}")
    engines = ('vosk', 'whisper') if args.engine == 'both' else (args.engine,)
    outputs = {engine: subtitle_path(video.parent, engine, f"{video.stem}.br", args.max_chars, args.max_lines) for engine in engines}
    pending = {engine: path for engine, path in outputs.items()
               if args.overwrite or not path.is_file() or path.stat().st_size == 0}
    for engine in outputs:
        if engine not in pending:
            print(f"Bypass {engine}: SRT already exists, preserved: {outputs[engine]}")
    if not pending:
        return 0
    for tool in ('ffmpeg', 'curl'):
        if not shutil.which(tool):
            parser.error(f'Missing dependency: {tool}')
    reachable = subprocess.run([
        "curl", "--silent", "--show-error", "--connect-timeout", "3",
        "--max-time", "5", "--output", "/dev/null", f"{args.api_url.rstrip('/')}/",
    ])
    if reachable.returncode:
        print(
            f"Backend unreachable: {args.api_url}\n"
            "Start Docker Desktop, then run from scripts:\n"
            "  ./start-docker.sh --no-browser\n"
            "Wait until the backend is ready, then run this generator again.\n"
            "The media file is preserved; no need to download it again.\n"
            "If the backend uses another address, specify --api-url.",
            file=sys.stderr,
        )
        return 1
    failures = 0
    with tempfile.TemporaryDirectory(prefix="keltia-subtitles-") as temporary:
        audio = Path(temporary) / "audio.wav"
        print("Extracting mono 16 kHz audio…", flush=True)
        subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", str(video),
                        "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(audio)], check=True)
        for engine, output in pending.items():
            print(f"Transcribing with {engine} (may take several minutes)…", flush=True)
            response = Path(temporary) / f"{engine}.json"
            url = f"{args.api_url.rstrip('/')}/api/subtitles/transcribe?language=br&engine={engine}"
            request = subprocess.run(["curl", "--silent", "--show-error", "--fail-with-body",
                                      "--connect-timeout", "10", "--output", str(response),
                                      "--form", f"audio_file=@{audio};type=audio/wav", url])
            if request.returncode:
                print(f"{engine} failed: check the backend and models. "
                      f"{response.read_text()[:1000] if response.exists() else ''}", file=sys.stderr)
                failures += 1
                continue
            try:
                content = to_srt(json.loads(response.read_text())["segments"], args.max_words, args.max_lines, args.max_chars)
                # Aucun fichier final partiel si la conversion échoue.
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent,
                                                 prefix=".subtitles-", delete=False) as handle:
                    temporary_output = Path(handle.name)
                    handle.write(content)
                try:
                    temporary_output.replace(output)
                finally:
                    temporary_output.unlink(missing_ok=True)
                # Conserver notamment les mots Vosk pour la synchronisation fine.
                output.with_suffix('.json').write_text(response.read_text(), encoding='utf-8')
                print(f"SRT saved: {output}", flush=True)
            except (ValueError, KeyError, TypeError) as error:
                print(f"{engine} failed: {error}", file=sys.stderr)
                failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError, EOFError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nGeneration interrupted.", file=sys.stderr)
        sys.exit(130)
