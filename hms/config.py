from __future__ import annotations

import os
from dataclasses import dataclass


def _env(key: str, default: str | None = None) -> str | None:
    v = os.getenv(key)
    if v is None or v == "":
        return default
    return v


def _env_bool(key: str, default: bool = False) -> bool:
    v = _env(key)
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(key: str, default: int) -> int:
    v = _env(key)
    if v is None:
        return default
    try:
        return int(v)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    secret_key: str
    database_url: str
    upload_folder: str
    max_content_length: int
    mail_backend: str
    mail_server: str
    mail_port: int
    mail_use_tls: bool
    mail_username: str | None
    mail_password: str | None
    mail_default_sender: str | None

    @classmethod
    def from_env(cls) -> "Settings":
        secret_key = _env("SECRET_KEY", "dev-secret-key-change-me")
        database_url = _env("DATABASE_URL", "sqlite:///instance/hms.sqlite3")
        upload_folder = _env("UPLOAD_FOLDER", "instance/uploads")
        max_mb = _env_int("MAX_CONTENT_LENGTH_MB", 10)

        mail_backend = (_env("MAIL_BACKEND", "console") or "console").strip().lower()
        mail_server = _env("MAIL_SERVER", "localhost") or "localhost"
        mail_port = _env_int("MAIL_PORT", 25)
        mail_use_tls = _env_bool("MAIL_USE_TLS", False)
        mail_username = _env("MAIL_USERNAME")
        mail_password = _env("MAIL_PASSWORD")
        mail_default_sender = _env("MAIL_DEFAULT_SENDER", "HMS <no-reply@example.com>")

        return cls(
            secret_key=secret_key,
            database_url=database_url,
            upload_folder=upload_folder,
            max_content_length=max_mb * 1024 * 1024,
            mail_backend=mail_backend,
            mail_server=mail_server,
            mail_port=mail_port,
            mail_use_tls=mail_use_tls,
            mail_username=mail_username,
            mail_password=mail_password,
            mail_default_sender=mail_default_sender,
        )

    def to_flask_config(self) -> dict:
        return {
            "SECRET_KEY": self.secret_key,
            "SQLALCHEMY_DATABASE_URI": self.database_url,
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
            "UPLOAD_FOLDER": os.path.abspath(self.upload_folder),
            "MAX_CONTENT_LENGTH": self.max_content_length,
            "MAIL_BACKEND": self.mail_backend,
            "MAIL_SERVER": self.mail_server,
            "MAIL_PORT": self.mail_port,
            "MAIL_USE_TLS": self.mail_use_tls,
            "MAIL_USERNAME": self.mail_username,
            "MAIL_PASSWORD": self.mail_password,
            "MAIL_DEFAULT_SENDER": self.mail_default_sender,
            "WTF_CSRF_TIME_LIMIT": None,
        }
