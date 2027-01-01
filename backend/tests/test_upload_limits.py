import pytest
from app import core


@pytest.fixture(autouse=True)
def isolated_limits(tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_LIMIT_SETTINGS_PATH", str(tmp_path / "limits.json"))
    monkeypatch.setenv("MAX_FILE_SIZE_MB", "2048")


def test_read_and_persistent_update(client, auth_headers):
    assert client.get('/api/upload-limits').json()['max_file_size_mb'] == 2048
    response = client.put('/api/upload-limits', headers=auth_headers['admin'], json={'max_file_size_mb': 512})
    assert response.status_code == 200
    assert client.get('/api/upload-limits').json()['max_file_size_mb'] == 512
    assert core._upload_max_bytes() == (512, 512 * 1024 * 1024)
    assert 'admin_token' not in response.json()


def test_update_requires_admin(client, auth_headers):
    body = {'max_file_size_mb': 512}
    assert client.put('/api/upload-limits', json=body).status_code == 401
    assert client.put('/api/upload-limits', headers=auth_headers['learner'], json=body).status_code == 403
    assert core.get_config()['max_file_size_mb'] == 2048


def test_deployment_ceiling(client, auth_headers, monkeypatch):
    headers = auth_headers['admin']
    assert client.put('/api/upload-limits', headers=headers, json={'max_file_size_mb': 1024}).status_code == 200
    monkeypatch.setenv('MAX_FILE_SIZE_MB', '200')
    assert core.get_config()['max_file_size_mb'] == 200
    assert client.put('/api/upload-limits', headers=headers, json={'max_file_size_mb': 201}).status_code == 422


@pytest.mark.parametrize('value', [0, -1, 2049, 1.5, '200', True, None])
def test_invalid_limits(client, auth_headers, value):
    assert client.put('/api/upload-limits', headers=auth_headers['admin'], json={'max_file_size_mb': value}).status_code == 422
