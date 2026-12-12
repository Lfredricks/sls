from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


class Listing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(20), nullable=False)  # 'contractor' or 'vendor'
    work_type = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    website = db.Column(db.String(200), nullable=True)
    image_filename = db.Column(db.String(200), nullable=True)
    date_added = db.Column(db.DateTime, default=datetime.utcnow)

    # Points of contact, oldest first. Deleting a listing deletes its contacts.
    contacts = db.relationship('Contact', backref='listing', lazy=True,
                               order_by='Contact.id', cascade='all, delete-orphan')

    @property
    def visible_contacts(self):
        """Contacts the public may see."""
        return [c for c in self.contacts if c.visible]

    def __repr__(self):
        return f"Listing('{self.name}', '{self.category}', '{self.work_type}')"


class Contact(db.Model):
    """A point of contact at a listing's business. Hidden from the public unless visible."""
    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey('listing.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    visible = db.Column(db.Boolean, nullable=False, default=False)

    def __repr__(self):
        return f"Contact('{self.name}', visible={self.visible})"


class AdminUser(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"AdminUser('{self.username}')"


def distinct_work_types(category):
    """Sorted, de-duplicated work types used by listings in one category."""
    rows = (db.session.query(Listing.work_type)
            .filter_by(category=category)
            .distinct()
            .order_by(Listing.work_type)
            .all())
    return [row[0] for row in rows]
