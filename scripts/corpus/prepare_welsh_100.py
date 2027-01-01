#!/usr/bin/env python3
"""Prepare Welsh references: legacy 100 total, or --per-theme N across 13 themes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import zipfile

from common_voice import load_common_voice, rank_audios

# Conservative lexical proposals, not a linguistic or CEFR assessment.
RULES = {
    'rencontres': r'helo|bore da|nos da|diolch|croeso|sut wyt|sut ydych|cyfarfod',
    'maison-quotidien': r'tŷ|gartref|cartref|ystafell|gegin|cegin|gwely|drws|ffenestr',
    'famille-relations': r'mam|dad|tad|nain|taid|teulu|chwaer|brawd|plant|ffrind',
    'alimentation-achats': r'bwyd|bara|llaeth|coffi|te|bwyta|siop|prynu|cinio',
    'deplacements': r'bws|trên|car|tacsi|teithio|orsaf|gorsaf|beic',
    'travail-etudes': r'weithio|swydd|ysgol|dysgu|athro|athrawes|myfyriwr|prifysgol',
    'sante-bien-etre': r'iechyd|ysbyty|meddyg|nyrs|sâl|salwch|boen|cysgu',
    'nature-meteo': r'glaw|bwrw|tywydd|haul|heulog|goed|coed|môr|afon|mynydd',
    'loisirs-sport': r'rygbi|[pb]êl|nofio|chwaraeon|gampfa|tenis|hoci|criced|golff|beicio|pysgota|cerdded|rhedeg',
    'culture-fetes': r'cerddoriaeth|canu|cân|theatr|sinema|nadolig|eisteddfod|gyngerdd|cyngerdd|pen-blwydd',
    'histoire-patrimoine': r'hanes|castell|gastell|brenin|brenhines|amgueddfa|treftadaeth|eglwys|ganrif',
    'demarches-services': r'cyngor|llyfrgell|heddlu|swyddfa|post|banc|tocyn|pasbort',
    'numerique-technologies': r'cyfrifiadur|ffôn|wefan|rhyngrwyd|ebost|e-bost|technoleg|digidol|fideo|sgrin',
}


def prepare(dataset, output, per_theme=None, preserve=None):
    index = load_common_voice(dataset)
    with (dataset / 'clip_durations.tsv').open(encoding='utf-8', newline='') as handle:
        durations = {r['clip']: int(float(r['duration[ms]'])) for r in csv.DictReader(handle, delimiter='\t')}
    candidates = []
    for text, audios in index.items():
        if not 3 <= len(text.split()) <= 16 or len(text) > 140 or text.count(',') > 2 or re.search(r'cocên|llwgrwobrwyo|setiau|hanes wedi ymledu|ei hanes,|Eglwys Crist|pêl-fas pêl-droed', text, re.I):
            continue
        eligible = [a for a in audios if a['locale'] == 'cy' and a['audio_exists']
                    and a['up_votes'] >= 2 and a['down_votes'] == 0
                    and 500 <= durations.get(a['audio_filename'], 0) <= 20000]
        if eligible:
            best = rank_audios(eligible)[0]
            candidates.append((text, best))
    candidates.sort(key=lambda item: (-item[1]['up_votes'], len(item[0].split()), item[0].casefold()))
    pinned = json.loads(preserve.read_text()) if preserve else []
    pinned_themes = {r['text'].casefold(): r['theme'] for r in pinned}
    selected = []
    seen = set()
    groups = {theme: [(text, a) for text, a in candidates
                       if (text.casefold() not in pinned_themes or pinned_themes[text.casefold()] == theme)
                       and re.search(r'(?<!\w)(?:' + pattern + r')(?!\w)', text, re.I)]
              for theme, pattern in RULES.items()}
    order = sorted(RULES, key=lambda theme: len(groups[theme])) if per_theme else list(RULES)
    for theme in order:
        count = per_theme if per_theme else (8 if list(RULES).index(theme) < 9 else 7)
        matches = [(text, a) for text, a in groups[theme] if text.casefold() not in seen]
        # Preserve already imported references, even when expanding another theme.
        matches.sort(key=lambda item: (item[0].casefold() not in pinned_themes,
                                      -item[1]['up_votes'], len(item[0].split()), item[0].casefold()))
        if len(matches) < count:
            raise ValueError(f'Insufficient candidates for {theme}: {len(matches)} / {count}')
        for text, a in matches[:count]:
            seen.add(text.casefold())
            path = dataset / 'clips' / a['audio_filename']
            selected.append(dict(text=text, theme=theme, filename=a['audio_filename'],
                                 up_votes=a['up_votes'], down_votes=a['down_votes'],
                                 duration_ms=durations[a['audio_filename']],
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                 sentence_id=a['source_id'], locale='cy', source='common-voice',
                                 license='CC0-1.0', accent=a['accents'],
                                 theme_status='proposition_lexicale_a_relire',
                                 translation_fr=None, level=None))
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = json.dumps(selected, ensure_ascii=False, indent=2) + '\n'
    output.with_suffix('.json').write_text(manifest, encoding='utf-8')
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_STORED) as archive:
        archive.writestr('manifest.json', manifest)
        for row in selected:
            archive.write(dataset / 'clips' / row['filename'], 'audios/' + row['filename'])
    return selected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=Path(__file__).resolve().parents[3] / 'datasets/cy')
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[3] / 'datasets/exports/common_voice_cy_100.zip')
    parser.add_argument('--per-theme', type=int, default=None)
    parser.add_argument('--preserve', type=Path, help='Previously imported JSON manifest')
    args = parser.parse_args()
    if args.per_theme is not None and args.per_theme < 1:
        parser.error('--per-theme must be positive')
    rows = prepare(args.dataset, args.output, args.per_theme, args.preserve)
    from collections import Counter
    print(dict(Counter(row['theme'] for row in rows)))
    print(args.output)
