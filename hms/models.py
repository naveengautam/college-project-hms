from __future__ import annotations

from datetime import datetime
from enum import Enum

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


class Role(str, Enum):
    admin = "admin"
    manager = "manager"
    student = "student"


class RoomStatus(str, Enum):
    available = "available"
    occupied = "occupied"
    maintenance = "maintenance"
    inactive = "inactive"


class OutingStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class AllocationStatus(str, Enum):
    active = "active"
    inactive = "inactive"


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class User(db.Model, UserMixin, TimestampMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)
    phone = db.Column(db.String(30))
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    profile = db.relationship("Profile", backref="user", uselist=False, lazy="joined")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def role_enum(self) -> Role:
        return Role(self.role)


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))


class Profile(db.Model, TimestampMixin):
    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)

    id_proof = db.Column(db.String(255))
    id_no = db.Column(db.String(100))
    photo = db.Column(db.String(255))
    dob = db.Column(db.Date)
    permanent_address = db.Column(db.Text)
    current_address = db.Column(db.Text)
    family_photo = db.Column(db.String(255))
    guardian_details = db.Column(db.Text)
    guardian_photo = db.Column(db.String(255))
    blood_group = db.Column(db.String(10))
    health_problems = db.Column(db.Text)
    allergies = db.Column(db.Text)
    additional_courses = db.Column(db.Text)
    mothers_name = db.Column(db.String(120))
    fathers_name = db.Column(db.String(120))
    emergency_contact = db.Column(db.String(30))
    course = db.Column(db.String(120))
    department = db.Column(db.String(120))


class Hostel(db.Model, TimestampMixin):
    __tablename__ = "hostels"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    location = db.Column(db.String(255))
    total_rooms = db.Column(db.Integer, default=0, nullable=False)
    description = db.Column(db.Text)


class HostelManager(db.Model, TimestampMixin):
    __tablename__ = "hostel_managers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id"), nullable=False)

    user = db.relationship("User", foreign_keys=[user_id], lazy="joined")
    hostel = db.relationship("Hostel", foreign_keys=[hostel_id], lazy="joined")


class RoomCategory(db.Model, TimestampMixin):
    __tablename__ = "room_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Numeric(10, 2))


class Room(db.Model, TimestampMixin):
    __tablename__ = "rooms"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("room_categories.id"), nullable=False)

    room_number = db.Column(db.String(50), nullable=False)
    floor_no = db.Column(db.Integer)
    total_beds = db.Column(db.Integer, nullable=False)
    occupied_beds = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(db.String(20), default=RoomStatus.available.value, nullable=False)

    hostel = db.relationship("Hostel", foreign_keys=[hostel_id], lazy="joined")
    category = db.relationship("RoomCategory", foreign_keys=[category_id], lazy="joined")

    __table_args__ = (db.UniqueConstraint("hostel_id", "room_number", name="uq_room_hostel_roomno"),)

    @property
    def available_beds(self) -> int:
        return max(0, (self.total_beds or 0) - (self.occupied_beds or 0))


class StudentRoomAllocation(db.Model):
    __tablename__ = "student_room_allocations"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False, index=True)
    allocated_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    deallocated_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default=AllocationStatus.active.value, nullable=False)

    student = db.relationship("User", foreign_keys=[student_id], lazy="joined")
    room = db.relationship("Room", foreign_keys=[room_id], lazy="joined")


class OutingRequest(db.Model, TimestampMixin):
    __tablename__ = "outing_requests"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id"), index=True)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    to_date = db.Column(db.Date)
    to_time = db.Column(db.Time)
    reason = db.Column(db.Text, nullable=False)
    request_type = db.Column(db.String(20), default="outing", nullable=False)  # outing|nightout
    status = db.Column(db.String(20), default=OutingStatus.pending.value, nullable=False)
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    decision_comment = db.Column(db.Text)
    decided_at = db.Column(db.DateTime)

    student = db.relationship("User", foreign_keys=[student_id], lazy="joined")
    approver = db.relationship("User", foreign_keys=[approved_by], lazy="joined")
    hostel = db.relationship("Hostel", foreign_keys=[hostel_id], lazy="joined")


class NightOutPolicy(db.Model, TimestampMixin):
    __tablename__ = "nightout_policies"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id"), unique=True)
    nightouts_per_month = db.Column(db.Integer, nullable=False, default=2)

    hostel = db.relationship("Hostel", foreign_keys=[hostel_id], lazy="joined")
