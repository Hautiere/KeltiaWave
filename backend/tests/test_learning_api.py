import hashlib
import pytest


LESSON_PAYLOAD = {
    "title": "An amzer-vremañ",
    "level": "A2",
    "domain": "Keleier",
    "description": "Kompren ur berrvideo.",
    "segments": [
        {
            "position": 0,
            "start_ms": 1000,
            "end_ms": 4000,
            "text": "Mont a ran da Kemper.",
            "translation": "Je vais à Quimper.",
            "blanks": [{
                "position": 14,
                "answer": "Kemper",
                "accepted_variants": ["Quimper"],
                "accept_mutations": True,
            }],
        }
    ],
    "vocabulary": [
        {"position": 0, "term": "mont", "translation": "aller", "note": "Verbe verbal"}
    ],
    "grammar": [
        {
            "position": 0,
            "title": "Mont a ran da",
            "explanation": "Construction exprimant un déplacement.",
            "example": "Mont a ran da Gemper.",
            "translation": "Je vais à Quimper.",
        }
    ],
}


# Pilot layout supplied by the requester; these are test data, not verified references.
PILOT_COVER = {
    "title_en": "The peat bog", "title_fr": "La tourbière", "source_type": "podcast",
    "publisher": "ICI Breizh Izel", "programme": "Keleier", "publication_date": "2026-12-22",
    "publication_time": "06:30", "author": "Test author", "reporter": "Test reporter",
    "contributors": "Test contributor", "copyright_holder": "Internal test holder",
    "rights_status": "unverified", "extract_start_seconds": 10.5, "extract_end_seconds": 45,
}


def test_pilot_cover_roundtrip_privacy_and_publication(client, auth_headers):
    response = client.post('/api/learning/lessons', headers=auth_headers['admin'],
                           json={**LESSON_PAYLOAD, 'title': 'An taouareg', 'level': 'B2', 'cover_metadata': PILOT_COVER})
    assert response.status_code == 201, response.text
    lesson = response.json()
    lesson_id = lesson['id']
    assert lesson['cover_metadata']['intro_duration_seconds'] == 5
    assert lesson['cover_metadata']['intro_enabled'] is True
    assert lesson['cover_metadata']['publication_time'] == '06:30:00'
    upload_response = client.post(f'/api/learning/lessons/{lesson_id}/videos', headers=auth_headers['admin'],
                                  files={'file': ('pilot.mp3', b'ID3\x04\x00\x00\x00\x00\x00\x00fake-pilot-audio', 'audio/mpeg')})
    assert upload_response.status_code == 201, upload_response.text
    uploaded = upload_response.json()
    client.patch(f"/api/learning/videos/{uploaded['id']}", headers=auth_headers['admin'],
                 json={'source_url': 'https://example.test/verified-by-admin', 'source_link_label': 'Original source'})
    blocked = client.post(f'/api/learning/lessons/{lesson_id}/publish', headers=auth_headers['admin'])
    assert blocked.status_code == 409
    assert 'rights' in blocked.json()['detail']
    updated = client.put(f'/api/learning/lessons/{lesson_id}', headers=auth_headers['admin'],
                         json={'cover_metadata': {**PILOT_COVER, 'rights_status': 'cleared'}})
    assert updated.status_code == 200
    assert updated.json()['segments'] == lesson['segments']
    assert client.post(f'/api/learning/lessons/{lesson_id}/publish', headers=auth_headers['admin']).status_code == 200
    for public in (client.get(f'/api/learning/lessons/{lesson_id}').json(),
                   client.get('/api/learning/lessons').json()[0],
                   client.get(f'/api/learning/lessons/{lesson_id}', headers=auth_headers['learner']).json()):
        assert public['cover_metadata']['publisher'] == 'ICI Breizh Izel'
        assert 'rights_status' not in public['cover_metadata']
        assert 'copyright_holder' not in public['cover_metadata']
        assert 'Internal test holder' not in str(public)
    admin = client.get(f'/api/learning/lessons/{lesson_id}', headers=auth_headers['admin']).json()
    assert admin['cover_metadata']['rights_status'] == 'cleared'
    assert admin['cover_metadata']['copyright_holder'] == 'Internal test holder'
    changed = client.put(f'/api/learning/lessons/{lesson_id}', headers=auth_headers['admin'], json={'title': 'An taouareg'})
    assert changed.json()['cover_metadata'] == admin['cover_metadata']


