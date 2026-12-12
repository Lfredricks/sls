"""About and Guides pages: reachable, full width, and safe to show the public."""
import pytest

ABOUT_SECTIONS = (b'The Company Behind The Software', b'The Problem at Hand', b'The Solution',
                  b'Improvements', b'This Products Future',
                  b'A Brief Overview of the Source Code')
GUIDE_SECTIONS = (b'User Guide', b'Guide to Self Hosting')


def test_about_page_has_only_about_sections(client):
    body = client.get('/about').data
    assert all(h in body for h in ABOUT_SECTIONS)
    assert not any(h in body for h in GUIDE_SECTIONS)


def test_guides_page_has_both_guides(client):
    resp = client.get('/guides')
    assert resp.status_code == 200
    assert all(h in resp.data for h in GUIDE_SECTIONS)
    assert not any(h in resp.data for h in ABOUT_SECTIONS)


def test_home_links_to_about_and_guides(client):
    body = client.get('/').data
    assert b'href="/about"' in body
    assert b'href="/guides"' in body


@pytest.mark.parametrize('path', ['/about', '/guides'])
def test_full_width_without_sidebar(client, path):
    body = client.get(path).data
    assert b'col-md-12' in body
    assert b'Have a Question?' not in body


def test_other_pages_keep_sidebar(client):
    for path in ('/', '/contractors', '/vendors'):
        body = client.get(path).data
        assert b'col-md-8' in body and b'Have a Question?' in body


@pytest.mark.parametrize('path', ['/about', '/guides'])
def test_does_not_publish_admin_password_or_login_link(client, path):
    body = client.get(path).data
    assert b'changeme' not in body
    assert b'href="/admin/login"' not in body


@pytest.mark.parametrize('path,sections', [('/about', 6), ('/guides', 2)])
def test_each_section_is_its_own_card(client, path, sections):
    body = client.get(path).data.decode()
    assert body.count('class="tab-wrapper"') == sections
    assert body.count('class="tab-body"') == sections


# ── Blog ────────────────────────────────────────────────────────────────────

def test_blog_page_ok_and_full_width(client):
    resp = client.get('/blog')
    assert resp.status_code == 200
    assert b'<h2 class="text-center">Blog</h2>' in resp.data
    assert b'col-md-12' in resp.data and b'Have a Question?' not in resp.data


def test_home_buttons_in_order(client):
    body = client.get('/').data.decode()
    assert body.index('href="/about"') < body.index('href="/guides"') < body.index('href="/blog"')
