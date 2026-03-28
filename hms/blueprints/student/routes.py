from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ...extensions import db
from datetime import date as _date

from ...models import HostelManager, NightOutPolicy, OutingRequest, OutingStatus, Profile, Role, StudentRoomAllocation, User
from ...rbac import roles_required
from ...services.email_service import Email, send_email
from ...services.uploads import save_upload
from .forms import OutingRequestForm, ProfileForm

bp = Blueprint("student", __name__)


def _profile_completion(profile: Profile | None) -> int:
    if not profile:
        return 0
    fields = [
        profile.id_proof,
        profile.id_no,
        profile.photo,
        profile.dob,
        profile.permanent_address,
        profile.current_address,
        profile.guardian_details,
        profile.emergency_contact,
        profile.course,
        profile.department,
    ]
    filled = sum(1 for f in fields if f not in (None, "", []))
    return int((filled / len(fields)) * 100)


@bp.get("/dashboard")
@roles_required([Role.student, Role.admin])
def dashboard():
    profile = Profile.query.filter_by(user_id=current_user.id).first()
    completion = _profile_completion(profile)
    allocation = (
        StudentRoomAllocation.query.filter_by(student_id=current_user.id, status="active")
        .order_by(StudentRoomAllocation.allocated_at.desc())
        .first()
    )
    recent_outings = (
        OutingRequest.query.filter_by(student_id=current_user.id)
        .order_by(OutingRequest.created_at.desc())
        .limit(5)
        .all()
    )
    return render_template(
        "student/dashboard.html",
        completion=completion,
        allocation=allocation,
        recent_outings=recent_outings,
    )


@bp.get("/profile")
@bp.post("/profile")
@roles_required([Role.student, Role.manager, Role.admin])
def profile():
    profile = Profile.query.filter_by(user_id=current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()

    form = ProfileForm(obj=profile)
    if form.validate_on_submit():
        form.populate_obj(profile)

        if form.photo.data:
            stored = save_upload(form.photo.data, subdir=f"user_{current_user.id}", prefix="photo")
            profile.photo = stored.rel_path
        if form.id_proof.data:
            stored = save_upload(form.id_proof.data, subdir=f"user_{current_user.id}", prefix="id_proof")
            profile.id_proof = stored.rel_path

        db.session.commit()
        flash("Profile saved.", "success")
        return redirect(url_for("student.profile"))

    completion = _profile_completion(profile)
    return render_template("student/profile.html", form=form, completion=completion, profile=profile)


@bp.get("/outings")
@roles_required([Role.student, Role.admin])
def outings():
    items = (
        OutingRequest.query.filter_by(student_id=current_user.id)
        .order_by(OutingRequest.created_at.desc())
        .all()
    )
    return render_template("student/outings.html", items=items)


@bp.get("/outings/apply")
@bp.post("/outings/apply")
@roles_required([Role.student, Role.admin])
def apply_outing():
    form = OutingRequestForm()
    if form.validate_on_submit():
        if form.to_date.data < form.date.data:
            flash("To date cannot be before From date.", "danger")
            return render_template("student/outing_apply.html", form=form)

        allocation = StudentRoomAllocation.query.filter_by(student_id=current_user.id, status="active").first()
        hostel_id = allocation.room.hostel_id if allocation else None

        if form.request_type.data == "nightout":
            # Determine limit (hostel-specific > global > default=2)
            limit = 2
            gp = NightOutPolicy.query.filter_by(hostel_id=None).first()
            if gp:
                limit = int(gp.nightouts_per_month)
            if hostel_id:
                p = NightOutPolicy.query.filter_by(hostel_id=hostel_id).first()
                if p:
                    limit = int(p.nightouts_per_month)

            # Count approved nightouts for the month of From date
            month_start = _date(form.date.data.year, form.date.data.month, 1)
            if form.date.data.month == 12:
                month_end = _date(form.date.data.year + 1, 1, 1)
            else:
                month_end = _date(form.date.data.year, form.date.data.month + 1, 1)

            used = (
                OutingRequest.query.filter_by(student_id=current_user.id, request_type="nightout", status=OutingStatus.approved.value)
                .filter(OutingRequest.date >= month_start)
                .filter(OutingRequest.date < month_end)
                .count()
            )
            if used >= limit:
                flash(f"Night out limit reached for this month. Allowed: {limit}.", "warning")
                return redirect(url_for("student.outings"))

        o = OutingRequest(
            student_id=current_user.id,
            hostel_id=hostel_id,
            date=form.date.data,
            time=form.time.data,
            to_date=form.to_date.data,
            to_time=form.to_time.data,
            reason=form.reason.data,
            request_type=form.request_type.data,
            status=OutingStatus.pending.value,
        )
        db.session.add(o)
        db.session.commit()

        manager_emails: list[str] = []
        if allocation:
            hms = HostelManager.query.filter_by(hostel_id=allocation.room.hostel_id).all()
            manager_emails = [hm.user.email for hm in hms if hm.user and hm.user.email]
        if not manager_emails:
            manager_emails = [u.email for u in User.query.filter_by(role=Role.manager.value).all()]

        if manager_emails:
            send_email(
                Email(
                    to=manager_emails,
                    subject="New outing request",
                    body=(
                        f"Student: {current_user.name} ({current_user.email})\n"
                        f"Type: {o.request_type}\n"
                        f"From: {o.date} {o.time}\nTo: {o.to_date} {o.to_time}\n"
                        f"Reason: {o.reason}\n\n"
                        f"Review: {request.host_url.rstrip('/')}{url_for('manager.outing_requests')}"
                    ),
                )
            )

        flash("Request submitted.", "success")
        return redirect(url_for("student.outings"))

    return render_template("student/outing_apply.html", form=form)
