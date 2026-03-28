from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import BooleanField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional


class HostelForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    location = StringField("Location", validators=[Optional(), Length(max=255)])
    total_rooms = IntegerField("Total rooms", validators=[DataRequired(), NumberRange(min=0, max=10000)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=5000)])
    submit = SubmitField("Save")


class RoomCategoryForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    capacity = IntegerField("Capacity", validators=[DataRequired(), NumberRange(min=1, max=50)])
    price = StringField("Price (optional)", validators=[Optional(), Length(max=30)])
    submit = SubmitField("Save")


class ManagerAssignmentForm(FlaskForm):
    manager_user_id = SelectField("Hostel manager (user)", coerce=int, validators=[DataRequired()])
    hostel_id = SelectField("Hostel", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Assign")


class ManagerForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    phone = StringField("Phone", validators=[Optional(), Length(max=30)])
    password = PasswordField("Password", validators=[Optional(), Length(min=6, max=128)])
    hostel_id = SelectField("Assign hostel (optional)", coerce=int, validators=[Optional()])
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save")
