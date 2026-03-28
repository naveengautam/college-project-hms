from __future__ import annotations

import csv
import io
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ...extensions import db
from ...models import (
    Hostel,
    HostelManager,
    NightOutPolicy,
    OutingRequest,
    OutingStatus,
    Role,
    Room,
    RoomCategory,
    StudentRoomAllocation,
    User,
)
from ...rbac import roles_required
from ...services.email_service import Email, send_email
from .forms import AllocationForm, CsvUploadForm, RoomForm, StudentForm
from .decision_forms import OutingDecisionForm
from .policy_forms import NightOutPolicyForm

bp = Blueprint("manager", __name__)


def _manager_hostel_id() -> int | None:
    hm = HostelManager.query.filter_by(user_id=current_user.id).first()
    return hm.hostel_id if hm else None


def _scoped_hostel_ids() -> list[int]:
    if current_user.role == Role.admin.value:
        return [h.id for h in Hostel.query.all()]
    hid = _manager_hostel_id()
    return [hid] if hid else []


@bp.get("/dashboard")
@roles_required([Role.manager, Role.admin])
def dashboard():
    hostel_id = _manager_hostel_id()

    room_q = Room.query
    student_q = User.query.filter_by(role=Role.student.value)
    alloc_q = StudentRoomAllocation.query.filter_by(status="active")
    outing_q = OutingRequest.query.filter_by(status="pending")

    if current_user.role == Role.manager.value and hostel_id:
        room_q = room_q.filter_by(hostel_id=hostel_id)
        alloc_q = alloc_q.join(Room, StudentRoomAllocation.room_id == Room.id).filter(Room.hostel_id == hostel_id)

    total_rooms = room_q.count()
    occupied_rooms = room_q.filter(Room.occupied_beds >= Room.total_beds).count()
    available_seats = sum(r.available_beds for r in room_q.all())
    total_students = student_q.count()
    active_allocations = alloc_q.count()
    pending_outings = outing_q.count()

    return render_template(
        "manager/dashboard.html",
        cards={
            "Total rooms": total_rooms,
            "Occupied rooms": occupied_rooms,
            "Available seats": available_seats,
            "Total students": total_students,
            "Active allocations": active_allocations,
            "Pending outings": pending_outings,
        },
    )


@bp.get("/nightout-policy")
@bp.post("/nightout-policy")
@roles_required([Role.manager, Role.admin])
def nightout_policy():
    hostel_id = _manager_hostel_id() if current_user.role == Role.manager.value else None
    policy = NightOutPolicy.query.filter_by(hostel_id=hostel_id).first()
    if not policy:
        policy = NightOutPolicy(hostel_id=hostel_id, nightouts_per_month=2)
        db.session.add(policy)
        db.session.commit()

    form = NightOutPolicyForm(obj=policy)
    if form.validate_on_submit():
        policy.nightouts_per_month = form.nightouts_per_month.data
        db.session.commit()
        flash("Night out policy updated.", "success")
        return redirect(url_for("manager.nightout_policy"))

    title = "Global night out policy" if current_user.role == Role.admin.value else "Night out policy (your hostel)"
    return render_template("manager/nightout_policy.html", form=form, title=title)


@bp.get("/rooms")
@roles_required([Role.manager, Role.admin])
def rooms():
    hostel_ids = _scoped_hostel_ids()
    q = Room.query
    if current_user.role == Role.manager.value and hostel_ids:
        q = q.filter(Room.hostel_id.in_(hostel_ids))
    items = q.order_by(Room.hostel_id.asc(), Room.room_number.asc()).all()
    return render_template("manager/rooms_list.html", items=items)


