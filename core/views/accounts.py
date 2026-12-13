from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .. import auth, db
from ..validate import Form


def login_view(request):
    if auth.current(request):
        return redirect('home')
    next_url = request.GET.get('next') or request.POST.get('next') or ''
    email = ''
    if request.method == 'POST':
        form = Form(request.POST)
        email = form.raw('email')
        password = request.POST.get('password') or ''
        if not email or not password:
            messages.error(request, 'Enter both email and password.')
        else:
            account = auth.authenticate(email, password)
            if account is None:
                messages.error(request, 'Wrong email or password.')
            else:
                auth.login(request, account)
                messages.success(request, f"Welcome, {account['Name']} ({account['Role']}).")
                if next_url and url_has_allowed_host_and_scheme(next_url, {request.get_host()}):
                    return redirect(next_url)
                return redirect('home')
    return render(request, 'core/login.html', {'email': email, 'next': next_url})


def logout_view(request):
    if request.method == 'POST':
        auth.logout(request)
        messages.success(request, 'You are logged out.')
    return redirect('home')


def signup_view(request):
    """Create an ACCOUNT row plus its REGISTERED_USER or ORGANIZER row."""
    if auth.current(request):
        return redirect('home')
    values = {}
    if request.method == 'POST':
        form = Form(request.POST)
        name = form.text('name', 'Name', 100)
        email = form.email('email')
        role = form.choice('role', 'Account type', ['User', 'Organizer'])
        password = request.POST.get('password') or ''
        if len(password) < 6:
            form.add('Password must be at least 6 characters.')
        if password != (request.POST.get('password2') or ''):
            form.add('The two passwords do not match.')
        phone = form.text('phone', 'Phone', 20, required=False)
        company = form.text('company', 'Company name', 100, required=(role == 'Organizer'))
        values = {k: form.raw(k) for k in ('name', 'email', 'role', 'phone', 'company')}
        if form.ok:
            try:
                with transaction.atomic():
                    _, account_id = db.execute(
                        """INSERT INTO ACCOUNT (Email, Name, PasswordHash, Role)
                           VALUES (%s, %s, SHA2(%s, 256), %s)""",
                        [email, name, password, role])
                    if role == 'User':
                        db.execute('INSERT INTO REGISTERED_USER (AccountID, Phone) VALUES (%s, %s)',
                                   [account_id, phone])
                    else:
                        db.execute('INSERT INTO ORGANIZER (AccountID, CompanyName) VALUES (%s, %s)',
                                   [account_id, company])
            except db.DatabaseError as exc:
                messages.error(request, db.friendly_error(exc))
            else:
                auth.login(request, {'AccountID': account_id, 'Name': name,
                                     'Email': email, 'Role': role})
                if role == 'Organizer':
                    messages.success(request, 'Account created. An admin must verify your '
                                              'organizer account before you can submit events.')
                else:
                    messages.success(request, 'Account created. You are logged in.')
                return redirect('home')
        for error in form.errors:
            messages.error(request, error)
    return render(request, 'core/signup.html', {'v': values})
