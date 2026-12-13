from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")


def _not_implemented():
    return jsonify({"error": "Not implemented yet."}), 501


@bookings_bp.post("/events/<int:event_id>/book")
@jwt_required()
def event_book(event_id: int):
    return _not_implemented()


@bookings_bp.get("/bookings/me")
@jwt_required()
def bookings_me():
    return _not_implemented()


@bookings_bp.post("/bookings/<int:booking_id>/cancel")
@jwt_required()
def booking_cancel(booking_id: int):
    return _not_implemented()
