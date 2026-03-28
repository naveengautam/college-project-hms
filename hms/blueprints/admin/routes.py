from __future__ import annotations

from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ...extensions import db
from ...models import Hostel, HostelManager, Room, RoomCategory, Role, User
from ...rbac import roles_required
from .forms import HostelForm, ManagerAssignmentForm, ManagerForm, RoomCategoryForm

bp = Blueprint("admin", __name__)


@bp.get("/dashboard")
@roles_required([Role.admin])
def dashboard():
    total_students = User.query.filter_by(role=Role.student.value).count()
    total_managers = User.query.filter_by(role=Role.manager.value).count()
    total_hostels = Hostel.query.count()
    total_rooms = Room.query.count()
    manager_assignments = HostelManager.query.count()
    return render_template(
        "admin/dashboard.html",
        cards={
            "Total hostels": total_hostels,
            "Total rooms": total_rooms,
            "Total students": total_students,
            "Total managers": total_managers,
            "Manager assignments": manager_assignments,
        },
    )


@bp.get("/hostels")
@roles_required([Role.admin])
def hostels():
    items = Hostel.query.order_by(Hostel.name.asc()).all()
    return render_template("admin/hostels_list.html", items=items)


@bp.get("/hostels/new")
@bp.post("/hostels/new")
@roles_required([Role.admin])
def hostels_new():
    form = HostelForm()
    if form.validate_on_submit():
        h = Hostel(
            name=form.name.data.strip(),
            location=form.location.data.strip() if form.location.data else None,
            total_rooms=form.total_rooms.data or 0,
            description=form.description.data.strip() if form.description.data else None,
        )
        db.session.add(h)
        db.session.commit()
        flash("Hostel created.", "success")
        return redirect(url_for("admin.hostels"))
    return render_template("admin/hostels_form.html", form=form, mode="new")


@bp.get("/hostels/<int:hostel_id>/edit")
@bp.post("/hostels/<int:hostel_id>/edit")
@roles_required([Role.admin])
def hostels_edit(hostel_id: int):
    h = Hostel.query.get_or_404(hostel_id)
    form = HostelForm(obj=h)
    if form.validate_on_submit():
        h.name = form.name.data.strip()
        h.location = form.location.data.strip() if form.location.data else None
        h.total_rooms = form.total_rooms.data or 0
        h.description = form.description.data.strip() if form.description.data else None
        db.session.commit()
        flash("Hostel updated.", "success")
        return redirect(url_for("admin.hostels"))
    return render_template("admin/hostels_form.html", form=form, mode="edit", hostel=h)


@bp.post("/hostels/<int:hostel_id>/delete")
@roles_required([Role.admin])
def hostels_delete(hostel_id: int):
    h = Hostel.query.get_or_404(hostel_id)
    db.session.delete(h)
    db.session.commit()
    flash("Hostel deleted.", "info")
    return redirect(url_for("admin.hostels"))


@bp.get("/categories")
@roles_required([Role.admin])
def categories():
    items = RoomCategory.query.order_by(RoomCategory.name.asc()).all()
    return render_template("admin/categories_list.html", items=items)


@bp.get("/categories/new")
@bp.post("/categories/new")
@roles_required([Role.admin])
def categories_new():
    form = RoomCategoryForm()
    if form.validate_on_submit():
        price_val = None
        if form.price.data:
            try:
                price_val = Decimal(form.price.data.strip())
            except (InvalidOperation, ValueError):
                flash("Invalid price format.", "danger")
                return render_template("admin/categories_form.html", form=form, mode="new")
        c = RoomCategory(name=form.name.data.strip(), capacity=form.capacity.data, price=price_val)
        db.session.add(c)
        db.session.commit()
        flash("Category created.", "success")
        return redirect(url_for("admin.categories"))
    return render_template("admin/categories_form.html", form=form, mode="new")


@bp.get("/categories/<int:category_id>/edit")
@bp.post("/categories/<int:category_id>/edit")
@roles_required([Role.admin])
def categories_edit(category_id: int):
    c = RoomCategory.query.get_or_404(category_id)
    form = RoomCategoryForm(obj=c)
    if form.validate_on_submit():
        c.name = form.name.data.strip()
        c.capacity = form.capacity.data
        price_val = None
        if form.price.data:
            try:
                price_val = Decimal(form.price.data.strip())
            except (InvalidOperation, ValueError):
                flash("Invalid price format.", "danger")
                return render_template("admin/categories_form.html", form=form, mode="edit", category=c)
        c.price = price_val
        db.session.commit()
        flash("Category updated.", "success")
        return redirect(url_for("admin.categories"))
    if c.price is not None and not form.price.data:
        form.price.data = str(c.price)
    return render_template("admin/categories_form.html", form=form, mode="edit", category=c)


@bp.post("/categories/<int:category_id>/delete")
@roles_required([Role.admin])
def categories_delete(category_id: int):
    c = RoomCategory.query.get_or_404(category_id)
    db.session.delete(c)
    db.session.commit()
    flash("Category deleted.", "info")
    return redirect(url_for("admin.categories"))


