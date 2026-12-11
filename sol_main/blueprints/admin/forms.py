from flask_wtf import FlaskForm
from wtforms import (BooleanField, PasswordField, SelectField, StringField,
                     SubmitField, TextAreaField)
from wtforms.validators import DataRequired, Length, Optional, URL


class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Log In')


class ListingForm(FlaskForm):
    name = StringField('Business Name', validators=[DataRequired(), Length(max=100)])
    category = SelectField('Category', choices=[
        ('contractor', 'Contractor'),
        ('vendor', 'Vendor'),
    ], validators=[DataRequired()])
    work_type = StringField('Work Type', validators=[DataRequired(), Length(max=50)])
    description = TextAreaField('Description', validators=[DataRequired()])
    phone = StringField('Phone', validators=[DataRequired(), Length(max=20)])
    email = StringField('Email', validators=[DataRequired(), Length(max=120)])
    website = StringField('Website', validators=[Optional(), URL(), Length(max=200)])

    # Optional point of contact
    poc_name = StringField('Contact Name', validators=[Optional(), Length(max=100)])
    poc_phone = StringField('Contact Phone', validators=[Optional(), Length(max=20)])
    poc_email = StringField('Contact Email', validators=[Optional(), Length(max=120)])
    poc_visible = BooleanField('Show point of contact to the public')

    submit = SubmitField('Save')

    def validate(self, extra_validators=None):
        if not super().validate(extra_validators):
            return False
        name = (self.poc_name.data or '').strip()
        phone = (self.poc_phone.data or '').strip()
        email = (self.poc_email.data or '').strip()
        ok = True
        if (phone or email) and not name:
            self.poc_name.errors.append('A contact name is required when a contact phone or email is given.')
            ok = False
        if self.poc_visible.data and not (name or phone or email):
            self.poc_visible.errors.append('Add point of contact details before making them visible.')
            ok = False
        return ok
