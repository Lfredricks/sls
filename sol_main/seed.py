"""
Seed the database with initial listings, sample points of contact and the admin user.
Usage:  python seed.py

Safe to re-run: db.create_all() adds any missing tables (e.g. `contact`) to an
existing database without touching existing ones, and each seeding step is
skipped if its data already exists.

Sample photos live in static/seed_pics/ and go through the same pipeline as an
admin upload (_save_image: resized, saved under a random name in UPLOAD_FOLDER),
so they can be replaced or deleted like any other listing photo.
"""
import os

from app import create_app
from blueprints.admin.routes import _save_image
from config import Config
from extensions import db
from models import AdminUser, Contact, Listing

CONTRACTORS = [
    {
        'name': 'ABC Contractors',
        'description': 'ABC Contractors has been serving the greater Seattle area for over 20 years. Specializing in residential and commercial builds.',
        'work_type': 'General Contractors',
        'phone': '(123) 456-7891',
        'email': 'contact@abccontractors.com',
    },
    {
        'name': 'Pacific Plumbing Co.',
        'description': 'Pacific Plumbing offers 24/7 emergency services for all your plumbing needs. Licensed and insured with over 15 years of experience.',
        'work_type': 'Plumbing',
        'phone': '(206) 555-1234',
        'email': 'info@pacificplumbing.com',
    },
    {
        'name': 'Summit Electrical',
        'description': 'Summit Electrical provides residential and commercial electrical services. From panel upgrades to full rewires, we do it all.',
        'work_type': 'Electrical',
        'phone': '(425) 555-9876',
        'email': 'service@summitelectrical.com',
    },
    {
        'name': 'Cascade Roofing',
        'description': 'Cascade Roofing specializes in roof installation, repair, and replacement. Free inspections and estimates available.',
        'work_type': 'Roofing',
        'phone': '(253) 555-4321',
        'email': 'hello@cascaderoofing.com',
    },
    {
        'name': 'Northwest Landscaping',
        'description': 'Northwest Landscaping transforms outdoor spaces with custom design, installation, and maintenance services year round.',
        'work_type': 'Landscaping',
        'phone': '(360) 555-6789',
        'email': 'info@nwlandscaping.com',
    },
]

VENDORS = [
    {
        'name': 'ABC Building Supply',
        'description': 'ABC Building Supply stocks everything from lumber to hardware for residential and commercial projects throughout the Seattle area.',
        'work_type': 'Building Materials',
        'phone': '(123) 456-7891',
        'email': 'contact@abcbuildingsupply.com',
    },
    {
        'name': 'Pacific Pipe & Fittings',
        'description': 'Pacific Pipe & Fittings supplies commercial and residential plumbing materials. Same-day availability on most standard stock.',
        'work_type': 'Plumbing Supplies',
        'phone': '(206) 555-1234',
        'email': 'info@pacificpipe.com',
    },
    {
        'name': 'Summit Electrical Supply',
        'description': 'Summit Electrical Supply carries a full line of electrical components, panels, and wiring for contractors and DIYers alike.',
        'work_type': 'Electrical Supplies',
        'phone': '(425) 555-9876',
        'email': 'service@summitelectricalsupply.com',
    },
    {
        'name': 'Cascade Roofing Materials',
        'description': 'Cascade Roofing Materials provides shingles, underlayment, flashing, and all accessory roofing products at competitive prices.',
        'work_type': 'Roofing Supplies',
        'phone': '(253) 555-4321',
        'email': 'hello@cascaderoofingmaterials.com',
    },
    {
        'name': 'Northwest Garden & Landscape',
        'description': 'Northwest Garden & Landscape supplies plants, soil, gravel, and hardscape materials for landscape contractors and homeowners.',
        'work_type': 'Landscaping Supplies',
        'phone': '(360) 555-6789',
        'email': 'info@nwgardenlandscape.com',
    },
]

# Sample points of contact, attached by listing name (only to the sample listings).
CONTACTS = [
    ('ABC Contractors', 'Jordan Reyes', '(123) 456-7800', 'jordan@abccontractors.com', True),
    ('ABC Contractors', 'Alex Kim', '(123) 456-7801', 'alex@abccontractors.com', True),
    ('ABC Contractors', 'Morgan Lee', '(123) 456-7802', None, False),
    ('ABC Building Supply', 'Sam Patel', '(123) 456-7900', 'sam@abcbuildingsupply.com', False),
]

# Sample photos, by listing name. Only given to sample listings that have no photo.
SEED_PICS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'seed_pics')
IMAGES = {
    'ABC Contractors': 'abc_contractors.jpg',
    'Pacific Plumbing Co.': 'pacific_plumbing.jpg',
    'Summit Electrical': 'summit_electrical.jpg',
    'Cascade Roofing': 'cascade_roofing.jpg',
    'Northwest Landscaping': 'nw_landscaping.jpg',
    'ABC Building Supply': 'abc_supply.jpg',
    'Pacific Pipe & Fittings': 'pacific_pipe.jpg',
    'Summit Electrical Supply': 'summit_supply.jpg',
    'Cascade Roofing Materials': 'cascade_materials.jpg',
    'Northwest Garden & Landscape': 'nw_garden.jpg',
}


def seed(config_class=Config):
    app = create_app(config_class)
    with app.app_context():
        db.create_all()

        if Listing.query.first() is None:
            for data in CONTRACTORS:
                db.session.add(Listing(category='contractor', **data))
            for data in VENDORS:
                db.session.add(Listing(category='vendor', **data))
            print("Seeded listings.")
        else:
            print("Listings already exist — skipping.")

        db.session.flush()  # so newly added listings can be found by name below

        added = 0
        for listing_name, filename in IMAGES.items():
            listing = Listing.query.filter_by(name=listing_name, image_filename=None).first()
            if listing is not None:
                listing.image_filename = _save_image(os.path.join(SEED_PICS_DIR, filename))
                added += 1
        print(f"Added sample photos to {added} listings." if added
              else "Sample listings already have photos — skipping.")

        if Contact.query.first() is None:
            added = 0
            for listing_name, name, phone, email, visible in CONTACTS:
                listing = Listing.query.filter_by(name=listing_name).first()
                if listing is not None:
                    db.session.add(Contact(listing=listing, name=name, phone=phone,
                                           email=email, visible=visible))
                    added += 1
            print(f"Seeded {added} sample points of contact.")
        else:
            print("Points of contact already exist — skipping.")

        if AdminUser.query.first() is None:
            admin = AdminUser(username='admin')
            admin.set_password('changeme')
            db.session.add(admin)
            print("Created admin user (username: admin, password: changeme). Change the password!")
        else:
            print("Admin user already exists — skipping.")

        db.session.commit()
        print("Done.")


if __name__ == '__main__':
    seed()
