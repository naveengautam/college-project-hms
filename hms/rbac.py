from __future__ import annotations

from functools import wraps
from typing import Callable, Iterable

from flask import abort
from flask_login import current_user, login_required

from .models import Role


def roles_required(roles: Iterable[Role | str]) -> Callable:
    role_values = {r.value if isinstance(r, Role) else str(r) for r in roles}

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if getattr(current_user, "role", None) not in role_values:
                abort(403)
            return fn(*args, **kwargs)

        return wrapped

    return decorator
