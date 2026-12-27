def test_topic_lifecycle(client, student, subject, sessions):
    from src.models import SyllabusTopic

    created = client.post(f"/student/{student}/subjects", json=subject)
    assert created.status_code == 200
    subject_id = created.json()["subject"]["id"]
    collection = f"/subjects/{subject_id}/topics"
    topic = {
        "topic_name": "Fractions",
        "priority_level": "high",
        "estimated_hours": 2,
        "is_completed": False,
    }
    response = client.post(collection, json=topic)
    assert response.status_code == 201
    assert response.json() == topic
    assert client.get(collection).json() == [topic]

    # TopicCreate omits the ID, so look it up in the test database.
    with sessions() as db:
        topic_id = db.query(SyllabusTopic.id).filter_by(subject_id=subject_id).one()[0]
    url = f"{collection}/{topic_id}"
    assert client.get(url).json() == topic
    assert client.put(url, json={"is_completed": True}).status_code == 200
    assert client.get(url).json() == {**topic, "is_completed": True}

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.get(collection).json() == []
