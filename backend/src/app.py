from flask import Flask
from .config import Config
from .extensions import db, jwt
from .models import user as _user_model  # noqa: F401


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    db.init_app(app)
    jwt.init_app(app)

    with app.app_context():
        db.create_all()

    return app
