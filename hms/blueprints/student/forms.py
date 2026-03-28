from __future__ import annotations

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField, TimeField
from wtforms.validators import DataRequired, Length, Optional


class ProfileForm(FlaskForm):
    dob = DateField("Date of birth", validators=[Optional()])
    permanent_address = TextAreaField("Permanent address", validators=[Optional(), Length(max=2000)])
    current_address = TextAreaField("Current address", validators=[Optional(), Length(max=2000)])
    guardian_details = TextAreaField("Guardian details", validators=[Optional(), Length(max=2000)])
    emergency_contact = StringField("Emergency contact", validators=[Optional(), Length(max=30)])
    course = StringField("Course", validators=[Optional(), Length(max=120)])
    department = StringField("Department", validators=[Optional(), Length(max=120)])
    blood_group = StringField("Blood group", validators=[Optional(), Length(max=10)])
    health_problems = TextAreaField("Health problems", validators=[Optional(), Length(max=2000)])
    allergies = TextAreaField("Allergies", validators=[Optional(), Length(max=2000)])

    photo = FileField("Profile photo", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp"])])
    id_proof = FileField(
        "ID proof (file)",
        validators=[Optional(), FileAllowed(["pdf", "jpg", "jpeg", "png", "webp"])],
    )
    id_no = StringField("ID number", validators=[Optional(), Length(max=100)])

    submit = SubmitField("Save profile")


class OutingRequestForm(FlaskForm):
    request_type = SelectField(
        "Request type",
        choices=[("outing", "Outing"), ("nightout", "Night out")],
        validators=[DataRequired()],
    )
    date = DateField("From date", validators=[DataRequired()])
    time = TimeField("From time", validators=[DataRequired()])
    to_date = DateField("To date", validators=[DataRequired()])
    to_time = TimeField("To time", validators=[DataRequired()])
    reason = TextAreaField("Reason", validators=[DataRequired(), Length(min=5, max=2000)])
    submit = SubmitField("Submit request")
