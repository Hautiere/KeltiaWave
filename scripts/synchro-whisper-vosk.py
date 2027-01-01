#!/usr/bin/env python3
"""Align Whisper SRT timings to Vosk without changing the text (Python 3.10+)."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from difflib import SequenceMatcher
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
from subtitle_format import choose_files, positive_int, text_blocks, identify_name, subtitle_path


def normalize(word):
    value = unicodedata.normalize('NFD', word.casefold())
    return ''.join(c for c in value if c.isalnum())


def read_srt(path):
    cues = []
    pattern = r'(\d+):(\d{2}):(\d{2})[,\.](\d{3})'
    for block in re.split(r'\n\s*\n', path.read_text(encoding='utf-8-sig').strip()):
        rows = block.splitlines()
        index = next((i for i, row in enumerate(rows) if '-->' in row), None)
        if index is None:
            raise ValueError(f'Invalid SRT block in {path}')
        times = re.findall(pattern, rows[index])
        if len(times) != 2:
            raise ValueError('Invalid SRT timestamp')
        start, end = [int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000 for h,m,s,ms in times]
        text = '\n'.join(rows[index + 1:]).strip()
        if start < 0 or end <= start or not text or (cues and start < cues[-1]['end'] - .001):
            raise ValueError('SRT must contain valid, ordered, non-overlapping segments')
        cues.append(dict(start=start, end=end, text=text))
    return cues


def tokens(cues):
    result = []
    for cue_index, cue in enumerate(cues):
        words = [normalize(w) for w in cue['text'].split() if normalize(w)]
        for i, word in enumerate(words):
            duration = (cue['end'] - cue['start']) / len(words)
            result.append(dict(word=word, start=cue['start'] + i*duration,
                               end=cue['start'] + (i+1)*duration, cue=cue_index))
    return result


def load_vosk(path):
    if path.suffix.lower() != '.json':
        return tokens(read_srt(path)), 'SRT: word timings estimated within each segment'
    data = json.loads(path.read_text(encoding='utf-8'))
    words = []
    for item in data.get('words', []):
        word = normalize(item.get('word', ''))
        start, end = float(item['start']), float(item['end'])
        if not math.isfinite(start + end) or start < 0 or end <= start:
            raise ValueError('Invalid Vosk timestamp')
        if words and start < words[-1]['start']:
            raise ValueError('Vosk words are out of order')
        if word:
            words.append(dict(word=word, start=start, end=end))
    if not words:
        raise ValueError('Vosk JSON contains no timestamped words')
    return words, 'JSON : horodatages des mots Vosk'


def align(cues, reference, window=30):
    source = tokens(cues)
    grouped = [[] for _ in cues]
    for word in source:
        grouped[word['cue']].append(word)
    times = [w['start'] for w in reference]
    output = [dict(c) for c in cues]
    report = []
    cursor = 0
    # Recherche locale : pas de matrice quadratique à l'échelle de l'émission.
    for ci, cue in enumerate(cues):
        words = grouped[ci]
        lo = max(cursor, bisect_left(times, max(0, cue['start'] - window)))
        hi = bisect_left(times, cue['end'] + window)
        candidates = reference[lo:hi]
        matcher = SequenceMatcher(None, [w['word'] for w in words],
                                  [w['word'] for w in candidates], autojunk=False)
        anchors = {}
        for block in matcher.get_matching_blocks():
            # Une paire consécutive est plus sûre qu'un mot courant isolé.
            if block.size >= 2:
                for k in range(block.size):
                    anchors[block.a+k] = block.b+k
        # Variantes proches, seulement entre deux ancrages exacts consécutifs.
        exact = sorted(anchors)
        for left, right in zip(exact, exact[1:]):
            if right == left+2 and anchors[right] == anchors[left]+2:
                i, j = left+1, anchors[left]+1
                a, b = words[i]['word'], candidates[j]['word']
                if min(len(a), len(b)) >= 4 and SequenceMatcher(None, a, b).ratio() >= .85:
                    anchors[i] = j
        coverage = len(anchors)/len(words) if words else 0
        reason = 'correspondance insuffisante'
        if len(anchors) >= 2 and coverage >= .5:
            first, last = min(anchors), max(anchors)
            start = candidates[anchors[first]]['start'] - (words[first]['start'] - cue['start'])
            end = candidates[anchors[last]]['end'] + (cue['end'] - words[last]['end'])
            # Ne pas étendre le recalage sur une longue portion sans ancrage.
            consistent = all(abs((candidates[anchors[b]]['start'] - candidates[anchors[a]]['start'])
                                 - (words[b]['start'] - words[a]['start'])) <= 5
                             for a,b in zip(sorted(anchors), sorted(anchors)[1:]))
            if (consistent and words[first]['start']-cue['start'] <= 2
                    and cue['end']-words[last]['end'] <= 2
                    and end > max(0, start) and abs(start-cue['start']) <= window
                    and abs(end-cue['end']) <= window):
                output[ci].update(start=max(0, start), end=end)
                cursor = lo + anchors[last] + 1
                reason = 'recalé'
            else:
                reason = 'ancrages trop éloignés ou incohérents'
        report.append(dict(segment=ci+1, original_start=cue['start'], coverage=round(coverage, 3), status=reason))
    # Les conflits gardent les temps originaux, au lieu de tronquer des paroles.
    changed = True
    while changed:
        changed = False
        for i in range(1, len(output)):
            if output[i]['start'] < output[i-1]['end'] - .001:
                for j in (i-1, i):
                    if output[j] != cues[j]:
                        output[j] = dict(cues[j])
                        report[j]['status'] = 'temps originaux : conflit entre segments'
                        changed = True
    return output, report


def write_srt(cues):
    def stamp(seconds):
        s, ms = divmod(round(seconds*1000), 1000)
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    return '\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}"
                          for i,c in enumerate(cues, 1)) + '\n'


def result_paths(prefix, max_chars=35, max_lines=1):
    base = Path(prefix)
    number = 1
    while True:
        output = subtitle_path(base.parent, 'whisper-sync', base.name, max_chars, max_lines, number)
        report = output.with_suffix('.report.json')
        if not output.exists() and not report.exists():
            return output, report
        number += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('whisper', nargs='?', type=Path, help='Whisper SRT; interactive selection when omitted')
    parser.add_argument('--vosk', type=Path, help='Vosk JSON containing words, or Vosk SRT')
    parser.add_argument('--window', type=float, default=30, help='Maximum alignment search offset in seconds (30)')
    parser.add_argument('--max-words', type=positive_int, help='Reformat: maximum words per subtitle (14 if only --max-lines is set)')
    parser.add_argument('--max-lines', type=positive_int, help='Reformat: maximum lines per subtitle (default 1)')
    parser.add_argument('--max-chars', type=positive_int, help='Maximum characters per line (default 35)')
    args = parser.parse_args()
    if not math.isfinite(args.window) or args.window <= 0:
        parser.error('--window must be positive and finite')
    whisper = args.whisper
    if whisper is None:
        folder = Path(__file__).resolve().parent/'download'
        files = sorted(p for p in folder.glob('*.srt') if identify_name(p) and identify_name(p)[0] == 'whisper')
        for i,path in enumerate(files, 1):
            print(f'{i}. {path.name}')
        whispers = choose_files(files, 'Numbers (e.g. 1,3,4) or Whisper SRT path: ', allow_path=True)
    else:
        whispers = [whisper]
    for whisper in whispers:
        synchronize_file(args, parser, whisper)


def synchronize_file(args, parser, whisper):
    whisper = whisper.expanduser().resolve()
    info = identify_name(whisper)
    if not info or info[0] != 'whisper':
        parser.error('Choose a Whisper SRT file')
    _, title, source_chars, source_lines = info
    max_chars = args.max_chars or source_chars or 35
    max_lines = args.max_lines or source_lines or 1
    candidates = []
    for path in whisper.parent.iterdir():
        reference_info = identify_name(path)
        if path.suffix in ('.json', '.srt') and reference_info and reference_info[:2] == ('vosk', title):
            same = reference_info[2:] == info[2:]
            candidates.append((not same, path.suffix != '.json', str(path), path))
    candidates.sort()
    if args.vosk:
        vosk = args.vosk.expanduser().resolve()
    elif candidates:
        vosk = candidates[0][3]
    else:
        parser.error('No matching Vosk file with the same title; specify --vosk')
    output, report_path = result_paths(str(whisper.with_name(title)), max_chars, max_lines)
    cues = read_srt(whisper)
    reference, precision = load_vosk(vosk)
    print(precision, flush=True)
    aligned, report = align(cues, reference, args.window)
    formatted = []
    for cue in aligned:
        blocks = text_blocks(cue['text'], args.max_words or 14, max_lines, max_chars)
        weights = [len(block.split()) for block in blocks]
        total, elapsed = sum(weights), 0
        for block, weight in zip(blocks, weights):
            start = cue['start'] + (cue['end']-cue['start'])*elapsed/total
            elapsed += weight
            end = cue['start'] + (cue['end']-cue['start'])*elapsed/total
            if round(end*1000) <= round(start*1000):
                raise ValueError('Segment too short for this formatting')
            formatted.append(dict(start=start, end=end, text=block))
    aligned = formatted
    content = write_srt(aligned)
    with output.open('x', encoding='utf-8') as stream:
        stream.write(content)
    with report_path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(reference=str(vosk), precision=precision, segments=report),
                               ensure_ascii=False, indent=2)+'\n')
    count = sum(row['status'] == 'recalé' for row in report)
    print(f'{count}/{len(cues)} segments aligned; other timings preserved.\nSRT : {output}\nReport: {report_path}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, EOFError) as error:
        sys.exit(f'Error: {error}')
