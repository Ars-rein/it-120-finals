"""Rules for accounts. Passwords are stored only as salted hashes."""
import re

from werkzeug.security import check_password_hash, generate_password_hash

from app.models import User
from app.repositories.base import DuplicateError, UserRepository
from app.services.errors import ServiceError


class AuthService:
    def __init__(self, users: UserRepository):
        self._users = users

    def register(self, full_name, username, password):
        full_name, username = " ".join(full_name.split()), username.strip().lower()
        if not full_name or len(full_name) > 80:
            raise ServiceError("Enter your full name, up to 80 characters.")
        if not re.fullmatch(r"[a-z0-9._-]{3,40}", username):
            raise ServiceError(
                "Use 3 to 40 letters, numbers, dots, dashes or underscores for the username.")
        if len(password) < 8:
            raise ServiceError("Use a password of at least 8 characters.")
        try:
            return self._users.add(User(username, full_name, generate_password_hash(password)))
        except DuplicateError:
            raise ServiceError("That username is taken. Choose another one.") from None

    def log_in(self, username, password):
        user = self._users.find_by_username(username.strip().lower())
        if user is None or not check_password_hash(user.password_hash, password):
            raise ServiceError("The username or password is incorrect.")
        return user

    def get(self, user_id):
        return self._users.get(user_id) if user_id else None