@bp.get("/manager-assignments")
@bp.post("/manager-assignments")
@roles_required([Role.admin])
def manager_assignments():
    assignments = HostelManager.query.order_by(HostelManager.created_at.desc()).all()
    form = ManagerAssignmentForm()
    managers = User.query.filter_by(role=Role.manager.value).order_by(User.name.asc()).all()
    hostels = Hostel.query.order_by(Hostel.name.asc()).all()
    form.manager_user_id.choices = [(m.id, f"{m.name} ({m.email})") for m in managers]
    form.hostel_id.choices = [(h.id, h.name) for h in hostels]

    if form.validate_on_submit():
        existing = HostelManager.query.filter_by(user_id=form.manager_user_id.data).first()
        if existing:
            existing.hostel_id = form.hostel_id.data
            flash("Manager reassigned to hostel.", "success")
        else:
            db.session.add(HostelManager(user_id=form.manager_user_id.data, hostel_id=form.hostel_id.data))
            flash("Manager assigned to hostel.", "success")
        db.session.commit()
        return redirect(url_for("admin.manager_assignments"))

    return render_template("admin/manager_assignments.html", items=assignments, form=form)


@bp.post("/manager-assignments/<int:assignment_id>/delete")
@roles_required([Role.admin])
def manager_assignments_delete(assignment_id: int):
    a = HostelManager.query.get_or_404(assignment_id)
    db.session.delete(a)
    db.session.commit()
    flash("Assignment removed.", "info")
    return redirect(url_for("admin.manager_assignments"))


@bp.get("/managers")
@roles_required([Role.admin])
def managers():
    items = User.query.filter_by(role=Role.manager.value).order_by(User.created_at.desc()).all()
    return render_template("admin/managers_list.html", items=items)


@bp.get("/managers/new")
@bp.post("/managers/new")
@roles_required([Role.admin])
def managers_new():
    form = ManagerForm()
    hostels = Hostel.query.order_by(Hostel.name.asc()).all()
    form.hostel_id.choices = [(0, "— Not assigned —")] + [(h.id, h.name) for h in hostels]

    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "danger")
            return render_template("admin/managers_form.html", form=form, mode="new")
        if not form.password.data:
            flash("Password is required for new manager.", "danger")
            return render_template("admin/managers_form.html", form=form, mode="new")

        u = User(
            name=form.name.data.strip(),
            email=email,
            role=Role.manager.value,
            phone=form.phone.data.strip() if form.phone.data else None,
            is_active=True,
        )
        u.set_password(form.password.data)
        db.session.add(u)
        db.session.flush()

        if form.hostel_id.data and form.hostel_id.data != 0:
            db.session.add(HostelManager(user_id=u.id, hostel_id=form.hostel_id.data))

        db.session.commit()
        flash("Manager created.", "success")
        return redirect(url_for("admin.managers"))

    return render_template("admin/managers_form.html", form=form, mode="new")


@bp.get("/managers/<int:user_id>/edit")
@bp.post("/managers/<int:user_id>/edit")
@roles_required([Role.admin])
def managers_edit(user_id: int):
    u = User.query.get_or_404(user_id)
    if u.role != Role.manager.value:
        return ("Not found", 404)

    hostels = Hostel.query.order_by(Hostel.name.asc()).all()
    hm = HostelManager.query.filter_by(user_id=u.id).first()

    form = ManagerForm(obj=u)
    form.hostel_id.choices = [(0, "— Not assigned —")] + [(h.id, h.name) for h in hostels]
    if request.method == "GET":
        form.hostel_id.data = hm.hostel_id if hm else 0

    if form.validate_on_submit():
        new_email = form.email.data.lower().strip()
        if new_email != u.email and User.query.filter_by(email=new_email).first():
            flash("Email already exists.", "danger")
            return render_template("admin/managers_form.html", form=form, mode="edit", manager=u)

        u.name = form.name.data.strip()
        u.email = new_email
        u.phone = form.phone.data.strip() if form.phone.data else None
        u.is_active = bool(form.is_active.data)
        if form.password.data:
            u.set_password(form.password.data)

        # assignment upsert
        if form.hostel_id.data and form.hostel_id.data != 0:
            if hm:
                hm.hostel_id = form.hostel_id.data
            else:
                db.session.add(HostelManager(user_id=u.id, hostel_id=form.hostel_id.data))
        else:
            if hm:
                db.session.delete(hm)

        db.session.commit()
        flash("Manager updated.", "success")
        return redirect(url_for("admin.managers"))

    return render_template("admin/managers_form.html", form=form, mode="edit", manager=u)


@bp.post("/managers/<int:user_id>/deactivate")
@roles_required([Role.admin])
def managers_deactivate(user_id: int):
    u = User.query.get_or_404(user_id)
    if u.role != Role.manager.value:
        return ("Not found", 404)
    u.is_active = False
    db.session.commit()
    flash("Manager deactivated.", "info")
    return redirect(url_for("admin.managers"))


@bp.post("/managers/<int:user_id>/reactivate")
@roles_required([Role.admin])
def managers_reactivate(user_id: int):
    u = User.query.get_or_404(user_id)
    if u.role != Role.manager.value:
        return ("Not found", 404)
    u.is_active = True
    db.session.commit()
    flash("Manager reactivated.", "success")
    return redirect(url_for("admin.managers"))
