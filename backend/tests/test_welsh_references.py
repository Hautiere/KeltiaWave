from types import SimpleNamespace

import pytest
from app.models import Audio, Phrase
from app.models.audio import AudioStatus
from scripts.import_welsh_references import plan


def test_welsh_plan_does_not_match_breton_and_preserves_existing(db_session):
    br = Phrase(texte='Helo', langue='br', theme='rencontres', source='common-voice')
    cy = Phrase(texte='Bore da', langue='cy', theme='rencontres', source='common-voice')
    db_session.add_all([br, cy])
    db_session.flush()
    import hashlib
    digest = hashlib.sha256(b'audio').hexdigest()
    audio = Audio(phrase_id=cy.id, filename='existing.mp3', origin='dataset',
                  phrase_source='common-voice', status=AudioStatus.approved)
    db_session.add(audio)
    db_session.flush()
    store = SimpleNamespace(read=lambda name: b'audio')
    rows = [{'text': t, 'theme': 'rencontres', 'sha256': digest} for t in ('Helo', 'Bore da')]
    result = plan(db_session, store, rows)
    assert result[0][1:] == (None, None)
    assert result[1][1:] == (cy, audio)
    audio.status = AudioStatus.rejected
    db_session.flush()
    with pytest.raises(ValueError, match='rejeté'):
        plan(db_session, store, rows)


def test_welsh_plan_refuses_editorial_conflict(db_session):
    db_session.add(Phrase(texte='Helo', langue='cy', theme='travail-etudes', source='common-voice'))
    db_session.flush()
    with pytest.raises(ValueError, match='autre thème'):
        plan(db_session, None, [{'text': 'Helo', 'theme': 'rencontres'}])


@pytest.mark.parametrize('count', [100, 1300])
def test_package_import_is_idempotent_and_checks_audio_before_writing(db_session, tmp_path, monkeypatch, count):
    import hashlib
    import json
    import zipfile
    from scripts import import_welsh_references as importer
    data = b'audio'
    rows = [dict(text=f'Welsh fixture {i}', theme=sorted(importer.THEMES)[i % 13],
                 filename=f'common_voice_cy_{i}.mp3', locale='cy', source='common-voice',
                 license='CC0-1.0', up_votes=3, down_votes=0, duration_ms=2000,
                 sha256=hashlib.sha256(data).hexdigest(), accent='') for i in range(count)]
    archive_path = tmp_path / 'package.zip'
    def package():
        with zipfile.ZipFile(archive_path, 'w') as archive:
            archive.writestr('manifest.json', json.dumps(rows))
            for row in rows:
                archive.writestr('audios/' + row['filename'], data)
    package()
    stored = {}
    def save(path, name, mime):
        stored[name] = path.read_bytes()
        return name
    monkeypatch.setattr(importer, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr(importer.TransferStorage, 'configured', lambda: SimpleNamespace(read=lambda name: stored[name]))
    monkeypatch.setattr(importer, 'save_audio_file_path', save)
    assert importer.run(archive_path, expected_count=count)['phrases_a_creer'] == count
    assert db_session.query(Phrase).count() == 0
    importer.run(archive_path, apply=True, expected_count=count)
    assert db_session.query(Phrase).filter(Phrase.langue == 'cy').count() == count
    assert db_session.query(Audio).filter(Audio.status == AudioStatus.approved).count() == count
    assert importer.run(archive_path, apply=True, expected_count=count)['audios_a_creer'] == 0
    assert len(stored) == count
    rows[0]['sha256'] = '0' * 64
    package()
    with pytest.raises(ValueError, match='Empreinte'):
        importer.run(archive_path, apply=True, expected_count=count)
    assert db_session.query(Audio).count() == count