@pytest.mark.parametrize('metadata', [
    {'extract_start_seconds': 10, 'extract_end_seconds': 5},
    {'intro_duration_seconds': -1}, {'intro_duration_seconds': 301},
    {'publication_date': 'not-a-date'}, {'publication_time': '25:30'},
    {'source_type': 'unknown'}, {'rights_status': 'assumed'},
])
def test_invalid_cover_metadata_is_rejected(client, auth_headers, metadata):
    response = client.post('/api/learning/lessons', headers=auth_headers['admin'],
                           json={**LESSON_PAYLOAD, 'cover_metadata': metadata})
    assert response.status_code == 422


def test_legacy_cover_stays_optional(client, auth_headers):
    lesson = client.post('/api/learning/lessons', headers=auth_headers['admin'], json=LESSON_PAYLOAD).json()
    assert lesson['cover_metadata'] is None
    updated = client.put(f"/api/learning/lessons/{lesson['id']}", headers=auth_headers['admin'],
                         json={'cover_metadata': {'intro_enabled': False, 'intro_duration_seconds': 0}})
    assert updated.json()['cover_metadata']['intro_enabled'] is False
    cleared = client.put(f"/api/learning/lessons/{lesson['id']}", headers=auth_headers['admin'],
                         json={'cover_metadata': None})
    assert cleared.json()['cover_metadata'] is None


def test_lesson_writes_require_an_admin(client, auth_headers):
    response = client.post("/api/learning/lessons", json=LESSON_PAYLOAD)
    assert response.status_code == 401

    response = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["learner"],
    )
    assert response.status_code == 403


def test_draft_is_only_visible_to_admin(client, auth_headers):
    created = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    )
    assert created.status_code == 201
    lesson = created.json()
    assert lesson["status"] == "draft"
    assert lesson["segments"][0]["blanks"][0]["answer"] == "Kemper"
    assert lesson["segments"][0]["blanks"][0]["accepted_variants"] == ["Quimper"]
    assert lesson["segments"][0]["blanks"][0]["accept_mutations"] is True
    assert lesson["vocabulary"][0]["term"] == "mont"
    assert lesson["grammar"][0]["title"] == "Mont a ran da"

    assert client.get("/api/learning/lessons").json() == []
    assert client.get(f"/api/learning/lessons/{lesson['id']}").status_code == 404

    response = client.get(
        "/api/learning/lessons?include_unpublished=true",
        headers=auth_headers["admin"],
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [lesson["id"]]


def test_video_metadata_storage_and_publication(client, auth_headers):
    lesson = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    ).json()
    video_bytes = b"\x00\x00\x00\x18ftypisomfake-mp4-content-for-storage-test"
    thumbnail_bytes = b"\x89PNG\r\n\x1a\nthumbnail-content-for-storage-test"

    thumbnail = client.post(
        f"/api/learning/lessons/{lesson['id']}/thumbnail",
        headers=auth_headers["admin"],
        files={"file": ("cover.png", thumbnail_bytes, "image/png")},
    )
    assert thumbnail.status_code == 200, thumbnail.text
    assert thumbnail.json()["thumbnail_url"] == f"/api/learning/lessons/{lesson['id']}/thumbnail"
    assert client.get(thumbnail.json()["thumbnail_url"]).status_code == 404

    uploaded = client.post(
        f"/api/learning/lessons/{lesson['id']}/videos",
        headers=auth_headers["admin"],
        data={"duration_seconds": "42", "position": "1"},
        files={"file": ("lesson.mp4", video_bytes, "video/mp4")},
    )
    assert uploaded.status_code == 201, uploaded.text
    video = uploaded.json()
    assert video["original_filename"] == "lesson.mp4"
    assert video["content_type"] == "video/mp4"
    assert video["size_bytes"] == len(video_bytes)
    assert video["checksum_sha256"] == hashlib.sha256(video_bytes).hexdigest()
    assert video["duration_seconds"] == 42
    assert video["position"] == 1

    updated = client.patch(
        f"/api/learning/videos/{video['id']}",
        headers=auth_headers["admin"],
        json={"duration_seconds": 43, "position": 2, "source_url": "https://example.test/original-video"},
    )
    assert updated.status_code == 200
    assert updated.json()["duration_seconds"] == 43
    assert updated.json()["position"] == 2
    assert updated.json()["source_url"] == "https://example.test/original-video"

    hidden_media = client.get(f"/api/learning/videos/{video['id']}/file")
    assert hidden_media.status_code == 404

    published = client.post(
        f"/api/learning/lessons/{lesson['id']}/publish",
        headers=auth_headers["admin"],
    )
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["published_at"] is not None

    catalog = client.get("/api/learning/lessons")
    assert catalog.status_code == 200
    assert catalog.json()[0]["videos"][0]["checksum_sha256"] == video["checksum_sha256"]

    media = client.get(f"/api/learning/videos/{video['id']}/file")
    assert media.status_code == 200
    assert media.content == video_bytes
    public_thumbnail = client.get(f"/api/learning/lessons/{lesson['id']}/thumbnail")
    assert public_thumbnail.status_code == 200
    assert public_thumbnail.content == thumbnail_bytes


