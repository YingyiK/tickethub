"""Login against the ACCOUNT table and role checks for views.

Passwords are stored as SHA2(password, 256) in ACCOUNT.PasswordHash, the
same way dbDML.sql inserts the sample accounts, so the database does the
hashing and comparison.
"""
from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from . import db


def authenticate(email, password):
    return db.query_one(
        """SELECT AccountID, Name, Email, Role
             FROM ACCOUNT
            WHERE Email = %s AND PasswordHash = SHA2(%s, 256)""",
        [email, password],
    )


def login(request, account):
    request.session.cycle_key()
    request.session['account'] = {
        'id': account['AccountID'],
        'name': account['Name'],
        'email': account['Email'],
        'role': account['Role'],
    }


def logout(request):
    request.session.flush()


def current(request):
    return request.session.get('account')


def require_role(*roles):
    """Allow the view only for a logged-in account with one of these roles.

    With no roles given, any logged-in account may use the view.
    """
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            account = current(request)
            if not account:
                messages.error(request, 'Please log in first.')
                return redirect(f'/login/?next={request.path}')
            if roles and account['role'] not in roles:
                messages.error(request, f"This page is only for: {', '.join(roles)}.")
                return redirect('home')
            request.account = account
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def context(request):
    """Template context processor: exposes the logged-in account as `account`."""
    return {'account': current(request)}
