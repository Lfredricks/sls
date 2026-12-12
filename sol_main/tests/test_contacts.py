"""Points of contact: admin CRUD, visibility on public pages, and ownership checks."""
import pytest

from extensions import db
from models import Contact, Listing


@pytest.fixture
def make_contact(app):
    """Factory that inserts a Contact on a listing and returns its id."""
    def _make(listing_id, **kwargs):
        defaults = dict(name='Pat Doe', phone='555-0111', email='pat@example.com', visible=False)
        defaults.update(kwargs)
        with app.app_context():
            contact = Contact(listing_id=listing_id, **defaults)
            db.session.add(contact)
            db.session.commit()
            return contact.id
    return _make


def contact_data(**overrides):
    data = dict(name='Pat Doe', phone='555-0111', email='pat@example.com')
    data.update(overrides)
    return data


# ── Public visibility ───────────────────────────────────────────────────────

def test_only_visible_contacts_shown_on_public_pages(client, make_listing, make_contact):
    lid = make_listing(category='contractor')
    make_contact(lid, name='Shown Person', visible=True)
    make_contact(lid, name='Secret Person', visible=False)
    for url in ('/contractors', f'/contractors/{lid}'):
        body = client.get(url).data
        assert b'Shown Person' in body
        assert b'Secret Person' not in body


def test_share_text_excludes_hidden_contacts(client, make_listing, make_contact):
    lid = make_listing(category='vendor')
    make_contact(lid, name='Shown Person', visible=True)
    make_contact(lid, name='Secret Person', email='secret@example.com', visible=False)
    body = client.get(f'/vendors/{lid}').data
    assert b'Contact: Shown Person' in body
    assert b'secret@example.com' not in body


def test_no_contact_block_when_all_hidden(client, make_listing, make_contact):
    lid = make_listing(category='contractor')
    make_contact(lid, visible=False)
    assert b'Point of Contact' not in client.get(f'/contractors/{lid}').data


def test_heading_pluralises(client, make_listing, make_contact):
    lid = make_listing(category='contractor')
    make_contact(lid, name='One', visible=True)
    assert b'Point of Contact:' in client.get(f'/contractors/{lid}').data
    make_contact(lid, name='Two', visible=True)
    assert b'Points of Contact:' in client.get(f'/contractors/{lid}').data


# ── Admin views ─────────────────────────────────────────────────────────────

def test_admin_sees_hidden_contacts(auth_client, make_listing, make_contact):
    lid = make_listing()
    make_contact(lid, name='Secret Person', visible=False)
    assert b'Secret Person' in auth_client.get('/admin/listings').data
    assert b'Secret Person' in auth_client.get(f'/admin/listings/{lid}/edit').data


def test_contact_routes_require_login(client, make_listing, make_contact):
    lid = make_listing()
    cid = make_contact(lid)
    for method, url in [
        ('get', f'/admin/listings/{lid}/contacts/new'),
        ('get', f'/admin/listings/{lid}/contacts/{cid}/edit'),
        ('post', f'/admin/listings/{lid}/contacts/{cid}/toggle'),
        ('post', f'/admin/listings/{lid}/contacts/{cid}/delete'),
    ]:
        resp = getattr(client, method)(url)
        assert resp.status_code == 302
        assert '/admin/login' in resp.headers['Location']


# ── Create / validate ───────────────────────────────────────────────────────

def test_add_contact(auth_client, app, make_listing):
    lid = make_listing()
    resp = auth_client.post(f'/admin/listings/{lid}/contacts/new',
                            data=contact_data(name='  Ann  ', phone='', visible='y'))
    assert resp.status_code == 302
    assert resp.headers['Location'].endswith(f'/admin/listings/{lid}/edit')
    with app.app_context():
        (c,) = db.session.get(Listing, lid).contacts
        assert (c.name, c.phone, c.email, c.visible) == ('Ann', None, 'pat@example.com', True)


def test_add_multiple_contacts_kept_in_order(auth_client, app, make_listing):
    lid = make_listing()
    for name in ('First', 'Second', 'Third'):
        auth_client.post(f'/admin/listings/{lid}/contacts/new', data=contact_data(name=name))
    with app.app_context():
        assert [c.name for c in db.session.get(Listing, lid).contacts] == ['First', 'Second', 'Third']


def test_contact_hidden_by_default(auth_client, app, make_listing):
    lid = make_listing()
    auth_client.post(f'/admin/listings/{lid}/contacts/new', data=contact_data())
    with app.app_context():
        assert db.session.get(Listing, lid).contacts[0].visible is False


