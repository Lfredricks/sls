"""Home-page search: the form, and /search redirecting to the right directory."""
from urllib.parse import parse_qs, urlparse

import pytest


def _target(resp):
    """(path, query dict) of a redirect response."""
    assert resp.status_code == 302
    url = urlparse(resp.headers['Location'])
    return url.path, {k: v[0] for k, v in parse_qs(url.query).items()}


@pytest.fixture
def listings(make_listing):
    make_listing(name='Pipe Pros', category='contractor', work_type='Plumbing',
                 description='Residential plumbing.')
    make_listing(name='Volt Co', category='contractor', work_type='Electrical',
                 description='Wiring and panels.')
    make_listing(name='Pipe Depot', category='vendor', work_type='Plumbing Supplies',
                 description='Pipes and fittings.')


# ── The form ────────────────────────────────────────────────────────────────

def test_home_has_search_form(client, listings):
    body = client.get('/').data
    assert b'action="/search"' in body
    assert b'value="contractor"' in body and b'value="vendor"' in body
    assert b'name="q"' in body and b'name="work_type"' in body


def test_work_types_grouped_by_category(client, listings):
    body = client.get('/').data.decode()
    contractors = body.index('data-category="contractor"')
    vendors = body.index('data-category="vendor"')
    # Each work type appears once, inside its own category's group.
    assert contractors < body.index('>Electrical<') < body.index('>Plumbing<') < vendors
    assert vendors < body.index('>Plumbing Supplies<')
    assert body.count('>Plumbing<') == 1


def test_home_renders_with_no_listings(client):
    body = client.get('/').data
    assert b'action="/search"' in body
    assert b'<optgroup' not in body


# ── The redirect ────────────────────────────────────────────────────────────

def test_contractor_search_redirects(client, listings):
    path, qs = _target(client.get('/search?category=contractor&q=pipe&work_type=Plumbing'))
    assert path == '/contractors' and qs == {'q': 'pipe', 'work_type': 'Plumbing'}


def test_vendor_search_redirects(client, listings):
    path, qs = _target(client.get('/search?category=vendor&q=pipe&work_type=Plumbing+Supplies'))
    assert path == '/vendors' and qs == {'q': 'pipe', 'work_type': 'Plumbing Supplies'}


@pytest.mark.parametrize('query', ['', '?category=', '?category=bogus', '?q=pipe'])
def test_missing_or_unknown_category_goes_to_contractors(client, listings, query):
    path, _ = _target(client.get('/search' + query))
    assert path == '/contractors'


def test_keyword_trimmed_and_empty_fields_dropped(client, listings):
    path, qs = _target(client.get('/search?category=vendor&q=++pipe++&work_type='))
    assert path == '/vendors' and qs == {'q': 'pipe'}
    _, qs = _target(client.get('/search?category=vendor&q=+++&work_type='))
    assert qs == {}


def test_other_categorys_work_type_is_dropped(client, listings):
    path, qs = _target(client.get('/search?category=contractor&q=pipe&work_type=Plumbing+Supplies'))
    assert path == '/contractors' and qs == {'q': 'pipe'}


def test_unknown_work_type_is_dropped(client, listings):
    _, qs = _target(client.get('/search?category=contractor&work_type=Underwater+Welding'))
    assert qs == {}


# ── End to end ──────────────────────────────────────────────────────────────

def test_vendor_keyword_search_shows_only_vendors(client, listings):
    body = client.get('/search?category=vendor&q=pipe', follow_redirects=True).data
    assert b'Pipe Depot' in body
    assert b'Pipe Pros' not in body


def test_contractor_work_type_filter_end_to_end(client, listings):
    body = client.get('/search?category=contractor&work_type=Electrical', follow_redirects=True).data
    assert b'Volt Co' in body
    assert b'Pipe Pros' not in body


def test_new_work_type_added_by_admin_appears_in_filters(auth_client):
    """A work type that didn't exist before shows up in every filter, no code change needed."""
    assert b'Solar Installation' not in auth_client.get('/').data
    auth_client.post('/admin/listings/new', data=dict(
        name='Sunny Side Solar', category='contractor', work_type='Solar Installation',
        description='Rooftop solar panels.', phone='555-0199', email='sun@example.com',
        website=''))
    assert b'<option value="Solar Installation"' in auth_client.get('/').data
    assert b'<option value="Solar Installation"' in auth_client.get('/contractors').data
    resp = auth_client.get('/contractors?work_type=Solar+Installation')
    assert b'Sunny Side Solar' in resp.data
