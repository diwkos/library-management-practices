import hashlib
import hmac
import os
from sqlalchemy.orm import Session
from library_management.entity.models import User
from library_management.repository.repositories import UserRepository

_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, rounds_text, salt_text, digest = encoded.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        rounds = int(rounds_text)
        if not 100_000 <= rounds <= 2_000_000:
            return False
        salt = bytes.fromhex(salt_text)
        if len(salt) < 16 or len(digest) != 64:
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds).hex()
        return hmac.compare_digest(candidate, digest)
    except (ValueError, TypeError, AttributeError):
        return False


class AuthService:
    def __init__(self, db: Session):
        self.users = UserRepository(db)

    def register(self, email, password, first_name, last_name):
        email = email.strip().lower()
        if self.users.by_email(email):
            raise ValueError("Пользователь с таким email уже существует")
        user = User(email=email, password_hash=hash_password(password),
                    first_name=first_name.strip(), last_name=last_name.strip())
        return self.users.save(user)

    def authenticate(self, email, password):
        user = self.users.by_email(email.strip().lower())
        if not user or not verify_password(password, user.password_hash):
            return None
        return user
