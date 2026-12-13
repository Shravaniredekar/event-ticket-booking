from ..models.booking import Booking
from ..models.event import Event
from ..repositories.booking_repository import BookingRepository
from ..repositories.event_repository import EventRepository
from ..utils.datetime_utils import ensure_utc, utc_now
from ..utils.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class BookingService:
    def __init__(
        self,
        booking_repository: BookingRepository | None = None,
        event_repository: EventRepository | None = None,
        clock=utc_now,
    ):
        self.booking_repository = booking_repository or BookingRepository()
        self.event_repository = event_repository or EventRepository()
        self.clock = clock

    def _validate_ticket_count(self, payload: dict | None) -> int:
        data = payload if isinstance(payload, dict) else {}
        tickets = data.get("tickets")
        if not _is_strict_int(tickets) or tickets < 1:
            raise ValidationError("tickets must be a whole number of at least 1.")
        return tickets

    def book_tickets(self, user_id: int, event_id: int, payload: dict | None) -> tuple[Booking, Event]:
        tickets = self._validate_ticket_count(payload)

        event = self.event_repository.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.")

        now = ensure_utc(self.clock())
        if ensure_utc(event.starts_at) <= now:
            raise ValidationError("Cannot book an event that has already started or passed.")

        if event.seats_available < tickets:
            raise ValidationError("Requested number of tickets exceeds available seats.")

        price_snapshot_paise = event.ticket_price_paise

        try:
            decremented = self.event_repository.decrement_seats_atomically(event_id, tickets)
            if not decremented:
                raise ConflictError("Not enough seats available to complete the booking.")

            booking = Booking(
                user_id=user_id,
                event_id=event_id,
                tickets=tickets,
                total_price_paise=price_snapshot_paise * tickets,
                booked_at=now,
                status="confirmed",
            )
            self.booking_repository.add_without_commit(booking)
            self.booking_repository.commit()
        except Exception:
            self.booking_repository.rollback()
            raise

        refreshed_event = self.event_repository.get_by_id(event_id)
        return booking, refreshed_event

    def get_my_bookings(self, user_id: int, status: str | None = None) -> list[Booking]:
        normalized_status = status.strip() if isinstance(status, str) and status.strip() else None
        return self.booking_repository.list_by_user(user_id, status=normalized_status)

    def cancel_booking(self, user_id: int, booking_id: int) -> tuple[Booking, Event]:
        booking = self.booking_repository.get_by_id(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found.")

        if booking.user_id != user_id:
            raise ForbiddenError("You are not allowed to cancel another user's booking.")

        if booking.status == "cancelled":
            raise ConflictError("Booking has already been cancelled.")

        event = self.event_repository.get_by_id(booking.event_id)
        if event is None:
            raise NotFoundError("Associated event not found.")

        now = ensure_utc(self.clock())
        if ensure_utc(event.starts_at) <= now:
            raise ValidationError("Cannot cancel a booking after the event has started.")

        try:
            transitioned = self.booking_repository.transition_to_cancelled_atomically(
                booking_id, now
            )
            if not transitioned:
                raise ConflictError("Booking has already been cancelled.")

            restored = self.event_repository.increment_seats_atomically(
                event.id, booking.tickets
            )
            if not restored:
                raise NotFoundError("Associated event not found.")

            self.booking_repository.commit()
        except Exception:
            self.booking_repository.rollback()
            raise

        refreshed_booking = self.booking_repository.get_by_id(booking_id)
        refreshed_event = self.event_repository.get_by_id(event.id)
        return refreshed_booking, refreshed_event
