from ..extensions import db
from ..utils.datetime_utils import utc_now


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False, index=True)
    tickets = db.Column(db.Integer, nullable=False)
    total_price_paise = db.Column(db.Integer, nullable=False)
    booked_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    status = db.Column(db.String(32), nullable=False, default="confirmed")
    cancelled_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", backref="bookings")
    event = db.relationship("Event", backref="bookings")
