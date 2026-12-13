from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from ..services.event_service import EventService
from ..utils.datetime_utils import ensure_utc
from ..utils.decorators import admin_required

events_bp = Blueprint("events", __name__, url_prefix="/api/events")


def _serialize_event(event) -> dict:
    return {
        "id": event.id,
        "event_code": event.event_code,
        "name": event.name,
        "venue": event.venue,
        "category": event.category,
        "starts_at": ensure_utc(event.starts_at).isoformat(),
        "ticket_price_paise": event.ticket_price_paise,
        "seats_available": event.seats_available,
    }


@events_bp.post("")
@admin_required
def create_event():
    service = EventService()
    event = service.create_event(request.get_json(silent=True))
    return jsonify(_serialize_event(event)), 201


@events_bp.get("")
@jwt_required()
def list_events():
    service = EventService()
    events = service.list_upcoming_events()
    return jsonify([_serialize_event(e) for e in events]), 200


@events_bp.get("/search")
@jwt_required()
def search_events():
    service = EventService()
    events = service.search_events(request.args)
    return jsonify([_serialize_event(e) for e in events]), 200


@events_bp.put("/<int:event_id>")
@admin_required
def update_event(event_id: int):
    service = EventService()
    event = service.update_event(event_id, request.get_json(silent=True))
    return jsonify(_serialize_event(event)), 200


@events_bp.delete("/<int:event_id>")
@admin_required
def delete_event(event_id: int):
    service = EventService()
    service.delete_event(event_id)
    return jsonify({"message": "Event deleted."}), 200


@events_bp.post("/<int:event_id>/add-seats")
@admin_required
def add_seats(event_id: int):
    service = EventService()
    event = service.add_seats(event_id, request.get_json(silent=True))
    return jsonify(_serialize_event(event)), 200
