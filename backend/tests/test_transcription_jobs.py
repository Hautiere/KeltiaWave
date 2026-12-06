import json
import time

import pytest
from app.transcribe import jobs


@pytest.fixture(autouse=True)
def isolate_jobs(tmp_path, monkeypatch):
    monkeypatch.setenv('TRANSCRIPTION_JOBS_PATH', str(tmp_path / 'jobs'))
    monkeypatch.setattr(jobs, 'whisper_available', lambda lang: True)


def test_job_completes_and_can_be_read_again(client, monkeypatch):
    async def transcribe(filename, path, ext, *, lang):
        assert jobs.Path(path).read_bytes() == b'audio'
        return {'filename': filename, 'text': 'test', 'segments': []}
    monkeypatch.setattr(jobs, 'transcribe_whisper_path', transcribe)
    response = client.post('/api/transcribe/jobs?lang=br', files={'audio_file': ('test.wav', b'audio')})
    assert response.status_code == 202
    job_id = response.json()['job_id']
    for _ in range(20):
        state = client.get('/api/transcribe/jobs/' + job_id).json()
        if state['status'] == 'completed':
            break
        time.sleep(.01)
    assert state['result']['text'] == 'test'
    assert not (jobs.root() / job_id / 'input').exists()
    assert client.get('/api/transcribe/jobs/' + job_id).json() == state


def test_job_failure_is_reported_without_internal_details(client, monkeypatch):
    async def fail(*args, **kwargs):
        raise RuntimeError('private internal path')
    monkeypatch.setattr(jobs, 'transcribe_whisper_path', fail)
    job_id = client.post('/api/transcribe/jobs?lang=cy', files={'audio_file': ('test.wav', b'audio')}).json()['job_id']
    for _ in range(20):
        state = client.get('/api/transcribe/jobs/' + job_id).json()
        if state['status'] == 'failed':
            break
        time.sleep(.01)
    assert state == {'status': 'failed', 'error': 'Whisper transcription failed.'}


def test_missing_invalid_and_interrupted_jobs(client):
    assert client.get('/api/transcribe/jobs/not-a-uuid').status_code == 422
    key = 'a' * 32
    assert client.get('/api/transcribe/jobs/' + key).status_code == 404
    folder = jobs.root() / key
    folder.mkdir(parents=True)
    jobs.write_state(folder, {'status': 'processing'})
    assert client.get('/api/transcribe/jobs/' + key).json()['status'] == 'failed'


def test_invalid_upload_is_removed(client):
    response = client.post('/api/transcribe/jobs?lang=br', files={'audio_file': ('test.exe', b'audio')})
    assert response.status_code == 415
    assert list(jobs.root().iterdir()) == []