def test_publication_requires_a_video(client, auth_headers):
    lesson = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    ).json()

    response = client.post(
        f"/api/learning/lessons/{lesson['id']}/publish",
        headers=auth_headers["admin"],
    )
    assert response.status_code == 409


def test_video_type_is_validated(client, auth_headers):
    lesson = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    ).json()

    response = client.post(
        f"/api/learning/lessons/{lesson['id']}/videos",
        headers=auth_headers["admin"],
        files={"file": ("notes.txt", b"not a video", "text/plain")},
    )
    assert response.status_code == 415

    invalid_thumbnail = client.post(
        f"/api/learning/lessons/{lesson['id']}/thumbnail",
        headers=auth_headers["admin"],
        files={"file": ("cover.png", b"not an image", "image/png")},
    )
    assert invalid_thumbnail.status_code == 415


def test_mp3_can_be_used_as_lesson_media(client, auth_headers):
    lesson = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    ).json()
    mp3_bytes = b"ID3\x04\x00\x00\x00\x00\x00\x00fake-mp3-content"
    uploaded = client.post(
        f"/api/learning/lessons/{lesson['id']}/videos",
        headers=auth_headers["admin"],
        data={"duration_seconds": "75"},
        files={"file": ("lesson.mp3", mp3_bytes, "audio/mpeg")},
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["content_type"] == "audio/mpeg"
    assert uploaded.json()["duration_seconds"] == 75

    published = client.post(
        f"/api/learning/lessons/{lesson['id']}/publish",
        headers=auth_headers["admin"],
    )
    assert published.status_code == 200
    media = client.get(f"/api/learning/videos/{uploaded.json()['id']}/file")
    assert media.status_code == 200
    assert media.content == mp3_bytes
    partial = client.get(
        f"/api/learning/videos/{uploaded.json()['id']}/file",
        headers={"Range": "bytes=3-9"},
    )
    assert partial.status_code == 206
    assert partial.content == mp3_bytes[3:10]
    assert partial.headers["accept-ranges"] == "bytes"


def test_upload_can_replace_the_existing_lesson_media(client, auth_headers):
    lesson = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    ).json()
    first = client.post(
        f"/api/learning/lessons/{lesson['id']}/videos",
        headers=auth_headers["admin"],
        files={"file": ("original.mp3", b"ID3-original", "audio/mpeg")},
    )
    replacement = client.post(
        f"/api/learning/lessons/{lesson['id']}/videos",
        headers=auth_headers["admin"],
        data={"replace_existing": "true"},
        files={"file": ("replacement.mp3", b"ID3-replacement", "audio/mpeg")},
    )
    assert replacement.status_code == 201, replacement.text
    assert client.get(f"/api/learning/videos/{first.json()['id']}/file", headers=auth_headers["admin"]).status_code == 404
    media = client.get(f"/api/learning/videos/{replacement.json()['id']}/file", headers=auth_headers["admin"])
    assert media.status_code == 200
    assert media.content == b"ID3-replacement"

    lessons = client.get("/api/learning/lessons?include_unpublished=true", headers=auth_headers["admin"]).json()
    saved = next(item for item in lessons if item["id"] == lesson["id"])
    assert [video["original_filename"] for video in saved["videos"]] == ["replacement.mp3"]


