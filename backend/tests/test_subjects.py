def test_subject_lifecycle(client, student, subject):
    collection = f"/student/{student}/subjects"
    assert client.get(collection).json() == {"subjects": []}

    created = client.post(collection, json=subject)
    assert created.status_code == 200
    saved = created.json()["subject"]
    assert saved["user_id"] == student
    assert client.get(collection).json()["subjects"] == [saved]

    url = f"{collection}/{saved['id']}"
    assert client.get(url).json()["subject"]["subject_name"] == subject["subject_name"]
    updated = client.put(url, json={**subject, "difficulty": "hard"})
    assert updated.status_code == 200
    assert client.get(url).json()["subject"]["difficulty"] == "hard"

    assert client.delete(url).status_code == 200
    assert client.get(url).status_code == 404
    assert client.get(collection).json() == {"subjects": []}
