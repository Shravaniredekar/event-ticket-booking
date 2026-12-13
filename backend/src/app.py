from pathlib import Path
from flask import Flask, jsonify
from .cli import create_admin_command
from .config import Config
from .extensions import db, jwt
from .models import booking as _booking_model  # noqa: F401
from .models import event as _event_model  # noqa: F401
from .models import user as _user_model  # noqa: F401
from .routes.auth_routes import auth_bp
from .routes.event_routes import events_bp
from .routes.protected_stubs import bookings_bp
from .utils.errors import AppError


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if isinstance(db_uri, str) and db_uri.startswith("sqlite:///"):
        db_path_str = db_uri.removeprefix("sqlite:///")
        if not db_path_str.startswith(":memory:"):
            Path(db_path_str).parent.mkdir(parents=True, exist_ok=True)

    instance_path = Path(app.instance_path)
    instance_path.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)

    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return jsonify({"error": err.message}), err.status_code

    app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(bookings_bp, url_prefix="/api")
    app.cli.add_command(create_admin_command)

    with app.app_context():
        db.create_all()

    return app
