from __future__ import annotations

from flask import Flask

from .extensions import db
from .models import (
    Hostel,
    HostelManager,
    Profile,
    Role,
    Room,
    RoomCategory,
    User,
)


def register_cli(app: Flask) -> None:
    @app.cli.command("seed")
    def seed():
        """Seed database with minimal demo data."""
        admin = User.query.filter_by(email="admin@example.com").first()
        if not admin:
            admin = User(name="Admin", email="admin@example.com", role=Role.admin.value, phone="9999999999")
            admin.set_password("Admin@12345")
            db.session.add(admin)

        manager = User.query.filter_by(email="manager@example.com").first()
        if not manager:
            manager = User(
                name="Hostel Manager",
                email="manager@example.com",
                role=Role.manager.value,
                phone="8888888888",
            )
            manager.set_password("Manager@12345")
            db.session.add(manager)

        student = User.query.filter_by(email="student@example.com").first()
        if not student:
            student = User(
                name="Student",
                email="student@example.com",
                role=Role.student.value,
                phone="7777777777",
            )
            student.set_password("Student@12345")
            db.session.add(student)

        hostel = Hostel.query.filter_by(name="A-Block").first()
        if not hostel:
            hostel = Hostel(name="A-Block", location="Campus", total_rooms=10, description="Default hostel")
            db.session.add(hostel)

        category = RoomCategory.query.filter_by(name="Standard").first()
        if not category:
            category = RoomCategory(name="Standard", capacity=2, price=None)
            db.session.add(category)

        db.session.flush()

        hm = HostelManager.query.filter_by(user_id=manager.id).first()
        if not hm:
            db.session.add(HostelManager(user_id=manager.id, hostel_id=hostel.id))

        if not Profile.query.filter_by(user_id=student.id).first():
            db.session.add(Profile(user_id=student.id))

        if not Room.query.filter_by(hostel_id=hostel.id, room_number="101").first():
            db.session.add(
                Room(
                    hostel_id=hostel.id,
                    category_id=category.id,
                    room_number="101",
                    total_beds=2,
                    occupied_beds=0,
                    status="available",
                )
            )

        db.session.commit()
        print("Seed complete. Use admin@example.com / Admin@12345 etc.")