def test_nested_lesson_content_can_be_replaced(client, auth_headers):
    lesson = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    ).json()

    response = client.put(
        f"/api/learning/lessons/{lesson['id']}",
        headers=auth_headers["admin"],
        json={
            "segments": [
                {
                    "position": 0,
                    "start_ms": 5000,
                    "end_ms": 8000,
                    "text": "Brav eo an amzer.",
                    "translation": "Il fait beau.",
                    "blanks": [{"position": 11, "answer": "amzer"}],
                }
            ],
            "vocabulary": [],
            "grammar": [],
        },
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    assert len(updated["segments"]) == 1
    assert updated["segments"][0]["text"] == "Brav eo an amzer."
    assert updated["segments"][0]["blanks"][0]["answer"] == "amzer"
    assert updated["vocabulary"] == []
    assert updated["grammar"] == []


def test_segment_contract_rejects_invalid_timestamps(client, auth_headers):
    payload = {**LESSON_PAYLOAD, "segments": [{**LESSON_PAYLOAD["segments"][0], "end_ms": 500}]}
    response = client.post(
        "/api/learning/lessons",
        json=payload,
        headers=auth_headers["admin"],
    )
    assert response.status_code == 422


def test_progress_is_optional_and_synced_for_authenticated_learner(client, auth_headers):
    lesson = client.post(
        "/api/learning/lessons",
        json=LESSON_PAYLOAD,
        headers=auth_headers["admin"],
    ).json()
    video_bytes = b"\x00\x00\x00\x18ftypisomprogress-test"
    client.post(
        f"/api/learning/lessons/{lesson['id']}/videos",
        headers=auth_headers["admin"],
        files={"file": ("lesson.mp4", video_bytes, "video/mp4")},
    )
    client.post(f"/api/learning/lessons/{lesson['id']}/publish", headers=auth_headers["admin"])

    assert client.get("/api/learning/progress").status_code == 401
    started = client.put(
        f"/api/learning/lessons/{lesson['id']}/progress",
        headers=auth_headers["learner"],
        json={"status": "started", "score": 0, "total_questions": 1},
    )
    assert started.status_code == 200
    assert started.json()["status"] == "started"
    completed = client.put(
        f"/api/learning/lessons/{lesson['id']}/progress",
        headers=auth_headers["learner"],
        json={"status": "completed", "score": 1, "total_questions": 1},
    )
    assert completed.status_code == 200
    assert completed.json()["best_score"] == 1
    assert completed.json()["attempts"] == 1
    progress = client.get("/api/learning/progress", headers=auth_headers["learner"])
    assert progress.status_code == 200
    assert progress.json()[0]["lesson_id"] == lesson["id"]


def test_cover_update_preserves_catalog_content_media_and_progress(client, auth_headers):
    admin = auth_headers['admin']
    lessons = []
    for title in ('Existing lesson', 'Other lesson'):
        created = client.post('/api/learning/lessons', headers=admin,
                              json={**LESSON_PAYLOAD, 'title': title})
        assert created.status_code == 201
        lesson_id = created.json()['id']
        media = client.post(f'/api/learning/lessons/{lesson_id}/videos', headers=admin,
                            files={'file': ('lesson.mp3', b'ID3-preservation-test', 'audio/mpeg')})
        assert media.status_code == 201
        assert client.post(f'/api/learning/lessons/{lesson_id}/publish', headers=admin).status_code == 200
        lessons.append(client.get(f'/api/learning/lessons/{lesson_id}', headers=admin).json())
    target, other = lessons
    progress = client.put(f"/api/learning/lessons/{target['id']}/progress",
                          headers=auth_headers['learner'],
                          json={'status': 'completed', 'score': 1, 'total_questions': 1})
    assert progress.status_code == 200
    before_progress = client.get('/api/learning/progress', headers=auth_headers['learner']).json()
    changed = client.put(f"/api/learning/lessons/{target['id']}", headers=admin,
                         json={'cover_metadata': PILOT_COVER})
    assert changed.status_code == 200
    for key in ('id', 'title', 'status', 'segments', 'vocabulary', 'grammar', 'videos', 'thumbnail_url'):
        assert changed.json()[key] == target[key]
    assert client.get(f"/api/learning/lessons/{other['id']}", headers=admin).json() == other
    assert client.get('/api/learning/progress', headers=auth_headers['learner']).json() == before_progress
    for lesson in lessons:
        video = lesson['videos'][0]
        downloaded = client.get(f"/api/learning/videos/{video['id']}/file")
        assert downloaded.status_code == 200
        assert downloaded.content == b'ID3-preservation-test'
    # Older clients omit the optional field: their updates must retain it.
    legacy_update = client.put(f"/api/learning/lessons/{target['id']}", headers=admin,
                               json={'description': 'Updated description'})
    assert legacy_update.status_code == 200
    assert legacy_update.json()['cover_metadata'] == changed.json()['cover_metadata']


def test_unpublish_preserves_lesson_media_and_progress_and_allows_republishing(client, auth_headers):
    admin = auth_headers['admin']
    created = client.post('/api/learning/lessons', headers=admin, json=LESSON_PAYLOAD)
    assert created.status_code == 201
    lesson_id = created.json()['id']
    audio = b'ID3-preserved-on-unpublish'
    uploaded = client.post(f'/api/learning/lessons/{lesson_id}/videos', headers=admin,
                           files={'file': ('lesson.mp3', audio, 'audio/mpeg')})
    assert uploaded.status_code == 201
    media_id = uploaded.json()['id']
    thumbnail_bytes = b'\x89PNG\r\n\x1a\ncover-unpublish-test'
    thumbnail = client.post(f'/api/learning/lessons/{lesson_id}/thumbnail', headers=admin,
                            files={'file': ('cover.png', thumbnail_bytes, 'image/png')})
    assert thumbnail.status_code == 200
    before = client.post(f'/api/learning/lessons/{lesson_id}/publish', headers=admin).json()
    progress = client.put(f'/api/learning/lessons/{lesson_id}/progress', headers=auth_headers['learner'],
                          json={'status': 'completed', 'score': 1, 'total_questions': 1})
    assert progress.status_code == 200
    before_progress = client.get('/api/learning/progress', headers=auth_headers['learner']).json()
    other = client.post('/api/learning/lessons', headers=admin,
                        json={**LESSON_PAYLOAD, 'title': 'Other draft'}).json()

    unpublished = client.post(f'/api/learning/lessons/{lesson_id}/unpublish', headers=admin)
    assert unpublished.status_code == 200
    assert unpublished.json()['status'] == 'draft'
    assert unpublished.json()['published_at'] is None
    for key in ('id', 'title', 'description', 'cover_metadata', 'segments', 'vocabulary', 'grammar', 'videos', 'thumbnail_url'):
        assert unpublished.json()[key] == before[key]
    assert client.get('/api/learning/lessons').json() == []
    for path in (f'/api/learning/lessons/{lesson_id}', f'/api/learning/videos/{media_id}/file',
                 f'/api/learning/lessons/{lesson_id}/thumbnail'):
        assert client.get(path).status_code == 404
        assert client.get(path, headers=auth_headers['learner']).status_code == 404
        assert client.get(path, headers=admin).status_code == 200
    assert client.get('/api/learning/progress', headers=auth_headers['learner']).json() == before_progress
    assert client.get(f"/api/learning/lessons/{other['id']}", headers=admin).json() == other
    drafts = client.get('/api/learning/lessons?include_unpublished=true', headers=admin).json()
    assert {lesson['id'] for lesson in drafts} == {lesson_id, other['id']}
    assert client.post(f'/api/learning/lessons/{lesson_id}/unpublish', headers=admin).status_code == 200
    republished = client.post(f'/api/learning/lessons/{lesson_id}/publish', headers=admin)
    assert republished.status_code == 200
    assert republished.json()['status'] == 'published'
    assert client.get(f'/api/learning/videos/{media_id}/file').content == audio
    assert client.get(f'/api/learning/lessons/{lesson_id}/thumbnail').content == thumbnail_bytes
    assert client.get('/api/learning/progress', headers=auth_headers['learner']).json() == before_progress


@pytest.mark.parametrize('role, expected', [(None, 401), ('learner', 403)])
def test_unpublish_requires_admin(client, auth_headers, role, expected):
    created = client.post('/api/learning/lessons', headers=auth_headers['admin'], json=LESSON_PAYLOAD).json()
    response = client.post(f"/api/learning/lessons/{created['id']}/unpublish",
                           headers=auth_headers[role] if role else {})
    assert response.status_code == expected


def test_unpublish_missing_lesson_is_not_found(client, auth_headers):
    assert client.post('/api/learning/lessons/99999/unpublish', headers=auth_headers['admin']).status_code == 404


@pytest.mark.parametrize('appearance', [
    {'panel_opacity': 0.19}, {'panel_opacity': 1.01},
    {'panel_scale': 69}, {'panel_scale': 151}, {'panel_scale': 100.5},
])
def test_cover_appearance_rejects_out_of_range_values(client, auth_headers, appearance):
    response = client.post('/api/learning/lessons', headers=auth_headers['admin'],
                           json={**LESSON_PAYLOAD, 'cover_metadata': appearance})
    assert response.status_code == 422


@pytest.mark.parametrize('opacity, scale', [(0.2, 70), (0.65, 120), (1, 150)])
def test_cover_appearance_roundtrip_and_reset_preserve_lesson(client, auth_headers, opacity, scale):
    admin = auth_headers['admin']
    metadata = {'title_fr': 'La tourbière', 'panel_opacity': opacity, 'panel_scale': scale}
    created = client.post('/api/learning/lessons', headers=admin,
                          json={**LESSON_PAYLOAD, 'cover_metadata': metadata})
    assert created.status_code == 201
    lesson = created.json()
    lesson_id = lesson['id']
    uploaded = client.post(f'/api/learning/lessons/{lesson_id}/videos', headers=admin,
                           files={'file': ('appearance.mp3', b'ID3-appearance-test', 'audio/mpeg')})
    assert uploaded.status_code == 201
    assert client.post(f'/api/learning/lessons/{lesson_id}/publish', headers=admin).status_code == 200
    public = client.get(f'/api/learning/lessons/{lesson_id}').json()
    assert public['cover_metadata']['panel_opacity'] == opacity
    assert public['cover_metadata']['panel_scale'] == scale
    unchanged = client.put(f'/api/learning/lessons/{lesson_id}', headers=admin, json={'description': 'Edited'})
    assert unchanged.status_code == 200
    assert unchanged.json()['cover_metadata'] == lesson['cover_metadata']
    reset = client.put(f'/api/learning/lessons/{lesson_id}', headers=admin,
                       json={'cover_metadata': {'title_fr': 'La tourbière'}})
    assert reset.status_code == 200
    assert reset.json()['cover_metadata']['panel_opacity'] is None
    assert reset.json()['cover_metadata']['panel_scale'] is None
    assert reset.json()['cover_metadata']['title_fr'] == 'La tourbière'
    for key in ('segments', 'vocabulary', 'grammar', 'videos'):
        assert reset.json()[key] == public[key]
    assert reset.json()['status'] == 'published'
