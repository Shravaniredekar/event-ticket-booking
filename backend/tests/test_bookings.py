from datetime import datetime, timedelta, timezone
from flask_jwt_extended import create_access_token
from src.extensions import db
from src.models.booking import Booking
from src.models.event import Event
from src.models.user import User


def _make_token(app, user_id: int, role: str = "user") -> str:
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


def _create_event(
    app,
    *,
    code: str,
    name: str,
    starts_at: datetime,
    ticket_price_paise: int = 25000,
    seats_available: int = 20,
) -> Event:
    with app.app_context():
        ev = Event(
            event_code=code,
            name=name,
            venue="Auditorium",
            category="concert",
            starts_at=starts_at,
            ticket_price_paise=ticket_price_paise,
            seats_available=seats_available,
        )
        db.session.add(ev)
        db.session.commit()
        db.session.refresh(ev)
        return ev


def test_book_tickets_success_and_persists_booking_record(app, client):
    user = _create_user(app, "booker1@example.com")
    headers = _auth_headers(_make_token(app, user.id))
    starts_at = datetime.now(timezone.utc) + timedelta(days=3)
    ev = _create_event(
        app,
        code="BKG-1",
        name="Indie Night",
        starts_at=starts_at,
        ticket_price_paise=45000,
        seats_available=15,
    )

    resp = client.post(f"/api/events/{ev.id}/book", json={"tickets": 2}, headers=headers)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["tickets"] == 2
    assert body["total_price_paise"] == 90000
    assert body["status"] == "confirmed"
    assert "booked_at" in body
    assert body["seats_available"] == 13

    with app.app_context():
        updated_event = db.session.get(Event, ev.id)
        assert updated_event.seats_available == 13
        booking = Booking.query.filter_by(user_id=user.id, event_id=ev.id).first()
        assert booking is not None
        assert booking.tickets == 2
        assert booking.total_price_paise == 90000
        assert booking.status == "confirmed"
        assert booking.booked_at is not None


def test_booking_price_snapshot_unaffected_by_later_event_price_change(app, client):
    user = _create_user(app, "snapshot@example.com")
    headers = _auth_headers(_make_token(app, user.id))
    ev = _create_event(
        app,
        code="SNAP-1",
        name="Snapshot Gala",
        starts_at=datetime.now(timezone.utc) + timedelta(days=5),
        ticket_price_paise=30000,
        seats_available=10,
    )

    first = client.post(f"/api/events/{ev.id}/book", json={"tickets": 3}, headers=headers)
    assert first.status_code == 201
    booking_id = first.get_json()["id"]
    assert first.get_json()["total_price_paise"] == 90000

    with app.app_context():
        target = db.session.get(Event, ev.id)
        target.ticket_price_paise = 99900
        db.session.commit()

    mine = client.get("/api/bookings/me", headers=headers)
    assert mine.status_code == 200
    bookings = mine.get_json()
    matching = [b for b in bookings if b["id"] == booking_id]
    assert len(matching) == 1
    assert matching[0]["total_price_paise"] == 90000


def test_invalid_ticket_counts_and_exceeding_seats_rejected_without_changing_seats(app, client):
    user = _create_user(app, "invalidtickets@example.com")
    headers = _auth_headers(_make_token(app, user.id))
    ev = _create_event(
        app,
        code="INV-TKT",
        name="Limited Seats Show",
        starts_at=datetime.now(timezone.utc) + timedelta(days=4),
        ticket_price_paise=20000,
        seats_available=5,
    )

    bad_payloads = [
        {"tickets": 0},
        {"tickets": -2},
        {"tickets": 2.5},
        {"tickets": "two"},
        {"tickets": True},
        {"tickets": 6},
        {},
    ]

    for payload in bad_payloads:
        resp = client.post(f"/api/events/{ev.id}/book", json=payload, headers=headers)
        assert resp.status_code == 400
        assert "error" in resp.get_json()

    with app.app_context():
        refreshed = db.session.get(Event, ev.id)
        assert refreshed.seats_available == 5
        assert Booking.query.filter_by(event_id=ev.id).count() == 0


def test_cannot_book_past_event(app, client):
    user = _create_user(app, "pastbooker@example.com")
    headers = _auth_headers(_make_token(app, user.id))
    past_ev = _create_event(
        app,
        code="PAST-BKG",
        name="Already Happened",
        starts_at=datetime.now(timezone.utc) - timedelta(hours=2),
        ticket_price_paise=25000,
        seats_available=10,
    )

    resp = client.post(f"/api/events/{past_ev.id}/book", json={"tickets": 1}, headers=headers)
    assert resp.status_code == 400
    assert "error" in resp.get_json()

    with app.app_context():
        refreshed = db.session.get(Event, past_ev.id)
        assert refreshed.seats_available == 10
        assert Booking.query.filter_by(event_id=past_ev.id).count() == 0


