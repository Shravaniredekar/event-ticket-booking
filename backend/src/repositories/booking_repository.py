from datetime import datetime
from sqlalchemy import select, update
from ..extensions import db
from ..models.booking import Booking


class BookingRepository:
    def __init__(self, session=None):
        self.session = session or db.session

    def get_by_id(self, booking_id: int) -> Booking | None:
        return self.session.get(Booking, booking_id)

    def add_without_commit(self, booking: Booking) -> Booking:
        self.session.add(booking)
        return booking

    def list_by_user(self, user_id: int, status: str | None = None) -> list[Booking]:
        stmt = select(Booking).where(Booking.user_id == user_id)
        if status:
            stmt = stmt.where(Booking.status == status)
        stmt = stmt.order_by(Booking.booked_at.desc(), Booking.id.desc())
        return list(self.session.execute(stmt).scalars().all())

    def transition_to_cancelled_atomically(
        self, booking_id: int, cancelled_at: datetime
    ) -> bool:
        stmt = (
            update(Booking)
            .where(Booking.id == booking_id, Booking.status == "confirmed")
            .values(status="cancelled", cancelled_at=cancelled_at)
        )
        result = self.session.execute(stmt)
        return (result.rowcount or 0) == 1

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
