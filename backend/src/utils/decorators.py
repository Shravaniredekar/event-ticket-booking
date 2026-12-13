from functools import wraps
from flask_jwt_extended import get_jwt, verify_jwt_in_request
from .errors import ForbiddenError


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        if claims.get("role") != "admin":
            raise ForbiddenError("Admin privileges are required.")
        return fn(*args, **kwargs)

    return wrapper
