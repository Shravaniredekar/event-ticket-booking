from pathlib import Path
from src.app import create_app
from src.extensions import db
from src.models.user import User


def test_sqlite_file_database_persists_across_app_instances(tmp_path: Path):
    db_file = tmp_path / "test_booking.db"
    db_uri = f"sqlite:///{db_file.as_posix()}"

    assert ":memory:" not in db_uri.lower()

    app_one = create_app({"SQLALCHEMY_DATABASE_URI": db_uri, "TESTING": True})
    with app_one.app_context():
        user = User(email="shravani@example.com", password_hash="hashed-pw", role="user")
        db.session.add(user)
        db.session.commit()

    assert db_file.exists(), "Expected SQLite database file to be created on disk"

    app_two = create_app({"SQLALCHEMY_DATABASE_URI": db_uri, "TESTING": True})
    with app_two.app_context():
        saved_users = User.query.all()
        assert len(saved_users) == 1
        assert saved_users[0].email == "shravani@example.com"
        assert saved_users[0].role == "user"