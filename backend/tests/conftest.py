import pytest
from src.app import create_app
from src.extensions import db


@pytest.fixture
def app(tmp_path):
    db_file = tmp_path / "test_auth.db"
    db_uri = f"sqlite:///{db_file.as_posix()}"
    flask_app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": db_uri,
            "JWT_SECRET_KEY": "test-secret-key",
        }
    )
    yield flask_app
    with flask_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
