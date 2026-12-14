from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def manager_required(view_func):
    """Restrict a view to Manager/Admin roles (or superusers). Reports and financial
    dashboard data are manager-level per the CAMHOTEL role model; day-to-day booking
    and check-in/out work stays open to Receptionists."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_manager_role:
            raise PermissionDenied('Manager access required.')
        return view_func(request, *args, **kwargs)

    return login_required(wrapper)


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_admin_role:
            raise PermissionDenied('Admin access required.')
        return view_func(request, *args, **kwargs)

    return login_required(wrapper)


def permission_required_role(perm):
    """Gate a view on a specific Django permission (e.g. 'payments.issue_refund')
    rather than a whole role -- lets a Receptionist be granted just that one
    capability without becoming a full Manager. Superusers and role-appropriate
    Group members (see accounts.permissions) already satisfy has_perm() normally."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.has_perm(perm):
                raise PermissionDenied(f'Missing required permission: {perm}')
            return view_func(request, *args, **kwargs)

        return login_required(wrapper)

    return decorator
