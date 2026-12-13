from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from ..services.booking_service import BookingService
from ..utils.datetime_utils import ensure_utc

booking_bp = Blueprint("bookings", __name__, url_prefix="/api")


def _serialize_booking(booking, event=None, seats_available: int | None = None) -> dict:
    linked_event = event or booking.event
    payload = {
        "id": booking.id,
        "user_id": booking.user_id,
        "event_id": booking.event_id,
        "event_name": linked_event.name if linked_event else None,
        "event_starts_at": (
            ensure_utc(linked_event.starts_at).isoformat()
            if linked_event and linked_event.starts_at
            else None
        ),
        "tickets": booking.tickets,
        "total_price_paise": booking.total_price_paise,
        "booked_at": ensure_utc(booking.booked_at).isoformat() if booking.booked_at else None,
        "status": booking.status,
        "cancelled_at": (
            ensure_utc(booking.cancelled_at).isoformat() if booking.cancelled_at else None
        ),
    }
    if seats_available is not None:
        payload["seats_available"] = seats_available
    return payload


@booking_bp.post("/events/<int:event_id>/book")
@jwt_required()
def book_event(event_id: int):
    user_id = int(get_jwt_identity())
    service = BookingService()
    booking, event = service.book_tickets(
        user_id=user_id,
        event_id=event_id,
        payload=request.get_json(silent=True),
    )
    return (
        jsonify(_serialize_booking(booking, event=event, seats_available=event.seats_available)),
        201,
    )


@booking_bp.get("/bookings/me")
@jwt_required()
def my_bookings():
    user_id = int(get_jwt_identity())
    service = BookingService()
    status = request.args.get("status")
    bookings = service.get_my_bookings(user_id=user_id, status=status)
    return jsonify([_serialize_booking(b) for b in bookings]), 200


@booking_bp.post("/bookings/<int:booking_id>/cancel")
@jwt_required()
def cancel_booking(booking_id: int):
    user_id = int(get_jwt_identity())
    service = BookingService()
    booking, event = service.cancel_booking(user_id=user_id, booking_id=booking_id)
    return (
        jsonify(_serialize_booking(booking, event=event, seats_available=event.seats_available)),
        200,
    )
