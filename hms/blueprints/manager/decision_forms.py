from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length


class OutingDecisionForm(FlaskForm):
    comment = TextAreaField("Comment", validators=[DataRequired(), Length(min=2, max=2000)])
    approve = SubmitField("Approve")
    reject = SubmitField("Reject")

