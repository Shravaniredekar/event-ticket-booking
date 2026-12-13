from email_validator import EmailNotValidError, validate_email
from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash, generate_password_hash
from ..models.user import User
from ..repositories.user_repository import UserRepository
from ..utils.errors import ConflictError, UnauthorizedError, ValidationError

MIN_PASSWORD_LENGTH = 8


class AuthService:
    def __init__(self, user_repository: UserRepository | None = None):
        self.user_repository = user_repository or UserRepository()

    def _normalize_and_validate_email(self, raw_email: object) -> str:
        if not isinstance(raw_email, str) or not raw_email.strip():
            raise ValidationError("Email is required.")
        try:
            validated = validate_email(raw_email.strip(), check_deliverability=False)
            return validated.normalized.lower()
        except EmailNotValidError:
            raise ValidationError("Invalid email address.")

    def _validate_password(self, raw_password: object) -> str:
        if not isinstance(raw_password, str) or len(raw_password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
            )
        return raw_password

    def _create_user_with_role(self, payload: dict | None, role: str) -> User:
        data = payload if isinstance(payload, dict) else {}
        email = self._normalize_and_validate_email(data.get("email"))
        password = self._validate_password(data.get("password"))

        if self.user_repository.get_by_email(email) is not None:
            raise ConflictError("An account with that email already exists.")

        user = User(
            email=email,
            password_hash=generate_password_hash(password),
            role=role,
        )
        return self.user_repository.add(user)

    def register(self, payload: dict | None) -> tuple[User, str]:
        user = self._create_user_with_role(payload, role="user")
        token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role},
        )
        return user, token

    def create_admin(self, email: str, password: str) -> User:
        return self._create_user_with_role(
            {"email": email, "password": password},
            role="admin",
        )

    def login(self, payload: dict | None) -> tuple[User, str]:
        data = payload if isinstance(payload, dict) else {}
        raw_email = data.get("email")
        raw_password = data.get("password")

        if not isinstance(raw_email, str) or not isinstance(raw_password, str):
            raise UnauthorizedError("Invalid email or password.")

        email = raw_email.strip().lower()
        user = self.user_repository.get_by_email(email)
        if user is None or not check_password_hash(user.password_hash, raw_password):
            raise UnauthorizedError("Invalid email or password.")

        token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role},
        )
        return user, token
