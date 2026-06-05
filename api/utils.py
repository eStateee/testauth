import jwt
import datetime
from django.conf import settings
from django.utils import timezone
import secrets
from accounts.models import UserRefreshToken
import bcrypt


def generate_access_token(user):
    payload = {
        "user_id": str(user.id),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=15),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def generate_refresh_token(user):
    token = secrets.token_urlsafe(64)
    expires_at = timezone.now() + datetime.timedelta(days=7)
    UserRefreshToken.objects.create(user=user, token=token, expires_at=expires_at)
    return token


def hash_password(password):
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def check_password(password, hashed_password):
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
