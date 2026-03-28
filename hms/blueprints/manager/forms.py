from __future__ import annotations

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import IntegerField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Optional, NumberRange


class RoomForm(FlaskForm):
    hostel_id = SelectField("Hostel", coerce=int, validators=[DataRequired()])
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    room_number = StringField("Room number", validators=[DataRequired(), Length(max=50)])
    floor_no = IntegerField("Floor no", validators=[Optional(), NumberRange(min=-5, max=200)])
    total_beds = IntegerField("Total beds", validators=[DataRequired(), NumberRange(min=1, max=50)])
    status = SelectField(
        "Status",
        choices=[
            ("available", "available"),
            ("occupied", "occupied"),
            ("maintenance", "maintenance"),
            ("inactive", "inactive"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("Save")


class StudentForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    phone = StringField("Phone", validators=[Optional(), Length(max=30)])
    password = StringField("Temporary password", validators=[Optional(), Length(min=6, max=128)])
    submit = SubmitField("Save")


class AllocationForm(FlaskForm):
    student_id = IntegerField("Student user_id", validators=[DataRequired(), NumberRange(min=1)])
    room_id = IntegerField("Room id", validators=[DataRequired(), NumberRange(min=1)])
    submit = SubmitField("Assign")


class CsvUploadForm(FlaskForm):
    csv_file = FileField("CSV file", validators=[DataRequired(), FileAllowed(["csv"])])
    submit = SubmitField("Upload")
