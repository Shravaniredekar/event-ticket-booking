from datetime import datetime, timedelta, timezone
from flask_jwt_extended import create_access_token
from src.extensions import db
from src.models.booking import Booking
from src.models.event import Event
from src.models.user import User


def _make_token(app, user_id: int, role: str) -> str:
    with app.app_context():
        return create_access_token(identity=str(user_id), additional_claims={"role": role})


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_user(app, email: str, role: str = "user") -> User:
    with app.app_context():
        user = User(email=email, password_hash="hashed-password", role=role)
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        return user


def _future_iso(days: int = 5) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.isoformat()


def _past_iso(days: int = 5) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days)
    return dt.isoformat()


def test_create_admin_cli_command(app):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=["create-admin", "--email", "admin@example.com", "--password", "AdminPass123!"]
    )
    assert result.exit_code == 0, result.output

    with app.app_context():
        admin = User.query.filter_by(email="admin@example.com").first()
        assert admin is not None
        assert admin.role == "admin"
        assert admin.password_hash != "AdminPass123!"


def test_admin_can_create_event_and_non_admin_is_forbidden(app, client):
    admin = _create_user(app, "admin1@example.com", role="admin")
    member = _create_user(app, "member1@example.com", role="user")

    admin_headers = _auth_headers(_make_token(app, admin.id, "admin"))
    member_headers = _auth_headers(_make_token(app, member.id, "user"))

    payload = {
        "event_code": "LIVE-101",
        "name": "Kolhapur Rock Night",
        "venue": "Shahu Stadium",
        "category": "concert",
        "starts_at": _future_iso(10),
        "ticket_price_paise": 50000,
        "seats_available": 120,
    }

    forbidden = client.post("/api/events", json=payload, headers=member_headers)
    assert forbidden.status_code == 403

    created = client.post("/api/events", json=payload, headers=admin_headers)
    assert created.status_code == 201
    body = created.get_json()
    assert body["id"] is not None
    assert body["event_code"] == "LIVE-101"
    assert body["name"] == "Kolhapur Rock Night"
    assert body["venue"] == "Shahu Stadium"
    assert body["category"] == "concert"
    assert body["ticket_price_paise"] == 50000
    assert body["seats_available"] == 120


def test_duplicate_event_code_rejected_on_create_and_update(app, client):
    admin = _create_user(app, "admin2@example.com", role="admin")
    headers = _auth_headers(_make_token(app, admin.id, "admin"))

    first = client.post(
        "/api/events",
        json={
            "event_code": "DUP-01",
            "name": "First Event",
            "venue": "Hall A",
            "category": "conference",
            "starts_at": _future_iso(3),
            "ticket_price_paise": 25000,
            "seats_available": 50,
        },
        headers=headers,
    )
    assert first.status_code == 201
    first_id = first.get_json()["id"]

    duplicate_create = client.post(
        "/api/events",
        json={
            "event_code": "DUP-01",
            "name": "Conflicting Event",
            "venue": "Hall B",
            "category": "conference",
            "starts_at": _future_iso(4),
            "ticket_price_paise": 30000,
            "seats_available": 40,
        },
        headers=headers,
    )
    assert duplicate_create.status_code in (400, 409)
    assert "error" in duplicate_create.get_json()

    second = client.post(
        "/api/events",
        json={
            "event_code": "DUP-02",
            "name": "Second Event",
            "venue": "Hall C",
            "category": "sports",
            "starts_at": _future_iso(6),
            "ticket_price_paise": 15000,
            "seats_available": 80,
        },
        headers=headers,
    )
    assert second.status_code == 201
    second_id = second.get_json()["id"]

    # Updating second event to use first event's code must fail
    duplicate_update = client.put(
        f"/api/events/{second_id}",
        json={"event_code": "DUP-01"},
        headers=headers,
    )
    assert duplicate_update.status_code in (400, 409)
    assert "error" in duplicate_update.get_json()

    # Updating an event with its own existing event_code must succeed
    same_code_update = client.put(
        f"/api/events/{first_id}",
        json={"event_code": "DUP-01", "name": "First Event Updated"},
        headers=headers,
    )
    assert same_code_update.status_code == 200
    assert same_code_update.get_json()["name"] == "First Event Updated"


