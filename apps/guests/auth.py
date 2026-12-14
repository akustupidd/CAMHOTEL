"""Guest self-service session auth. Deliberately not django.contrib.auth -- see the
GuestAccount docstring in models.py for why. Passwords still go through Django's own
PBKDF2 hasher (make_password/check_password); only the session plumbing is custom."""
from django.contrib.auth.hashers import check_password, make_password

from .models import GuestAccount

SESSION_KEY = 'guest_account_id'


def set_guest_password(guest_account, raw_password):
    guest_account.password_hash = make_password(raw_password)
    guest_account.save(update_fields=['password_hash'])


def authenticate_guest(email, raw_password):
    try:
        guest_account = GuestAccount.objects.select_related('guest').get(email__iexact=email, is_active=True)
    except GuestAccount.DoesNotExist:
        return None
    if not check_password(raw_password, guest_account.password_hash):
        return None
    return guest_account


def guest_login(request, guest_account):
    request.session.cycle_key()  # prevent session fixation
    request.session[SESSION_KEY] = guest_account.pk


def guest_logout(request):
    request.session.pop(SESSION_KEY, None)
    request.session.cycle_key()
