from . import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import date

# Association table pro Many-to-Many
user_locations = db.Table(
    'user_locations',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('location_id', db.Integer, db.ForeignKey('location.id'), primary_key=True)
)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)  # <-- new!

    # Many-to-Many s Location
    locations = db.relationship('Location', secondary=user_locations,
                                backref=db.backref('users', lazy='dynamic'), lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    plu = db.Column(db.String(20), unique=True, nullable=False)


class LocationProduct(db.Model):  # Association model for extra field
    id = db.Column(db.Integer, primary_key=True)
    location_id = db.Column(db.Integer, db.ForeignKey('location.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    best_by = db.Column(db.Date, nullable=False)  # exp date per location-product

    __table_args__ = (db.UniqueConstraint('location_id', 'product_id'),)  # one per loc-prod

    # Relationships
    location_rel = db.relationship('Location', backref='location_products_rel')
    product_rel = db.relationship('Product', backref='location_products_rel')

class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    location = db.Column(db.String(100), unique=True, nullable=False)
    # New: products via association
    products = db.relationship('LocationProduct', backref='location', lazy='dynamic')