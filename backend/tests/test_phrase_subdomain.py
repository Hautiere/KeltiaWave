def test_phrase_subdomain_is_optional_and_editable(client, auth_headers):
    payload = {"texte": "Demat deoc'h", "theme": "rencontres", "niveau": "A1", "langue": "br"}
    created = client.post("/api/phrases/", headers=auth_headers["admin"], json=payload)
    assert created.status_code == 201
    phrase_id = created.json()["id"]
    assert created.json()["subdomain"] is None

    updated = client.patch(
        f"/api/phrases/{phrase_id}",
        headers=auth_headers["admin"],
        json={"subdomain": "saluer-et-prendre-conge"},
    )
    assert updated.status_code == 200
    assert updated.json()["subdomain"] == "saluer-et-prendre-conge"
    assert client.get(f"/api/phrases/{phrase_id}").json()["subdomain"] == "saluer-et-prendre-conge"


def test_welsh_phrase_keeps_editable_breton_translation(client, auth_headers):
    created = client.post('/api/phrases/', headers=auth_headers['admin'], json={
        'texte': 'Mae hi’n bwrw glaw.', 'langue': 'cy',
        'theme': 'nature-meteo', 'niveau': 'A1',
        'traduction_br': 'Glav a ra.', 'traduction_fr': 'Il pleut.',
    })
    assert created.status_code == 201
    phrase_id = created.json()['id']
    assert created.json()['traduction_br'] == 'Glav a ra.'
    updated = client.patch(f'/api/phrases/{phrase_id}', headers=auth_headers['admin'],
                           json={'traduction_br': 'Ober a ra glav.'})
    assert updated.status_code == 200
    assert updated.json()['traduction_fr'] == 'Il pleut.'
    assert client.get(f'/api/phrases/{phrase_id}').json()['traduction_br'] == 'Ober a ra glav.'