def test_event_field_validation_on_create_and_update(app, client):
    admin = _create_user(app, "admin3@example.com", role="admin")
    headers = _auth_headers(_make_token(app, admin.id, "admin"))

    invalid_create_payloads = [
        {},
        {
            "event_code": "",
            "name": "Bad Code",
            "venue": "Venue",
            "category": "concert",
            "starts_at": _future_iso(2),
            "ticket_price_paise": 1000,
            "seats_available": 10,
        },
        {
            "event_code": "VAL-1",
            "name": "Negative Price",
            "venue": "Venue",
            "category": "concert",
            "starts_at": _future_iso(2),
            "ticket_price_paise": -100,
            "seats_available": 10,
        },
        {
            "event_code": "VAL-2",
            "name": "Negative Seats",
            "venue": "Venue",
            "category": "concert",
            "starts_at": _future_iso(2),
            "ticket_price_paise": 1000,
            "seats_available": -5,
        },
        {
            "event_code": "VAL-3",
            "name": "Bad Date",
            "venue": "Venue",
            "category": "concert",
            "starts_at": "not-a-date",
            "ticket_price_paise": 1000,
            "seats_available": 10,
        },
    ]

    for payload in invalid_create_payloads:
        resp = client.post("/api/events", json=payload, headers=headers)
        assert resp.status_code == 400
        assert "error" in resp.get_json()

    created = client.post(
        "/api/events",
        json={
            "event_code": "VAL-OK",
            "name": "Valid Event",
            "venue": "Main Hall",
            "category": "theatre",
            "starts_at": _future_iso(5),
            "ticket_price_paise": 20000,
            "seats_available": 30,
        },
        headers=headers,
    )
    assert created.status_code == 201
    event_id = created.get_json()["id"]

    invalid_update_payloads = [
        {"ticket_price_paise": -50},
        {"seats_available": -1},
        {"starts_at": "invalid-timestamp"},
        {"name": ""},
    ]
    for bad_update in invalid_update_payloads:
        resp = client.put(f"/api/events/{event_id}", json=bad_update, headers=headers)
        assert resp.status_code == 400
        assert "error" in resp.get_json()


def test_list_upcoming_events_excludes_past_events(app, client):
    user = _create_user(app, "viewer@example.com", role="user")
    headers = _auth_headers(_make_token(app, user.id, "user"))

    with app.app_context():
        past_event = Event(
            event_code="PAST-1",
            name="Old Play",
            venue="Keshavrao Bhosale Natyagruha",
            category="theatre",
            starts_at=datetime.now(timezone.utc) - timedelta(days=2),
            ticket_price_paise=15000,
            seats_available=20,
        )
        upcoming_event = Event(
            event_code="UP-1",
            name="Future Symphony",
            venue="Keshavrao Bhosale Natyagruha",
            category="concert",
            starts_at=datetime.now(timezone.utc) + timedelta(days=4),
            ticket_price_paise=40000,
            seats_available=100,
        )
        db.session.add_all([past_event, upcoming_event])
        db.session.commit()

    resp = client.get("/api/events", headers=headers)
    assert resp.status_code == 200
    events = resp.get_json()
    codes = [e["event_code"] for e in events]
    assert "UP-1" in codes
    assert "PAST-1" not in codes


def test_search_and_filter_events(app, client):
    user = _create_user(app, "searcher@example.com", role="user")
    headers = _auth_headers(_make_token(app, user.id, "user"))
    now = datetime.now(timezone.utc)

    with app.app_context():
        e1 = Event(
            event_code="SRCH-1",
            name="Deccan Tech Summit",
            venue="Pune Convention Center",
            category="conference",
            starts_at=now + timedelta(days=2),
            ticket_price_paise=100000,
            seats_available=200,
        )
        e2 = Event(
            event_code="SRCH-2",
            name="Deccan Indie Fest",
            venue="Rankala Grounds",
            category="concert",
            starts_at=now + timedelta(days=7),
            ticket_price_paise=35000,
            seats_available=150,
        )
        e3 = Event(
            event_code="SRCH-3",
            name="City Football Derby",
            venue="Shahu Stadium",
            category="sports",
            starts_at=now + timedelta(days=14),
            ticket_price_paise=20000,
            seats_available=500,
        )
        db.session.add_all([e1, e2, e3])
        db.session.commit()

    by_name = client.get("/api/events/search?name=Deccan", headers=headers)
    assert by_name.status_code == 200
    assert {e["event_code"] for e in by_name.get_json()} == {"SRCH-1", "SRCH-2"}

    by_cat_venue = client.get(
        "/api/events/search?category=concert&venue=Rankala", headers=headers
    )
    assert by_cat_venue.status_code == 200
    assert [e["event_code"] for e in by_cat_venue.get_json()] == ["SRCH-2"]

    by_price = client.get(
        "/api/events/search?min_price_paise=20000&max_price_paise=40000",
        headers=headers,
    )
    assert by_price.status_code == 200
    assert {e["event_code"] for e in by_price.get_json()} == {"SRCH-2", "SRCH-3"}

    date_from = (now + timedelta(days=5)).isoformat()
    date_to = (now + timedelta(days=10)).isoformat()
    by_date = client.get(
        "/api/events/search", query_string={"date_from": date_from, "date_to": date_to},
        headers=headers,
    )
    assert by_date.status_code == 200
    assert [e["event_code"] for e in by_date.get_json()] == ["SRCH-2"]


