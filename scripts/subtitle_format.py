"""Découpage partagé des sous-titres, sans dépendance externe."""
import argparse
import textwrap
import re


def identify_name(path):
    """Retourne modèle, titre, caractères, lignes ; accepte les anciens noms."""
    match = re.match(r'^(vosk\s*-\s*sync|whisper\s*-\s*sync|vosk|whisper)\s*-\s*(.+)$', path.stem, re.I)
    if match:
        label = re.sub(r'\s+', '', match[1]).casefold()
        engine = 'whisper-sync' if label.endswith('-sync') else label
        base = match[2].strip()
        settings = re.match(r'^c(\d+)-l(\d+)-(?:v\d+-)?(.+)$', base, re.I)
        if settings:
            return engine, settings[3], int(settings[1]), int(settings[2])
        return engine, base, None, None
    for suffix, engine in (('.whisper.sync', 'whisper-sync'), ('.whisper-aligned', 'whisper-sync'),
                           ('.whisper', 'whisper'), ('.vosk', 'vosk')):
        if path.stem.casefold().endswith(suffix):
            return engine, path.stem[:-len(suffix)], None, None
    return None


def subtitle_path(folder, engine, base, chars=35, lines=1, version=1):
    suffix = '' if version == 1 else f'v{version}-'
    return folder / f'{engine}-c{chars}-l{lines}-{suffix}{base}.srt'


def positive_int(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError('Use a positive integer')
    if number <= 0:
        raise argparse.ArgumentTypeError('Use a positive integer')
    return number


def text_blocks(text, max_words=14, max_lines=1, max_chars=35):
    if max_words <= 0 or max_lines <= 0 or max_chars <= 0:
        raise ValueError('Limits must be positive')
    blocks, current = [], []
    for word in text.split():
        candidate = current + [word]
        lines = textwrap.wrap(' '.join(candidate), width=max_chars, break_long_words=False, break_on_hyphens=False)
        if current and (len(candidate) > max_words or len(lines) > max_lines):
            blocks.append('\n'.join(textwrap.wrap(' '.join(current), width=max_chars, break_long_words=False, break_on_hyphens=False)))
            current = [word]
        else:
            current = candidate
    if current:
        blocks.append('\n'.join(textwrap.wrap(' '.join(current), width=max_chars, break_long_words=False, break_on_hyphens=False)))
    return blocks


def choose_files(items, prompt, allow_path=False):
    """Choisir plusieurs entrées, sans doublons, avant tout traitement."""
    from pathlib import Path
    while True:
        answer = input(prompt).strip()
        if allow_path and answer and not re.fullmatch(r'[\d,\s]+', answer):
            return [Path(answer.strip("\"'" )).expanduser()]
        parts = [part.strip() for part in answer.split(',')]
        if all(re.fullmatch(r'[0-9]+', part) and len(part) <= 9
               and 1 <= int(part) <= len(items) for part in parts):
            return [items[index - 1] for index in dict.fromkeys(map(int, parts))]
        print(f'Choose numbers from 1 to {len(items)}, separated by commas (e.g. 1,3,4).')
