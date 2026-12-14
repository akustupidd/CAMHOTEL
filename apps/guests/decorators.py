from functools import wraps

from django.shortcuts import redirect
from django.urls import reverse


def guest_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.guest:
            return redirect(f"{reverse('guest_portal:login')}?next={request.path}")
        return view_func(request, *args, **kwargs)

    return wrapper
