import pytest


def test_registration_and_login(client, account):
    user = client.post("/users", json=account)
    assert user.status_code == 200
    assert set(user.json()) == {"id", "username", "email"}
    assert user.json()["username"] == account["username"]
    assert user.json()["email"] == account["email"]

    login = client.post("/login", data=account)
    assert login.status_code == 200
    assert login.json()["id"] == user.json()["id"]
    assert login.json()["token_type"] == "bearer"
    assert login.json()["access_token"]


def test_wrong_password(client, account):
    assert client.post("/users", json=account).status_code == 200
    response = client.post("/login", data={**account, "password": "incorrect"})
    assert response.status_code == 401


def test_subjects_require_login(client):
    assert client.get("/student/1/subjects").status_code == 401


def test_otp_request(client, account):
    import app
    from src.auth import otp

    email = account["email"]
    response = client.post("/request-otp", json={"email": email})
    assert response.status_code == 200
    app.send_otp_email.assert_called_once()
    recipient, code = app.send_otp_email.call_args.args
    assert recipient == email
    otp.redis_client.set.assert_awaited_once_with(f"otp:{email}", ex=300, value=code)


@pytest.mark.parametrize("submitted, status", [("123456", 200), ("654321", 400)])
def test_otp_verification(client, account, submitted, status):
    from src.auth import otp

    email = account["email"]
    otp.redis_client.get.return_value = "123456"
    response = client.post("/verify-otp", json={"email": email, "otp": submitted})
    assert response.status_code == status
    otp.redis_client.get.assert_awaited_once_with(f"otp:{email}")
    if status == 200:
        otp.redis_client.delete.assert_awaited_once_with(f"otp:{email}")
    else:
        otp.redis_client.delete.assert_not_awaited()
