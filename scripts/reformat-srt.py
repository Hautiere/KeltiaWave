#!/usr/bin/env python3
"""Reformat existing Vosk/Whisper SRTs without retranscribing."""
import argparse
from importlib import import_module
from pathlib import Path
import re
import sys

from subtitle_format import choose_files, positive_int, identify_name, subtitle_path

read_srt = import_module('synchro-whisper-vosk').read_srt
to_srt = import_module('generate-video-subtitles').to_srt


def identify(path):
    info = identify_name(path)
    return info[:2] if info else None


def reformat(path, max_words, max_lines, max_chars=35):
    identity = identify(path)
    if identity is None:
        raise ValueError(f'Unrecognized filename: {path.name}')
    engine, base = identity
    content = to_srt(read_srt(path), max_words, max_lines, max_chars)
    number = 1
    while True:
        output = subtitle_path(path.parent, engine, base, max_chars, max_lines, number)
        try:
            with output.open('x', encoding='utf-8') as stream:
                stream.write(content)
            return output
        except FileExistsError:
            number += 1


def ask_limit(label, default):
    while True:
        answer = input(f'{label} [{default}] : ').strip()
        try:
            return positive_int(answer or str(default))
        except argparse.ArgumentTypeError as error:
            print(error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('srt', nargs='?', type=Path, help='SRT file to reformat directly')
    parser.add_argument('--engine', choices=('vosk', 'whisper', 'whisper-sync', 'vosk-sync', 'both'))
    parser.add_argument('--max-words', type=positive_int)
    parser.add_argument('--max-lines', type=positive_int)
    parser.add_argument('--max-chars', type=positive_int, help='Maximum characters per line (default 35, except longer words)')
    parser.add_argument('--folder', type=Path, default=Path(__file__).resolve().parent/'download')
    args = parser.parse_args()
    if args.srt is not None:
        chars = args.max_chars or ask_limit('Maximum characters per line', 35)
        lines = args.max_lines or ask_limit('Maximum lines per subtitle', 1)
        print(f'SRT created: {reformat(args.srt.expanduser().resolve(), args.max_words or 14, lines, chars)}')
        return
    engine = 'whisper-sync' if args.engine == 'vosk-sync' else args.engine
    if engine is None:
        print('1. Reformat Vosk\n2. Reformat Whisper\n3. Reformat both\n4. Reformat aligned Whisper SRTs')
        while engine is None:
            engine = {'1':'vosk', '2':'whisper', '3':'both', '4':'whisper-sync'}.get(input('Your choice [1-4]: ').strip())
    groups = {}
    for path in sorted(args.folder.expanduser().glob('*.srt')):
        identity = identify(path)
        if identity:
            found_engine, base = identity
            info = identify_name(path)
            key = (base, info[2] or 0, info[3] or 0)
            groups.setdefault(key, {}).setdefault(found_engine, path)
    choices = [(base, paths) for base, paths in sorted(groups.items())
               if (all(e in paths for e in ('vosk', 'whisper')) if engine == 'both' else engine in paths)]
    if not choices:
        parser.error(f'No recognized {engine} SRT in {args.folder}. Accepted names: vosk-…, whisper-…, whisper-sync-… (legacy vosk-sync-… also accepted). Both sources are required for "both".')
    for i, (base, paths) in enumerate(choices, 1):
        names = [paths[name].name for name in (('vosk', 'whisper') if engine == 'both' else (engine,))]
        print(f'{i}. {" + ".join(names)}')
    selected = choose_files(choices, 'File numbers (e.g. 1,3,4): ')
    chars = args.max_chars or ask_limit('Maximum characters per line', 35)
    lines = args.max_lines or ask_limit('Maximum lines per subtitle', 1)
    for _, paths in selected:
        for name in (('vosk', 'whisper') if engine == 'both' else (engine,)):
            print(f'SRT created: {reformat(paths[name], args.max_words or 14, lines, chars)}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, EOFError) as error:
        sys.exit(f'Error: {error}')
    except KeyboardInterrupt:
        sys.exit('\nReformatting cancelled.')
