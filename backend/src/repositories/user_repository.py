from ..extensions import db
from ..models.user import User


class UserRepository:
    def __init__(self, session=None):
        self.session = session or db.session

    def get_by_email(self, email: str) -> User | None:
        return self.session.query(User).filter_by(email=email).first()

    def add(self, user: User) -> User:
        self.session.add(user)
        self.session.commit()
        return user
