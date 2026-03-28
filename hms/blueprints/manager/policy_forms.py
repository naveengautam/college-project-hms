from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import IntegerField, SubmitField
from wtforms.validators import DataRequired, NumberRange


class NightOutPolicyForm(FlaskForm):
    nightouts_per_month = IntegerField(
        "Night outs allowed per month",
        validators=[DataRequired(), NumberRange(min=0, max=31)],
    )
    submit = SubmitField("Save")

