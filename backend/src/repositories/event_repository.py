from datetime import datetime
from sqlalchemy import select, update
from ..extensions import db
from ..models.booking import Booking
from ..models.event import Event
from ..utils.datetime_utils import ensure_utc


class EventRepository:
    def __init__(self, session=None):
        self.session = session or db.session

    def get_by_id(self, event_id: int) -> Event | None:
        return self.session.get(Event, event_id)

    def get_by_code(self, event_code: str) -> Event | None:
        stmt = select(Event).where(Event.event_code == event_code)
        return self.session.execute(stmt).scalar_one_or_none()

    def add(self, event: Event) -> Event:
        self.session.add(event)
        self.session.commit()
        return event

    def save(self, event: Event) -> Event:
        self.session.commit()
        return event

    def delete(self, event: Event) -> None:
        self.session.delete(event)
        self.session.commit()

    def has_bookings(self, event_id: int) -> bool:
        stmt = select(Booking.id).where(Booking.event_id == event_id).limit(1)
        return self.session.execute(stmt).first() is not None

    def decrement_seats_atomically(self, event_id: int, ticket_count: int) -> bool:
        stmt = (
            update(Event)
            .where(Event.id == event_id, Event.seats_available >= ticket_count)
            .values(seats_available=Event.seats_available - ticket_count)
        )
        result = self.session.execute(stmt)
        return (result.rowcount or 0) == 1

    def increment_seats_atomically(self, event_id: int, seat_count: int) -> bool:
        stmt = (
            update(Event)
            .where(Event.id == event_id)
            .values(seats_available=Event.seats_available + seat_count)
        )
        result = self.session.execute(stmt)
        return (result.rowcount or 0) == 1

    def list_upcoming(self, now: datetime) -> list[Event]:
        now_utc = ensure_utc(now)
        stmt = (
            select(Event)
            .where(Event.starts_at > now_utc)
            .order_by(Event.starts_at.asc())
        )
        return list(self.session.execute(stmt).scalars().all())

    def search(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price_paise: int | None = None,
        max_price_paise: int | None = None,
    ) -> list[Event]:
        stmt = select(Event)
        if name:
            stmt = stmt.where(Event.name.ilike(f"%{name}%"))
        if venue:
            stmt = stmt.where(Event.venue.ilike(f"%{venue}%"))
        if category:
            stmt = stmt.where(Event.category.ilike(category))
        if date_from is not None:
            stmt = stmt.where(Event.starts_at >= ensure_utc(date_from))
        if date_to is not None:
            stmt = stmt.where(Event.starts_at <= ensure_utc(date_to))
        if min_price_paise is not None:
            stmt = stmt.where(Event.ticket_price_paise >= min_price_paise)
        if max_price_paise is not None:
            stmt = stmt.where(Event.ticket_price_paise <= max_price_paise)

        stmt = stmt.order_by(Event.starts_at.asc())
        return list(self.session.execute(stmt).scalars().all())
