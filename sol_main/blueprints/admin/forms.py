from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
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
    image = FileField('Profile Picture', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only')
    ])
    submit = SubmitField('Save')


class ContactForm(FlaskForm):
    """One point of contact at a listing's business."""
    name = StringField('Name', validators=[DataRequired(), Length(max=100)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    email = StringField('Email', validators=[Optional(), Length(max=120)])
    visible = BooleanField('Show this contact to the public')
    submit = SubmitField('Save Contact')

    def validate(self, extra_validators=None):
        if not super().validate(extra_validators):
            return False
        if not (self.phone.data or '').strip() and not (self.email.data or '').strip():
            self.phone.errors.append('Give a phone number or an email address.')
            return False
        return True
