import ast
import json
from pathlib import Path
import re
import unicodedata

import pytest

from sqlalchemy import update

from app.models import Audio, Phrase
from scripts import enrich_welsh_references as enrichment


def package(tmp_path, rows=None):
    rows = rows or [dict(text='Ble mae’r ysbyty?', theme='sante-bien-etre',
                        subdomain='medecin-et-pharmacie', traduction_fr='Où est l’hôpital ?',
                        traduction_en='Where is the hospital?')]
    path = tmp_path / 'enrichment.json'
    path.write_text(json.dumps(dict(schema_version=1, language='cy', source='common-voice',
                                   items=rows)))
    return path


def test_fill_missing_values_is_dry_run_atomic_and_idempotent(db_session, tmp_path, monkeypatch):
    cy = Phrase(texte='Ble mae’r ysbyty?', langue='cy', theme='sante-bien-etre', source='common-voice')
    br = Phrase(texte='Pelec’h emañ an ospital?', langue='br', theme='sante-bien-etre')
    db_session.add_all([cy, br])
    db_session.commit()
    cy_id, br_id = cy.id, br.id
    monkeypatch.setattr(enrichment, 'SessionLocal', lambda: db_session)
    path = package(tmp_path)
    report = enrichment.run(path, expected_count=1)
    assert report['subdomain'] == report['traduction_fr'] == report['traduction_en'] == 1
    assert db_session.get(Phrase, cy_id).traduction_fr is None
    snapshot = tmp_path / 'before.json'
    enrichment.run(path, expected_count=1, apply=True, snapshot=snapshot)
    saved = db_session.get(Phrase, cy_id)
    assert saved.subdomain == 'medecin-et-pharmacie'
    assert saved.traduction_en == 'Where is the hospital?'
    assert db_session.get(Phrase, br_id).traduction_fr is None
    assert json.loads(snapshot.read_text())['changes'][0]['before']['traduction_fr'] is None
    assert enrichment.run(path, expected_count=1)['changed_phrases'] == 0


def test_conflicting_editorial_value_refuses_whole_plan(db_session):
    db_session.add(Phrase(texte='Ble mae’r ysbyty?', langue='cy', theme='sante-bien-etre',
                          source='common-voice', traduction_fr='Version déjà relue'))
    db_session.flush()
    rows = [dict(text='Ble mae’r ysbyty?', theme='sante-bien-etre',
                 traduction_fr='Où est l’hôpital ?', traduction_en='Where is the hospital?')]
    with pytest.raises(ValueError, match='already has another value'):
        enrichment.plan(db_session, rows)


def test_wrong_category_duplicate_or_missing_translation_is_rejected(tmp_path):
    row = dict(text='Ble mae’r ysbyty?', theme='sante-bien-etre', subdomain='train-et-gare',
               traduction_fr='Où est l’hôpital ?', traduction_en='Where is the hospital?')
    with pytest.raises(ValueError, match='does not belong'):
        enrichment.read_package(package(tmp_path, [row]), 1)
    row['subdomain'] = None
    with pytest.raises(ValueError, match='Duplicate'):
        enrichment.read_package(package(tmp_path, [row, row]), 2)
    row['traduction_en'] = ''
    with pytest.raises(ValueError, match='traduction_en'):
        enrichment.read_package(package(tmp_path, [row]), 1)


def test_apply_requires_new_snapshot_before_writing(db_session, tmp_path, monkeypatch):
    db_session.add(Phrase(texte='Ble mae’r ysbyty?', langue='cy', theme='sante-bien-etre', source='common-voice'))
    db_session.commit()
    monkeypatch.setattr(enrichment, 'SessionLocal', lambda: db_session)
    snapshot = tmp_path / 'before.json'
    snapshot.write_text('preserve this backup')
    with pytest.raises(FileExistsError):
        enrichment.run(package(tmp_path), expected_count=1, apply=True, snapshot=snapshot)
    assert snapshot.read_text() == 'preserve this backup'
    assert db_session.query(Phrase).one().traduction_fr is None