def test_atomic_conditional_update_prevents_booking_same_last_seats(app, client):
    user_a = _create_user(app, "usera@example.com")
    user_b = _create_user(app, "userb@example.com")
    headers_a = _auth_headers(_make_token(app, user_a.id))
    headers_b = _auth_headers(_make_token(app, user_b.id))

    ev = _create_event(
        app,
        code="LAST-SEAT",
        name="Finale Concert",
        starts_at=datetime.now(timezone.utc) + timedelta(days=2),
        ticket_price_paise=50000,
        seats_available=2,
    )

    # Simulate stale read where both requests see 2 seats available, but only one can atomically claim both
    resp_a = client.post(f"/api/events/{ev.id}/book", json={"tickets": 2}, headers=headers_a)
    assert resp_a.status_code == 201

    with app.app_context():
        # Force stale in-memory state on a second session/object while simulating race on last remaining seat
        ev_reopened = _create_event(
            app,
            code="LAST-ONE",
            name="Single Last Seat Event",
            starts_at=datetime.now(timezone.utc) + timedelta(days=2),
            ticket_price_paise=50000,
            seats_available=1,
        )
        # Monkeypatch repository seat check/update to simulate a concurrent booking consuming the seat
        from src.repositories.event_repository import EventRepository
        orig_decrement = EventRepository.decrement_seats_atomically

        def racing_decrement(self, event_id: int, ticket_count: int) -> bool:
            if event_id == ev_reopened.id and not getattr(self, "_simulated_race_done", False):
                self._simulated_race_done = True
                # Another buyer took the last seat right before this atomic conditional update ran
                db.session.query(Event).filter(Event.id == event_id).update(
                    {Event.seats_available: 0}
                )
                db.session.commit()
            return orig_decrement(self, event_id, ticket_count)

        EventRepository.decrement_seats_atomically = racing_decrement
        try:
            resp_b = client.post(
                f"/api/events/{ev_reopened.id}/book",
                json={"tickets": 1},
                headers=headers_b,
            )
            assert resp_b.status_code in (400, 409)
            assert "error" in resp_b.get_json()
        finally:
            EventRepository.decrement_seats_atomically = orig_decrement

        final_ev = db.session.get(Event, ev_reopened.id)
        assert final_ev.seats_available == 0


def test_my_bookings_returns_only_current_user_bookings_with_event_details(app, client):
    user_one = _create_user(app, "one@example.com")
    user_two = _create_user(app, "two@example.com")
    headers_one = _auth_headers(_make_token(app, user_one.id))
    headers_two = _auth_headers(_make_token(app, user_two.id))

    starts_at = datetime.now(timezone.utc) + timedelta(days=6)
    ev = _create_event(
        app,
        code="MINE-1",
        name="Kolhapur Cultural Fest",
        starts_at=starts_at,
        ticket_price_paise=15000,
        seats_available=30,
    )

    client.post(f"/api/events/{ev.id}/book", json={"tickets": 2}, headers=headers_one)
    client.post(f"/api/events/{ev.id}/book", json={"tickets": 1}, headers=headers_two)

    resp = client.get("/api/bookings/me", query_string={"status": "confirmed"}, headers=headers_one)
    assert resp.status_code == 200
    items = resp.get_json()
    assert len(items) == 1
    item = items[0]
    assert item["tickets"] == 2
    assert item["total_price_paise"] == 30000
    assert item["status"] == "confirmed"
    assert item["event_name"] == "Kolhapur Cultural Fest"
    assert "event_starts_at" in item and item["event_starts_at"] is not None


def test_cancel_booking_owner_only_before_start_and_no_double_cancel(app, client):
    owner = _create_user(app, "owner@example.com")
    other = _create_user(app, "other@example.com")
    owner_headers = _auth_headers(_make_token(app, owner.id))
    other_headers = _auth_headers(_make_token(app, other.id))

    future_ev = _create_event(
        app,
        code="CANC-FUT",
        name="Cancellable Show",
        starts_at=datetime.now(timezone.utc) + timedelta(days=4),
        ticket_price_paise=20000,
        seats_available=10,
    )
    book_resp = client.post(
        f"/api/events/{future_ev.id}/book",
        json={"tickets": 3},
        headers=owner_headers,
    )
    assert book_resp.status_code == 201
    booking_id = book_resp.get_json()["id"]
    assert book_resp.get_json()["seats_available"] == 7

    # Another user cannot cancel owner's booking
    other_cancel = client.post(f"/api/bookings/{booking_id}/cancel", headers=other_headers)
    assert other_cancel.status_code in (403, 404)
    assert "error" in other_cancel.get_json()
    with app.app_context():
        assert db.session.get(Booking, booking_id).status == "confirmed"
        assert db.session.get(Event, future_ev.id).seats_available == 7

    # Owner cancels before event starts -> status becomes cancelled, 3 seats restored
    first_cancel = client.post(f"/api/bookings/{booking_id}/cancel", headers=owner_headers)
    assert first_cancel.status_code == 200
    assert first_cancel.get_json()["status"] == "cancelled"
    assert first_cancel.get_json()["seats_available"] == 10

    with app.app_context():
        assert db.session.get(Booking, booking_id).status == "cancelled"
        assert db.session.get(Event, future_ev.id).seats_available == 10

    # Cancelling again must fail and must NOT restore seats a second time
    second_cancel = client.post(f"/api/bookings/{booking_id}/cancel", headers=owner_headers)
    assert second_cancel.status_code in (400, 409)
    assert "error" in second_cancel.get_json()
    with app.app_context():
        assert db.session.get(Event, future_ev.id).seats_available == 10


def test_cannot_cancel_booking_after_event_has_started(app, client):
    owner = _create_user(app, "latecanceller@example.com")
    headers = _auth_headers(_make_token(app, owner.id))

    ev = _create_event(
        app,
        code="CANC-LATE",
        name="Starting Soon Show",
        starts_at=datetime.now(timezone.utc) + timedelta(hours=2),
        ticket_price_paise=25000,
        seats_available=10,
    )
    book_resp = client.post(f"/api/events/{ev.id}/book", json={"tickets": 2}, headers=headers)
    assert book_resp.status_code == 201
    booking_id = book_resp.get_json()["id"]

    # Move event start time into the past so the event has already started
    with app.app_context():
        target_ev = db.session.get(Event, ev.id)
        target_ev.starts_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.session.commit()

    cancel_resp = client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)
    assert cancel_resp.status_code == 400
    assert "error" in cancel_resp.get_json()

    with app.app_context():
        assert db.session.get(Booking, booking_id).status == "confirmed"
        assert db.session.get(Event, ev.id).seats_available == 8