@bp.get("/rooms/new")
@bp.post("/rooms/new")
@roles_required([Role.manager, Role.admin])
def rooms_new():
    hostel_ids = _scoped_hostel_ids()
    hostels = Hostel.query.filter(Hostel.id.in_(hostel_ids)).all() if hostel_ids else []
    categories = RoomCategory.query.order_by(RoomCategory.name.asc()).all()
    form = RoomForm()
    form.hostel_id.choices = [(h.id, h.name) for h in hostels] if hostels else [(h.id, h.name) for h in Hostel.query.all()]
    form.category_id.choices = [(c.id, c.name) for c in categories]

    if form.validate_on_submit():
        room = Room(
            hostel_id=form.hostel_id.data,
            category_id=form.category_id.data,
            room_number=form.room_number.data.strip(),
            floor_no=form.floor_no.data,
            total_beds=form.total_beds.data,
            occupied_beds=0,
            status=form.status.data,
        )
        db.session.add(room)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash("Could not create room (check duplicates/constraints).", "danger")
            return render_template("manager/rooms_form.html", form=form, mode="new")
        flash("Room created.", "success")
        return redirect(url_for("manager.rooms"))

    return render_template("manager/rooms_form.html", form=form, mode="new")


@bp.get("/rooms/<int:room_id>/edit")
@bp.post("/rooms/<int:room_id>/edit")
@roles_required([Role.manager, Role.admin])
def rooms_edit(room_id: int):
    room = Room.query.get_or_404(room_id)
    if current_user.role == Role.manager.value:
        allowed = _scoped_hostel_ids()
        if allowed and room.hostel_id not in allowed:
            return ("Forbidden", 403)

    categories = RoomCategory.query.order_by(RoomCategory.name.asc()).all()
    hostels = Hostel.query.order_by(Hostel.name.asc()).all()
    form = RoomForm(obj=room)
    form.hostel_id.choices = [(h.id, h.name) for h in hostels]
    form.category_id.choices = [(c.id, c.name) for c in categories]

    if form.validate_on_submit():
        room.hostel_id = form.hostel_id.data
        room.category_id = form.category_id.data
        room.room_number = form.room_number.data.strip()
        room.floor_no = form.floor_no.data
        room.total_beds = form.total_beds.data
        room.status = form.status.data
        if room.occupied_beds > room.total_beds:
            room.occupied_beds = room.total_beds
        db.session.commit()
        flash("Room updated.", "success")
        return redirect(url_for("manager.rooms"))

    return render_template("manager/rooms_form.html", form=form, mode="edit", room=room)


@bp.post("/rooms/<int:room_id>/delete")
@roles_required([Role.manager, Role.admin])
def rooms_delete(room_id: int):
    room = Room.query.get_or_404(room_id)
    if current_user.role == Role.manager.value:
        allowed = _scoped_hostel_ids()
        if allowed and room.hostel_id not in allowed:
            return ("Forbidden", 403)
    db.session.delete(room)
    db.session.commit()
    flash("Room deleted.", "info")
    return redirect(url_for("manager.rooms"))


@bp.get("/students")
@roles_required([Role.manager, Role.admin])
def students():
    items = User.query.filter_by(role=Role.student.value).order_by(User.created_at.desc()).all()
    return render_template("manager/students_list.html", items=items)


@bp.get("/students/new")
@bp.post("/students/new")
@roles_required([Role.manager, Role.admin])
def students_new():
    form = StudentForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "danger")
            return render_template("manager/students_form.html", form=form, mode="new")
        u = User(name=form.name.data.strip(), email=email, role=Role.student.value, phone=form.phone.data.strip() if form.phone.data else None)
        u.set_password(form.password.data or "Student@12345")
        db.session.add(u)
        db.session.commit()
        flash("Student created.", "success")
        return redirect(url_for("manager.students"))
    return render_template("manager/students_form.html", form=form, mode="new")


@bp.get("/students/<int:user_id>/edit")
@bp.post("/students/<int:user_id>/edit")
@roles_required([Role.manager, Role.admin])
def students_edit(user_id: int):
    u = User.query.get_or_404(user_id)
    if u.role != Role.student.value:
        return ("Not found", 404)
    form = StudentForm(obj=u)
    if form.validate_on_submit():
        new_email = form.email.data.lower().strip()
        if new_email != u.email and User.query.filter_by(email=new_email).first():
            flash("Email already exists.", "danger")
            return render_template("manager/students_form.html", form=form, mode="edit", student=u)
        u.name = form.name.data.strip()
        u.email = new_email
        u.phone = form.phone.data.strip() if form.phone.data else None
        if form.password.data:
            u.set_password(form.password.data)
        db.session.commit()
        flash("Student updated.", "success")
        return redirect(url_for("manager.students"))
    return render_template("manager/students_form.html", form=form, mode="edit", student=u)


