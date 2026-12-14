from django.utils.functional import SimpleLazyObject

from .auth import SESSION_KEY
from .models import GuestAccount


def _resolve_guest(request):
    guest_account_id = request.session.get(SESSION_KEY)
    if not guest_account_id:
        return None
    try:
        return GuestAccount.objects.select_related('guest').get(pk=guest_account_id, is_active=True)
    except GuestAccount.DoesNotExist:
        return None


class GuestAuthMiddleware:
    """Sets request.guest (a GuestAccount or None) from the session -- entirely separate
    from request.user, which stays reserved for staff (accounts.User) auth."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.guest = SimpleLazyObject(lambda: _resolve_guest(request))
        return self.get_response(request)
