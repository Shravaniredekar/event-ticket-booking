from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

events_bp = Blueprint("events", __name__, url_prefix="/api/events")
bookings_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")


def _not_implemented():
    return jsonify({"error": "Not implemented yet."}), 501


@events_bp.route("", methods=["GET", "POST"])
@jwt_required()
def events_collection():
    return _not_implemented()


@events_bp.get("/search")
@jwt_required()
def events_search():
    return _not_implemented()


@events_bp.route("/<int:event_id>", methods=["PUT", "DELETE"])
@jwt_required()
def event_item(event_id: int):
    return _not_implemented()


@events_bp.post("/<int:event_id>/add-seats")
@jwt_required()
def event_add_seats(event_id: int):
    return _not_implemented()


@events_bp.post("/<int:event_id>/book")
@jwt_required()
def event_book(event_id: int):
    return _not_implemented()


@bookings_bp.get("/me")
@jwt_required()
def bookings_me():
    return _not_implemented()


@bookings_bp.post("/<int:booking_id>/cancel")
@jwt_required()
def booking_cancel(booking_id: int):
    return _not_implemented()
