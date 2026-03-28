from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user

from ...extensions import db
from ...models import Role, User
from .forms import LoginForm

bp = Blueprint("auth", __name__)


def _redirect_for_role(role: str):
    if role == Role.admin.value:
        return redirect(url_for("admin.dashboard"))
    if role == Role.manager.value:
        return redirect(url_for("manager.dashboard"))
    return redirect(url_for("student.dashboard"))


@bp.get("/login")
@bp.post("/login")
def login():
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if not user or not user.check_password(form.password.data):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html", form=form)
        if not getattr(user, "is_active", True):
            flash("Your account is deactivated. Please contact admin.", "warning")
            return render_template("auth/login.html", form=form)
        login_user(user, remember=True)
        flash("Welcome back!", "success")
        next_url = request.args.get("next")
        if next_url:
            return redirect(next_url)
        return _redirect_for_role(user.role)

    return render_template("auth/login.html", form=form)


@bp.post("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
        db.session.commit()
    flash("Logged out.", "info")
    return redirect(url_for("auth.login"))
