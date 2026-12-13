from flask import Flask
from .config import Config
from .extensions import db, jwt


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    jwt.init_app(app)
    return app