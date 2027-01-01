"""Fill missing French/English translations and subdomains in a Welsh reference lot.

Matches exact text and recorded original theme, never replaces audio files.
Explicit theme corrections also update matching audio domains; translations and
existing subdomains are never overwritten.
Dry-run by default; --apply requires a new rollback snapshot.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path

from app.db import SessionLocal
from sqlalchemy import update

from app.models import Audio, Phrase

TAXONOMY_PATH = Path(__file__).resolve().parents[1] / 'app' / 'phrase_subdomains.json'
FIELDS = ('theme', 'subdomain', 'traduction_fr', 'traduction_en', 'traduction_br')


def read_package(path: Path, expected_count: int) -> list[dict]:
    package = json.loads(path.read_text(encoding='utf-8'))
    if (not isinstance(package, dict) or package.get('schema_version') != 1 or package.get('language') != 'cy'
            or package.get('source') != 'common-voice'):
        raise ValueError('Unsupported enrichment package')
    rows = package.get('items')
    if not isinstance(rows, list) or expected_count < 1 or len(rows) != expected_count:
        raise ValueError(f'Expected exactly {expected_count} phrases')
    taxonomy = json.loads(TAXONOMY_PATH.read_text())
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('Invalid phrase item')
        for field in ('text', 'theme', 'traduction_fr', 'traduction_en'):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f'Missing or invalid {field}')
        if 'traduction_br' in row and (not isinstance(row['traduction_br'], str) or not row['traduction_br'].strip()):
            raise ValueError('Missing or invalid traduction_br')
        key = row['text'].strip().casefold()
        if key in seen:
            raise ValueError('Duplicate Welsh text')
        seen.add(key)
        if row['theme'] not in taxonomy:
            raise ValueError('Unknown theme')
        if row.get('original_theme', row['theme']) not in taxonomy:
            raise ValueError('Unknown original theme')
        subdomain = row.get('subdomain')
        if subdomain and subdomain not in taxonomy[row['theme']]:
            raise ValueError('Subdomain does not belong to theme')
        if subdomain is not None and not isinstance(subdomain, str):
            raise ValueError('Invalid subdomain')
    return rows


def plan(db, rows: list[dict]) -> list[dict]:
    by_text = defaultdict(list)
    for phrase in db.query(Phrase).filter(Phrase.langue == 'cy').all():
        by_text[phrase.texte.strip().casefold()].append(phrase)
    changes = []
    for row in rows:
        matches = by_text[row['text'].strip().casefold()]
        if len(matches) != 1:
            raise ValueError('Missing or ambiguous Welsh phrase')
        phrase = matches[0]
        if (phrase.texte != row['text']
                or phrase.theme not in {row['theme'], row.get('original_theme', row['theme'])}
                or phrase.source != 'common-voice'):
            raise ValueError(f'Phrase {phrase.id}: source, text or theme changed')
        before = {field: getattr(phrase, field) for field in FIELDS}
        after = dict(before)
        for field in FIELDS:
            if field == 'theme':
                after[field] = row[field]
                continue
            incoming = (row.get(field) or '').strip()
            existing = (before[field] or '').strip()
            if incoming and existing and incoming != existing:
                raise ValueError(f'Phrase {phrase.id}: {field} already has another value')
            if incoming and not existing:
                after[field] = incoming
        if before != after:
            audio_domains = []
            if before['theme'] != after['theme']:
                audio_domains = [dict(id=audio.id, filename=audio.filename,
                                      before=audio.domain, after=after['theme'])
                                 for audio in db.query(Audio).filter(
                                     Audio.phrase_id == phrase.id, Audio.domain == before['theme']).all()]
            changes.append(dict(id=phrase.id, text=phrase.texte, theme=phrase.theme,
                                before=before, after=after, audio_domains=audio_domains))
    return changes


def run(path: Path, *, expected_count: int, apply: bool = False,
        snapshot: Path | None = None) -> dict:
    if apply and snapshot is None:
        raise ValueError('A new snapshot path is required with apply')
    rows = read_package(path, expected_count)
    with SessionLocal() as db:
        changes = plan(db, rows)
        report = {'matched': len(rows), 'changed_phrases': len(changes),
                  'audio_domains': sum(len(c['audio_domains']) for c in changes),
                  **{field: sum(c['before'][field] != c['after'][field] for c in changes)
                     for field in FIELDS}}
        if not apply:
            return report
        with snapshot.open('x', encoding='utf-8') as handle:
            json.dump({'schema_version': 1, 'source_package': path.name,
                       'changes': changes}, handle, ensure_ascii=False, indent=2)
        try:
            for change in changes:
                result = db.execute(update(Phrase).where(
                    Phrase.id == change['id'], Phrase.texte == change['text'],
                    Phrase.langue == 'cy', Phrase.source == 'common-voice',
                    *(getattr(Phrase, field) == value for field, value in change['before'].items())
                ).values(**change['after']).execution_options(synchronize_session=False))
                if result.rowcount != 1:
                    raise ValueError(f"Phrase {change['id']}: changed during enrichment")
                for audio in change['audio_domains']:
                    result = db.execute(update(Audio).where(
                        Audio.id == audio['id'], Audio.filename == audio['filename'],
                        Audio.domain == audio['before']
                    ).values(domain=audio['after']).execution_options(synchronize_session=False))
                    if result.rowcount != 1:
                        raise ValueError(f"Audio {audio['id']}: changed during enrichment")
            db.commit()
        except BaseException:
            db.rollback()
            raise
        return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--expected-count', type=int, required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--snapshot', type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.package, expected_count=args.expected_count,
                         apply=args.apply, snapshot=args.snapshot)))
