from datetime import datetime
from ..extensions import db
from ..models.event import Event
from ..repositories.event_repository import EventRepository
from ..utils.datetime_utils import parse_iso_utc, utc_now
from ..utils.errors import ConflictError, NotFoundError, ValidationError


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class EventService:
    def __init__(self, event_repository: EventRepository | None = None, clock=utc_now):
        self.event_repository = event_repository or EventRepository()
        self.clock = clock

    def _validate_non_empty_str(self, value: object, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{field_name} must be a non-empty string.")
        return value.strip()

    def _validate_non_negative_int(self, value: object, field_name: str) -> int:
        if not _is_strict_int(value) or value < 0:
            raise ValidationError(f"{field_name} must be a non-negative integer.")
        return value

    def _validate_positive_int(self, value: object, field_name: str) -> int:
        if not _is_strict_int(value) or value < 1:
            raise ValidationError(f"{field_name} must be a whole number of at least 1.")
        return value

    def _validate_datetime(self, value: object, field_name: str) -> datetime:
        try:
            return parse_iso_utc(value, field_name)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    def create_event(self, payload: dict | None) -> Event:
        data = payload if isinstance(payload, dict) else {}
        event_code = self._validate_non_empty_str(data.get("event_code"), "event_code")
        name = self._validate_non_empty_str(data.get("name"), "name")
        venue = self._validate_non_empty_str(data.get("venue"), "venue")
        category = self._validate_non_empty_str(data.get("category"), "category")
        starts_at = self._validate_datetime(data.get("starts_at"), "starts_at")
        ticket_price_paise = self._validate_non_negative_int(
            data.get("ticket_price_paise"), "ticket_price_paise"
        )
        seats_available = self._validate_non_negative_int(
            data.get("seats_available"), "seats_available"
        )

        if self.event_repository.get_by_code(event_code) is not None:
            raise ConflictError(f"Event code '{event_code}' already exists.")

        event = Event(
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            starts_at=starts_at,
            ticket_price_paise=ticket_price_paise,
            seats_available=seats_available,
        )
        return self.event_repository.add(event)

    def update_event(self, event_id: int, payload: dict | None) -> Event:
        event = self.event_repository.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.")

        data = payload if isinstance(payload, dict) else {}

        if "event_code" in data:
            new_code = self._validate_non_empty_str(data["event_code"], "event_code")
            existing = self.event_repository.get_by_code(new_code)
            if existing is not None and existing.id != event.id:
                raise ConflictError(f"Event code '{new_code}' already exists.")
            event.event_code = new_code

        if "name" in data:
            event.name = self._validate_non_empty_str(data["name"], "name")

        if "venue" in data:
            event.venue = self._validate_non_empty_str(data["venue"], "venue")

        if "category" in data:
            event.category = self._validate_non_empty_str(data["category"], "category")

        if "starts_at" in data:
            event.starts_at = self._validate_datetime(data["starts_at"], "starts_at")

        if "ticket_price_paise" in data:
            event.ticket_price_paise = self._validate_non_negative_int(
                data["ticket_price_paise"], "ticket_price_paise"
            )

        if "seats_available" in data:
            event.seats_available = self._validate_non_negative_int(
                data["seats_available"], "seats_available"
            )

        return self.event_repository.save(event)

    def delete_event(self, event_id: int) -> None:
        event = self.event_repository.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if self.event_repository.has_bookings(event_id):
            raise ConflictError("Cannot delete an event that has existing bookings.")
        self.event_repository.delete(event)

    def list_upcoming_events(self) -> list[Event]:
        return self.event_repository.list_upcoming(self.clock())

    def search_events(self, params: dict) -> list[Event]:
        name = params.get("name") or None
        venue = params.get("venue") or None
        category = params.get("category") or None

        date_from = None
        if params.get("date_from"):
            date_from = self._validate_datetime(params["date_from"], "date_from")

        date_to = None
        if params.get("date_to"):
            date_to = self._validate_datetime(params["date_to"], "date_to")

        min_price_paise = None
        if params.get("min_price_paise") is not None and params.get("min_price_paise") != "":
            try:
                min_price_paise = int(params["min_price_paise"])
            except ValueError as exc:
                raise ValidationError("min_price_paise must be an integer.") from exc

        max_price_paise = None
        if params.get("max_price_paise") is not None and params.get("max_price_paise") != "":
            try:
                max_price_paise = int(params["max_price_paise"])
            except ValueError as exc:
                raise ValidationError("max_price_paise must be an integer.") from exc

        return self.event_repository.search(
            name=name,
            venue=venue,
            category=category,
            date_from=date_from,
            date_to=date_to,
            min_price_paise=min_price_paise,
            max_price_paise=max_price_paise,
        )

    def add_seats(self, event_id: int, payload: dict | None) -> Event:
        event = self.event_repository.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.")

        data = payload if isinstance(payload, dict) else {}
        seats = self._validate_positive_int(data.get("seats"), "seats")

        try:
            updated = self.event_repository.increment_seats_atomically(event_id, seats)
            if not updated:
                raise NotFoundError("Event not found.")
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

        refreshed = self.event_repository.get_by_id(event_id)
        if refreshed is None:
            raise NotFoundError("Event not found.")
        return refreshed