def test_name_required(auth_client, app, make_listing):
    lid = make_listing()
    resp = auth_client.post(f'/admin/listings/{lid}/contacts/new', data=contact_data(name=''))
    assert resp.status_code == 200
    with app.app_context():
        assert Contact.query.count() == 0


def test_phone_or_email_required(auth_client, app, make_listing):
    lid = make_listing()
    resp = auth_client.post(f'/admin/listings/{lid}/contacts/new',
                            data=contact_data(phone='', email=''))
    assert b'phone number or an email' in resp.data
    with app.app_context():
        assert Contact.query.count() == 0


def test_add_contact_unknown_listing_404(auth_client):
    assert auth_client.post('/admin/listings/999/contacts/new', data=contact_data()).status_code == 404


# ── Edit / toggle / delete ──────────────────────────────────────────────────

def test_edit_contact(auth_client, app, make_listing, make_contact):
    lid = make_listing()
    cid = make_contact(lid, visible=True)
    form = auth_client.get(f'/admin/listings/{lid}/contacts/{cid}/edit').data
    assert b'value="Pat Doe"' in form
    auth_client.post(f'/admin/listings/{lid}/contacts/{cid}/edit',
                     data=contact_data(name='Pat Q', phone='777'))  # visible unticked
    with app.app_context():
        c = db.session.get(Contact, cid)
        assert (c.name, c.phone, c.visible) == ('Pat Q', '777', False)


def test_toggle_contact(auth_client, app, make_listing, make_contact):
    lid = make_listing()
    cid = make_contact(lid, visible=False)
    auth_client.post(f'/admin/listings/{lid}/contacts/{cid}/toggle')
    with app.app_context():
        assert db.session.get(Contact, cid).visible is True
    auth_client.post(f'/admin/listings/{lid}/contacts/{cid}/toggle')
    with app.app_context():
        assert db.session.get(Contact, cid).visible is False


def test_delete_contact_only_removes_that_one(auth_client, app, make_listing, make_contact):
    lid = make_listing()
    keep = make_contact(lid, name='Keep')
    drop = make_contact(lid, name='Drop')
    auth_client.post(f'/admin/listings/{lid}/contacts/{drop}/delete')
    with app.app_context():
        assert [c.id for c in db.session.get(Listing, lid).contacts] == [keep]


@pytest.mark.parametrize('method,action', [
    ('get', 'edit'), ('post', 'edit'), ('post', 'toggle'), ('post', 'delete'),
])
def test_cannot_reach_contact_through_another_listing(auth_client, app, make_listing,
                                                      make_contact, method, action):
    owner = make_listing(name='Owner')
    other = make_listing(name='Other')
    cid = make_contact(owner, name='Original', visible=False)
    resp = getattr(auth_client, method)(f'/admin/listings/{other}/contacts/{cid}/{action}',
                                        data=contact_data(name='Hijacked'))
    assert resp.status_code == 404
    with app.app_context():
        c = db.session.get(Contact, cid)
        assert (c.name, c.visible) == ('Original', False)


# ── Interaction with listings ───────────────────────────────────────────────

def test_deleting_listing_deletes_its_contacts(auth_client, app, make_listing, make_contact):
    lid = make_listing()
    make_contact(lid)
    make_contact(lid)
    auth_client.post(f'/admin/listings/{lid}/delete')
    with app.app_context():
        assert Contact.query.count() == 0


def test_editing_listing_keeps_contacts(auth_client, app, make_listing, make_contact):
    lid = make_listing()
    make_contact(lid)
    auth_client.post(f'/admin/listings/{lid}/edit', data=dict(
        name='Renamed', category='contractor', work_type='Plumbing',
        description='d', phone='1', email='a@b.c', website=''))
    with app.app_context():
        listing = db.session.get(Listing, lid)
        assert listing.name == 'Renamed' and len(listing.contacts) == 1


def test_new_listing_redirects_to_edit_page(auth_client, app):
    resp = auth_client.post('/admin/listings/new', data=dict(
        name='New Co', category='vendor', work_type='Tools',
        description='d', phone='1', email='a@b.c', website=''))
    with app.app_context():
        lid = Listing.query.filter_by(name='New Co').one().id
    assert resp.headers['Location'].endswith(f'/admin/listings/{lid}/edit')


def test_new_listing_page_explains_contacts_come_after_save(auth_client):
    assert b'Save the listing first' in auth_client.get('/admin/listings/new').data


def test_flash_message_shown_once(auth_client, make_listing, make_contact):
    lid = make_listing()
    cid = make_contact(lid, name='Flashy')
    resp = auth_client.post(f'/admin/listings/{lid}/contacts/{cid}/toggle', follow_redirects=True)
    assert resp.data.count(b'Flashy is now visible to the public.') == 1