def test_update_and_delete_event_including_booking_guard(app, client):
    admin = _create_user(app, "admin4@example.com", role="admin")
    member = _create_user(app, "member2@example.com", role="user")
    admin_headers = _auth_headers(_make_token(app, admin.id, "admin"))
    member_headers = _auth_headers(_make_token(app, member.id, "user"))

    with app.app_context():
        ev_booked = Event(
            event_code="DEL-BOOKED",
            name="Booked Show",
            venue="Auditorium",
            category="theatre",
            starts_at=datetime.now(timezone.utc) + timedelta(days=3),
            ticket_price_paise=30000,
            seats_available=25,
        )
        ev_free = Event(
            event_code="DEL-FREE",
            name="Unbooked Show",
            venue="Auditorium",
            category="theatre",
            starts_at=datetime.now(timezone.utc) + timedelta(days=4),
            ticket_price_paise=25000,
            seats_available=40,
        )
        db.session.add_all([ev_booked, ev_free])
        db.session.commit()
        booked_id = ev_booked.id
        free_id = ev_free.id

        booking = Booking(
            user_id=member.id,
            event_id=booked_id,
            tickets=2,
            total_price_paise=60000,
            booked_at=datetime.now(timezone.utc),
            status="confirmed",
        )
        db.session.add(booking)
        db.session.commit()

    # Non-admin cannot update or delete
    assert client.put(f"/api/events/{free_id}", json={"name": "Nope"}, headers=member_headers).status_code == 403
    assert client.delete(f"/api/events/{free_id}", headers=member_headers).status_code == 403

    # Admin can update
    upd = client.put(
        f"/api/events/{free_id}",
        json={"name": "Renamed Unbooked Show", "ticket_price_paise": 28000},
        headers=admin_headers,
    )
    assert upd.status_code == 200
    assert upd.get_json()["name"] == "Renamed Unbooked Show"
    assert upd.get_json()["ticket_price_paise"] == 28000

    # Deleting an event with bookings must be rejected with a clear error
    del_booked = client.delete(f"/api/events/{booked_id}", headers=admin_headers)
    assert del_booked.status_code in (400, 409)
    assert "error" in del_booked.get_json()
    with app.app_context():
        assert Event.query.get(booked_id) is not None

    # Deleting an event with no bookings succeeds
    del_free = client.delete(f"/api/events/{free_id}", headers=admin_headers)
    assert del_free.status_code in (200, 204)
    with app.app_context():
        assert Event.query.get(free_id) is None

    # Missing event returns 404
    assert client.put("/api/events/999999", json={"name": "Ghost"}, headers=admin_headers).status_code == 404
    assert client.delete("/api/events/999999", headers=admin_headers).status_code == 404


def test_add_seats_admin_only_and_validation(app, client):
    admin = _create_user(app, "admin5@example.com", role="admin")
    member = _create_user(app, "member3@example.com", role="user")
    admin_headers = _auth_headers(_make_token(app, admin.id, "admin"))
    member_headers = _auth_headers(_make_token(app, member.id, "user"))

    with app.app_context():
        ev = Event(
            event_code="SEAT-1",
            name="Seat Capacity Event",
            venue="Main Arena",
            category="sports",
            starts_at=datetime.now(timezone.utc) + timedelta(days=5),
            ticket_price_paise=10000,
            seats_available=20,
        )
        db.session.add(ev)
        db.session.commit()
        event_id = ev.id

    assert client.post(f"/api/events/{event_id}/add-seats", json={"seats": 50}, headers=member_headers).status_code == 403

    for invalid in [{"seats": 0}, {"seats": -10}, {"seats": "five"}, {"seats": True}, {"seats": 2.5}, {}]:
        bad = client.post(f"/api/events/{event_id}/add-seats", json=invalid, headers=admin_headers)
        assert bad.status_code == 400
        assert "error" in bad.get_json()

    ok = client.post(f"/api/events/{event_id}/add-seats", json={"seats": 50}, headers=admin_headers)
    assert ok.status_code == 200
    assert ok.get_json()["seats_available"] == 70
