"""Import a verified Welsh Common Voice reference package (dry run by default)."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import tempfile
from uuid import uuid4
import zipfile

from app.db import SessionLocal
from app.library_storage import TransferStorage
from app.models import Audio, Phrase
from app.models.audio import AudioStatus
from app.storage import delete_audio_file, save_audio_file_path

THEMES = {'rencontres', 'maison-quotidien', 'famille-relations', 'alimentation-achats',
          'deplacements', 'travail-etudes', 'sante-bien-etre', 'nature-meteo',
          'loisirs-sport', 'culture-fetes', 'histoire-patrimoine', 'demarches-services',
          'numerique-technologies'}
COMMENT = ('Approbation en lot demandée par le propriétaire ; sélection Common Voice cy '
           'par votes positifs sans vote négatif ; écoute et contrôle linguistique non effectués.')


def load_package(path, expected_count=100):
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        if len(set(names)) != len(names) or len(names) != expected_count + 1 or sum(i.file_size for i in infos) > 256 * 1024 * 1024:
            raise ValueError('Archive invalide ou trop volumineuse')
        if any(i.file_size > 10 * 1024 * 1024 for i in infos):
            raise ValueError('Fichier trop volumineux')
        rows = json.loads(archive.read('manifest.json'))
        if len(rows) != expected_count:
            raise ValueError(f'{expected_count} phrases attendues')
        seen = set()
        seen_files = set()
        for row in rows:
            name = row['filename']
            text = row['text'].strip()
            if (not text or text.casefold() in seen or name in seen_files
                or row['locale'] != 'cy' or row['theme'] not in THEMES
                or row['source'] != 'common-voice' or row['license'] != 'CC0-1.0'
                or not re.fullmatch(r'common_voice_cy_[0-9]+\.mp3', name)
                or row['up_votes'] < 2 or row['down_votes'] != 0
                or not 500 <= row['duration_ms'] <= 20000):
                raise ValueError('Métadonnées invalides')
            data = archive.read('audios/' + name)
            if not data or hashlib.sha256(data).hexdigest() != row['sha256']:
                raise ValueError('Empreinte audio incorrecte')
            seen.add(text.casefold())
            seen_files.add(name)
            row['data'] = data
        if {r['theme'] for r in rows} != THEMES or set(names) != {'manifest.json'} | {'audios/' + n for n in seen_files}:
            raise ValueError('Thèmes ou fichiers inattendus')
        if expected_count % len(THEMES) == 0 and set(Counter(r['theme'] for r in rows).values()) != {expected_count // len(THEMES)}:
            raise ValueError('Répartition inégale entre les thèmes')
        return rows


def plan(db, store, rows):
    phrases = db.query(Phrase).filter(Phrase.langue == 'cy').all()
    result = []
    for row in rows:
        matches = [p for p in phrases if p.texte.strip().casefold() == row['text'].strip().casefold()]
        if len(matches) > 1:
            raise ValueError('Phrases ambiguës')
        phrase = matches[0] if matches else None
        if phrase and (phrase.theme != row['theme'] or phrase.source != 'common-voice'):
            raise ValueError('Phrase existante avec un autre thème ou une autre source')
        audio = None
        if phrase:
            candidates = db.query(Audio).filter(Audio.phrase_id == phrase.id, Audio.origin == 'dataset',
                                                Audio.phrase_source == 'common-voice').all()
            for candidate in candidates:
                if hashlib.sha256(store.read(candidate.filename)).hexdigest() == row['sha256']:
                    if candidate.status == AudioStatus.rejected:
                        raise ValueError('Audio déjà rejeté : import interrompu')
                    audio = candidate
                    break
        result.append((row, phrase, audio))
    return result


def run(path, *, apply=False, expected_count=100):
    rows = load_package(path, expected_count)
    store = TransferStorage.configured()
    with SessionLocal() as db:
        planned = plan(db, store, rows)
        report = {'phrases_a_creer': sum(p is None for _, p, _ in planned),
                  'audios_a_creer': sum(a is None for _, _, a in planned), 'phrases': len(rows)}
        if not apply:
            return report
        uploaded = []
        try:
            with tempfile.TemporaryDirectory(prefix='welsh-import-') as tmp:
                for row, phrase, audio in planned:
                    if phrase is None:
                        phrase = Phrase(texte=row['text'], theme=row['theme'], langue='cy',
                                        source='common-voice')
                        db.add(phrase)
                        db.flush()
                    if audio is None:
                        path = Path(tmp) / row['filename']
                        path.write_bytes(row['data'])
                        ref = save_audio_file_path(path, f'common-voice-cy-{uuid4().hex}.mp3', 'audio/mpeg')
                        uploaded.append(ref)
                        db.add(Audio(phrase_id=phrase.id, filename=ref, origin='dataset',
                                     status=AudioStatus.approved, phrase_source='common-voice',
                                     domain=phrase.theme, speaker_accent=row['accent'] or None,
                                     validation_comment=COMMENT))
                    elif audio.status == AudioStatus.pending:
                        audio.status = AudioStatus.approved
                        audio.validation_comment = COMMENT
            db.commit()
        except BaseException:
            db.rollback()
            for ref in uploaded:
                try:
                    delete_audio_file(ref)
                except Exception:
                    pass
            raise
        return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--expected-count', type=int, default=100)
    args = parser.parse_args()
    print(run(args.archive, apply=args.apply, expected_count=args.expected_count))
