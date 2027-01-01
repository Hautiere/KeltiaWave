from app.models.user import User


def test_public_registration_is_paused_without_creating_a_user(client, db_session):
    before = db_session.query(User).count()
    response = client.post('/api/auth/register', json={
        'email': 'paused-registration@example.com',
        'password': 'TemporaryTestPassword123!',
        'display_name': 'Test registration',
        'breton_level': 'A1',
    })
    assert response.status_code == 403
    assert 'construction' in response.json()['detail']
    assert 'https://keltiawave.com/feedback.html' in response.json()['detail']
    assert db_session.query(User).count() == before