@bp.post("/students/<int:user_id>/delete")
@roles_required([Role.manager, Role.admin])
def students_delete(user_id: int):
    u = User.query.get_or_404(user_id)
    if u.role != Role.student.value:
        return ("Not found", 404)
    db.session.delete(u)
    db.session.commit()
    flash("Student deleted.", "info")
    return redirect(url_for("manager.students"))


@bp.get("/students/bulk-upload")
@bp.post("/students/bulk-upload")
@roles_required([Role.manager, Role.admin])
def students_bulk_upload():
    form = CsvUploadForm()
    if form.validate_on_submit():
        file = form.csv_file.data
        text = file.stream.read().decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        created = 0
        skipped = 0
        for row in reader:
            email = (row.get("email") or "").lower().strip()
            name = (row.get("name") or "").strip()
            phone = (row.get("phone") or "").strip()
            password = (row.get("password") or "").strip() or "Student@12345"
            if not email or not name:
                skipped += 1
                continue
            if User.query.filter_by(email=email).first():
                skipped += 1
                continue
            u = User(name=name, email=email, role=Role.student.value, phone=phone or None)
            u.set_password(password)
            db.session.add(u)
            created += 1
        db.session.commit()
        flash(f"Bulk upload complete. Created: {created}, skipped: {skipped}.", "success")
        return redirect(url_for("manager.students"))
    return render_template("manager/students_bulk_upload.html", form=form)


@bp.get("/allocations")
@roles_required([Role.manager, Role.admin])
def allocations():
    hostel_ids = _scoped_hostel_ids()
    q = StudentRoomAllocation.query.order_by(StudentRoomAllocation.allocated_at.desc())
    if current_user.role == Role.manager.value and hostel_ids:
        q = q.join(Room, StudentRoomAllocation.room_id == Room.id).filter(Room.hostel_id.in_(hostel_ids))
    items = q.all()
    return render_template("manager/allocations_list.html", items=items)


@bp.get("/allocations/new")
@bp.post("/allocations/new")
@roles_required([Role.manager, Role.admin])
def allocations_new():
    hostel_ids = _scoped_hostel_ids()
    allowed_rooms = Room.query
    if current_user.role == Role.manager.value and hostel_ids:
        allowed_rooms = allowed_rooms.filter(Room.hostel_id.in_(hostel_ids))
    rooms = allowed_rooms.order_by(Room.hostel_id.asc(), Room.room_number.asc()).all()
    students = User.query.filter_by(role=Role.student.value).order_by(User.name.asc()).all()

    form = AllocationForm()
    if request.method == "GET":
        # prefill for convenience
        if rooms:
            form.room_id.data = rooms[0].id
        if students:
            form.student_id.data = students[0].id

    if form.validate_on_submit():
        student = User.query.get_or_404(form.student_id.data)
        if student.role != Role.student.value:
            flash("Selected user is not a student.", "danger")
            return render_template("manager/allocations_form.html", form=form, rooms=rooms, students=students)
        room = Room.query.get_or_404(form.room_id.data)
        if current_user.role == Role.manager.value and hostel_ids and room.hostel_id not in hostel_ids:
            return ("Forbidden", 403)
        if room.available_beds <= 0:
            flash("No available beds in this room.", "danger")
            return render_template("manager/allocations_form.html", form=form, rooms=rooms, students=students)

        existing = StudentRoomAllocation.query.filter_by(student_id=student.id, status="active").first()
        if existing:
            flash("Student already has an active allocation. Deassign first.", "warning")
            return redirect(url_for("manager.allocations"))

        alloc = StudentRoomAllocation(student_id=student.id, room_id=room.id, status="active")
        room.occupied_beds += 1
        db.session.add(alloc)
        db.session.commit()

        send_email(
            Email(
                to=[student.email],
                subject="Room allocation update",
                body=(
                    f"Hello {student.name},\n\n"
                    f"You have been allocated room {room.room_number} in hostel {room.hostel.name}.\n"
                    f"Category: {room.category.name}\n"
                    f"Allocated at: {alloc.allocated_at}\n"
                ),
            )
        )
        flash("Allocation created and student notified.", "success")
        return redirect(url_for("manager.allocations"))

    return render_template("manager/allocations_form.html", form=form, rooms=rooms, students=students)


