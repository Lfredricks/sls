from flask import redirect, render_template, request, url_for

from blueprints.main import bp
from models import distinct_work_types

# Directory each home-page search category leads to.
_DIRECTORIES = {
    'contractor': 'cont.contractors',
    'vendor': 'vend.vendors',
}


@bp.route('/')
@bp.route('/home')
def home():
    return render_template('main/home.html',
                           contractor_work_types=distinct_work_types('contractor'),
                           vendor_work_types=distinct_work_types('vendor'))


@bp.route('/about')
def about():
    return render_template('main/about.html', title='About')


@bp.route('/guides')
def guides():
    return render_template('main/guides.html', title='Guides')


@bp.route('/blog')
def blog():
    return render_template('main/blog.html', title='Blog')


@bp.route('/search')
def search():
    """Home-page search: send the query to the chosen directory's results page.

    The form can only submit to one URL, so this picks the directory and
    redirects there, keeping the results URL bookmarkable as before.
    """
    category = request.args.get('category', '')
    if category not in _DIRECTORIES:
        category = 'contractor'

    params = {}
    q = request.args.get('q', '').strip()
    if q:
        params['q'] = q
    # Drop a work type from the other category instead of returning no results.
    work_type = request.args.get('work_type', '').strip()
    if work_type and work_type in distinct_work_types(category):
        params['work_type'] = work_type

    return redirect(url_for(_DIRECTORIES[category], **params))
