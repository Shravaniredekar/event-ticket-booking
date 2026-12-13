from src.models.user import User


def test_register_user_success(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "member@example.com", "password": "StrongPassword123!"},
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["user"]["email"] == "member@example.com"
    assert data["user"]["role"] == "user"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]
    assert isinstance(data.get("access_token"), str) and len(data["access_token"]) > 0


def test_register_duplicate_email_rejected(client):
    payload = {"email": "dupe@example.com", "password": "StrongPassword123!"}
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/auth/register", json=payload)
    assert second.status_code in (400, 409)
    body = second.get_json()
    assert body and ("error" in body or "message" in body)

    with client.application.app_context():
        assert User.query.filter_by(email="dupe@example.com").count() == 1


def test_register_input_validation(client):
    invalid_cases = [
        {},
        {"email": "", "password": "StrongPassword123!"},
        {"email": "not-an-email", "password": "StrongPassword123!"},
        {"email": "valid@example.com", "password": ""},
        {"email": "valid@example.com", "password": "123"},
    ]
    for bad_payload in invalid_cases:
        resp = client.post("/api/auth/register", json=bad_payload)
        assert resp.status_code == 400
        body = resp.get_json()
        assert body and ("error" in body or "message" in body)


def test_register_ignores_client_supplied_role(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "sneaky@example.com",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["user"]["role"] == "user"

    with client.application.app_context():
        user = User.query.filter_by(email="sneaky@example.com").first()
        assert user is not None
        assert user.role == "user"


def test_login_success_returns_jwt(client):
    client.post(
        "/api/auth/register",
        json={"email": "loginuser@example.com", "password": "StrongPassword123!"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "loginuser@example.com", "password": "StrongPassword123!"},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data.get("access_token"), str) and len(data["access_token"]) > 0
    assert data["user"]["email"] == "loginuser@example.com"


def test_login_failure_rejects_bad_credentials(client):
    client.post(
        "/api/auth/register",
        json={"email": "realuser@example.com", "password": "StrongPassword123!"},
    )

    bad_pw = client.post(
        "/api/auth/login",
        json={"email": "realuser@example.com", "password": "WrongPassword!"},
    )
    assert bad_pw.status_code == 401

    unknown_user = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "StrongPassword123!"},
    )
    assert unknown_user.status_code == 401


def test_protected_endpoints_require_jwt_token(client):
    protected_requests = [
        ("POST", "/api/events", {"event_code": "EVT-1", "name": "Show"}),
        ("GET", "/api/events", None),
        ("GET", "/api/events/search?name=Show", None),
        ("PUT", "/api/events/1", {"name": "Updated"}),
        ("DELETE", "/api/events/1", None),
        ("POST", "/api/events/1/add-seats", {"seats": 10}),
        ("POST", "/api/events/1/book", {"tickets": 1}),
        ("GET", "/api/bookings/me", None),
        ("POST", "/api/bookings/1/cancel", None),
    ]

    for method, url, payload in protected_requests:
        if method == "GET":
            resp = client.get(url)
        elif method == "POST":
            resp = client.post(url, json=payload)
        elif method == "PUT":
            resp = client.put(url, json=payload)
        elif method == "DELETE":
            resp = client.delete(url)
        assert resp.status_code == 401, f"Expected 401 for {method} {url}, got {resp.status_code}"