def test_theme_correction_updates_only_matching_audio_domains(db_session, tmp_path, monkeypatch):
    phrase = Phrase(texte='Wedi canu Calon Lân heno.', langue='cy',
                    theme='sante-bien-etre', source='common-voice')
    db_session.add(phrase)
    db_session.flush()
    audio = Audio(phrase_id=phrase.id, filename='keep-this.mp3', domain='sante-bien-etre')
    custom = Audio(phrase_id=phrase.id, filename='also-keep.mp3', domain='custom-domain')
    db_session.add_all([audio, custom])
    db_session.commit()
    phrase_id, audio_id, custom_id = phrase.id, audio.id, custom.id
    monkeypatch.setattr(enrichment, 'SessionLocal', lambda: db_session)
    rows = [dict(text=phrase.texte, original_theme='sante-bien-etre', theme='culture-fetes',
                 subdomain='musique-et-arts', traduction_fr='Chanté Calon Lân ce soir.',
                 traduction_en='Sang Calon Lân tonight.')]
    path = package(tmp_path, rows)
    report = enrichment.run(path, expected_count=1, apply=True, snapshot=tmp_path / 'before.json')
    assert report['theme'] == report['audio_domains'] == 1
    assert db_session.get(Phrase, phrase_id).theme == 'culture-fetes'
    assert db_session.get(Audio, audio_id).domain == 'culture-fetes'
    assert db_session.get(Audio, audio_id).filename == 'keep-this.mp3'
    assert db_session.get(Audio, custom_id).domain == 'custom-domain'
    assert enrichment.run(path, expected_count=1)['changed_phrases'] == 0


def test_concurrent_editorial_change_is_preserved(db_session, tmp_path, monkeypatch):
    phrase = Phrase(texte='Ble mae’r ysbyty?', langue='cy', theme='sante-bien-etre', source='common-voice')
    db_session.add(phrase)
    db_session.commit()
    phrase_id = phrase.id
    original_plan = enrichment.plan
    def concurrent_plan(db, rows):
        changes = original_plan(db, rows)
        db.execute(update(Phrase).where(Phrase.id == phrase_id).values(traduction_fr='Human review'))
        db.commit()
        return changes
    monkeypatch.setattr(enrichment, 'plan', concurrent_plan)
    monkeypatch.setattr(enrichment, 'SessionLocal', lambda: db_session)
    with pytest.raises(ValueError, match='changed during enrichment'):
        enrichment.run(package(tmp_path), expected_count=1, apply=True, snapshot=tmp_path / 'before.json')
    phrase = db_session.get(Phrase, phrase_id)
    assert phrase.traduction_fr == 'Human review'
    assert phrase.traduction_en is None
    assert phrase.subdomain is None


def test_import_taxonomy_matches_frontend_filter_keys():
    path = Path(__file__).resolve().parents[2] / 'apps/corpus/src/app/core/subdomains.ts'
    literal = re.search(r'const labels:.*?= (\{.*?\n\});', path.read_text(), re.S)[1]
    literal = re.sub(r'(?m)^  ([A-Za-z][\w-]*):', r'  "\1":', literal)
    labels = ast.literal_eval(literal)
    def slug(value):
        value = ''.join(c for c in unicodedata.normalize('NFD', value.lower())
                        if unicodedata.category(c) != 'Mn').replace('&', 'et')
        return re.sub(r'[^a-z0-9]+', '-', value).strip('-')
    expected = {theme: [slug(label) for label in values] for theme, values in labels.items()}
    expected['histoire-patrimoine'].append('langue-galloise')
    assert json.loads(enrichment.TAXONOMY_PATH.read_text()) == expected


def test_breton_enrichment_preserves_french_and_refuses_existing_breton(db_session, tmp_path, monkeypatch):
    row = dict(text='Ble mae’r ysbyty?', theme='sante-bien-etre',
               traduction_fr='Où est l’hôpital ?', traduction_en='Where is the hospital?',
               traduction_br="Pelec'h emañ an ospital?")
    phrase = Phrase(texte=row['text'], langue='cy', source='common-voice', theme=row['theme'],
                    traduction_fr=row['traduction_fr'], traduction_en=row['traduction_en'])
    db_session.add(phrase)
    db_session.commit()
    phrase_id = phrase.id
    monkeypatch.setattr(enrichment, 'SessionLocal', lambda: db_session)
    path = package(tmp_path, [row])
    assert enrichment.run(path, expected_count=1)['traduction_br'] == 1
    report = enrichment.run(path, expected_count=1, apply=True, snapshot=tmp_path / 'br-before.json')
    assert report['traduction_fr'] == report['traduction_en'] == report['theme'] == 0
    assert report['traduction_br'] == 1
    assert db_session.get(Phrase, phrase_id).traduction_br == row['traduction_br']
    assert enrichment.run(path, expected_count=1)['changed_phrases'] == 0
    row['traduction_br'] = 'Different translation'
    with pytest.raises(ValueError, match='traduction_br already'):
        enrichment.run(package(tmp_path, [row]), expected_count=1)
