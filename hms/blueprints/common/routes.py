from __future__ import annotations

import os

from flask import Blueprint, abort, current_app, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required

from ...models import Hostel, Role, Room, User

bp = Blueprint("common", __name__)


@bp.get("/")
def index():
    if current_user.is_authenticated:
        if current_user.role == Role.admin.value:
            return redirect(url_for("admin.dashboard"))
        if current_user.role == Role.manager.value:
            return redirect(url_for("manager.dashboard"))
        return redirect(url_for("student.dashboard"))
    return redirect(url_for("auth.login"))


@bp.app_errorhandler(401)
def unauthorized(_err):
    return render_template("errors/401.html"), 401


@bp.app_errorhandler(403)
def forbidden(_err):
    return render_template("errors/403.html"), 403


@bp.app_errorhandler(404)
def not_found(_err):
    return render_template("errors/404.html"), 404


@bp.get("/uploads/<path:rel_path>")
@login_required
def uploads(rel_path: str):
    rel_path = rel_path.replace("\\", "/").lstrip("/")
    if current_user.role not in {Role.admin.value, Role.manager.value}:
        allowed_prefix = f"user_{current_user.id}/"
        if not rel_path.startswith(allowed_prefix):
            abort(403)
    root = current_app.config["UPLOAD_FOLDER"]
    directory = os.path.abspath(root)
    return send_from_directory(directory, rel_path, as_attachment=False)


@bp.get("/search")
@login_required
def search():
    q = (request.args.get("q") or "").strip()
    results = {"hostels": [], "rooms": [], "students": []}
    if q:
        results["hostels"] = (
            Hostel.query.filter(Hostel.name.ilike(f"%{q}%")).order_by(Hostel.name.asc()).limit(10).all()
        )
        results["rooms"] = (
            Room.query.filter(Room.room_number.ilike(f"%{q}%"))
            .order_by(Room.room_number.asc())
            .limit(10)
            .all()
        )
        if current_user.role in {Role.admin.value, Role.manager.value}:
            results["students"] = (
                User.query.filter(User.role == Role.student.value)
                .filter((User.name.ilike(f"%{q}%")) | (User.email.ilike(f"%{q}%")))
                .order_by(User.name.asc())
                .limit(10)
                .all()
            )

    return render_template("common/search.html", q=q, results=results)