@bp.post("/allocations/<int:alloc_id>/deassign")
@roles_required([Role.manager, Role.admin])
def allocations_deassign(alloc_id: int):
    alloc = StudentRoomAllocation.query.get_or_404(alloc_id)
    if alloc.status != "active":
        flash("Allocation already inactive.", "warning")
        return redirect(url_for("manager.allocations"))

    hostel_ids = _scoped_hostel_ids()
    if current_user.role == Role.manager.value and hostel_ids and alloc.room.hostel_id not in hostel_ids:
        return ("Forbidden", 403)

    alloc.status = "inactive"
    alloc.deallocated_at = datetime.utcnow()
    alloc.room.occupied_beds = max(0, (alloc.room.occupied_beds or 0) - 1)
    db.session.commit()
    flash("Student deassigned from room.", "info")
    return redirect(url_for("manager.allocations"))


@bp.get("/outings")
@roles_required([Role.manager, Role.admin])
def outing_requests():
    hostel_ids = _scoped_hostel_ids()
    q = OutingRequest.query.filter_by(status=OutingStatus.pending.value).order_by(OutingRequest.created_at.desc())
    if current_user.role == Role.manager.value and hostel_ids:
        # Prefer request.hostel_id (set at submission time). Fallback to allocation join for legacy rows.
        q = q.filter(
            (OutingRequest.hostel_id.in_(hostel_ids))
            | (
                (OutingRequest.hostel_id.is_(None))
                & (OutingRequest.student_id.in_(
                    db.session.query(StudentRoomAllocation.student_id)
                    .join(Room, StudentRoomAllocation.room_id == Room.id)
                    .filter(StudentRoomAllocation.status == "active")
                    .filter(Room.hostel_id.in_(hostel_ids))
                ))
            )
        )
    items = q.all()
    return render_template("manager/outings_list.html", items=items)


@bp.get("/outings/<int:outing_id>/decide")
@bp.post("/outings/<int:outing_id>/decide")
@roles_required([Role.manager, Role.admin])
def outings_decide(outing_id: int):
    o = OutingRequest.query.get_or_404(outing_id)

    # Manager can only decide for their hostel (if hostel_id is known).
    hostel_ids = _scoped_hostel_ids()
    if current_user.role == Role.manager.value and hostel_ids and o.hostel_id and o.hostel_id not in hostel_ids:
        return ("Forbidden", 403)

    form = OutingDecisionForm()
    if form.validate_on_submit():
        o.decision_comment = form.comment.data.strip()
        o.approved_by = current_user.id
        o.decided_at = datetime.utcnow()
        if form.approve.data:
            o.status = OutingStatus.approved.value
            subject = "Request approved"
            status_txt = "approved"
            flash("Request approved and student notified.", "success")
        else:
            o.status = OutingStatus.rejected.value
            subject = "Request rejected"
            status_txt = "rejected"
            flash("Request rejected and student notified.", "info")
        db.session.commit()

        send_email(
            Email(
                to=[o.student.email],
                subject=subject,
                body=(
                    f"Your {o.request_type} request was {status_txt}.\n\n"
                    f"From: {o.date} {o.time}\n"
                    f"To: {o.to_date} {o.to_time}\n\n"
                    f"Comment: {o.decision_comment}\n"
                ),
            )
        )
        return redirect(url_for("manager.outing_requests"))

    return render_template("manager/outings_decide.html", o=o, form=form)
