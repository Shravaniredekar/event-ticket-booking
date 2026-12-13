from flask import Blueprint, jsonify, request
from ..services.auth_service import AuthService

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _serialize_user(user) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
    }


@auth_bp.post("/register")
def register():
    service = AuthService()
    user, access_token = service.register(request.get_json(silent=True))
    return (
        jsonify(
            {
                "user": _serialize_user(user),
                "access_token": access_token,
            }
        ),
        201,
    )


@auth_bp.post("/login")
def login():
    service = AuthService()
    user, access_token = service.login(request.get_json(silent=True))
    return (
        jsonify(
            {
                "user": _serialize_user(user),
                "access_token": access_token,
            }
        ),
        200,
    )
