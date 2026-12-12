"""seed.py: fresh seeding, re-running against an existing DB, and sample photos."""
import os

import pytest
from PIL import Image

import seed as seed_module
from app import create_app
from config import TestConfig
from extensions import db
from models import AdminUser, Contact, Listing


@pytest.fixture
def seed_config(tmp_path):
    """A file-backed DB (so separate seed() runs share it) and a temp upload folder."""
    class _Config(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{(tmp_path / 'seed.db').as_posix()}"
        UPLOAD_FOLDER = str(tmp_path / 'profile_pics')
    return _Config


def _state(config):
    app = create_app(config)
    with app.app_context():
        listings = Listing.query.order_by(Listing.id).all()
        return dict(
            listings=len(listings),
            images={l.name: l.image_filename for l in listings},
            contacts=Contact.query.count(),
            admins=AdminUser.query.count(),
        )


def _uploaded(config):
    folder = config.UPLOAD_FOLDER
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def test_every_sample_photo_file_exists():
    for filename in seed_module.IMAGES.values():
        assert os.path.isfile(os.path.join(seed_module.SEED_PICS_DIR, filename))


def test_every_sample_listing_has_a_photo_mapping():
    names = {d['name'] for d in seed_module.CONTRACTORS + seed_module.VENDORS}
    assert names == set(seed_module.IMAGES)


def test_fresh_seed_gives_every_listing_an_uploaded_photo(seed_config):
    seed_module.seed(seed_config)
    state = _state(seed_config)
    assert state['listings'] == 10 and state['contacts'] == 4 and state['admins'] == 1
    files = _uploaded(seed_config)
    assert sorted(state['images'].values()) == files and len(files) == 10
    for name in files:
        # Same rules as an admin upload: random hex name, JPEG.
        assert len(name) == 36 and name.endswith('.jpg')
        with Image.open(os.path.join(seed_config.UPLOAD_FOLDER, name)) as img:
            assert img.format == 'JPEG'


def test_reseeding_changes_nothing(seed_config):
    seed_module.seed(seed_config)
    before, files_before = _state(seed_config), _uploaded(seed_config)
    seed_module.seed(seed_config)
    assert _state(seed_config) == before
    assert _uploaded(seed_config) == files_before


def test_backfills_photos_without_overwriting_existing_ones(seed_config):
    seed_module.seed(seed_config)
    app = create_app(seed_config)
    with app.app_context():
        # One sample listing loses its photo; another has an admin-chosen photo.
        Listing.query.filter_by(name='Cascade Roofing').one().image_filename = None
        Listing.query.filter_by(name='Summit Electrical').one().image_filename = 'custom.jpg'
        db.session.commit()
    seed_module.seed(seed_config)
    images = _state(seed_config)['images']
    assert images['Cascade Roofing'] is not None
    assert images['Summit Electrical'] == 'custom.jpg'


def test_only_sample_listings_get_photos(seed_config):
    seed_module.seed(seed_config)
    app = create_app(seed_config)
    with app.app_context():
        db.session.add(Listing(name='Real Business', description='d', category='vendor',
                               work_type='Tools', phone='1', email='a@b.c'))
        db.session.commit()
    seed_module.seed(seed_config)
    assert _state(seed_config)['images']['Real Business'] is None
