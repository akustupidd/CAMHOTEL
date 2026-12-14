"""Guest-facing self-service portal. Separate from views.py, which is the staff-only
guest search/detail pages gated by the regular (staff) login_required."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.bookings import services as booking_services
from apps.bookings.models import Booking, Reservation

from .auth import authenticate_guest, guest_login, guest_logout, set_guest_password
from .decorators import guest_login_required
from .forms import GuestLoginForm, GuestRegisterForm
from .models import GuestAccount


def guest_register(request):
    if request.guest:
        return redirect('guest_portal:dashboard')

    if request.method == 'POST':
        form = GuestRegisterForm(request.POST)
        if form.is_valid():
            guest = booking_services.get_or_create_guest(form.cleaned_data)
            account = GuestAccount.objects.create(guest=guest, email=form.cleaned_data['email'])
            set_guest_password(account, form.cleaned_data['password'])
            guest_login(request, account)
            messages.success(request, 'Account created -- welcome!')
            return redirect('guest_portal:dashboard')
    else:
        form = GuestRegisterForm()

    return render(request, 'guests/portal/register.html', {'form': form})


def guest_login_view(request):
    if request.guest:
        return redirect('guest_portal:dashboard')

    next_url = request.GET.get('next') or request.POST.get('next') or reverse('guest_portal:dashboard')

    if request.method == 'POST':
        form = GuestLoginForm(request.POST)
        if form.is_valid():
            account = authenticate_guest(form.cleaned_data['email'], form.cleaned_data['password'])
            if account is None:
                form.add_error(None, 'Invalid email or password.')
            else:
                guest_login(request, account)
                return redirect(next_url)
    else:
        form = GuestLoginForm()

    return render(request, 'guests/portal/login.html', {'form': form, 'next': next_url})


def guest_logout_view(request):
    guest_logout(request)
    messages.success(request, 'Logged out.')
    return redirect('public:home')


@guest_login_required
def guest_dashboard(request):
    reservations = (
        Reservation.objects.filter(guest=request.guest.guest)
        .select_related('invoice')
        .prefetch_related('bookings__room__room_type')
        .order_by('-created_at')
    )
    return render(request, 'guests/portal/dashboard.html', {'reservations': reservations})


@guest_login_required
def guest_reservation_detail(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.filter(guest=request.guest.guest)
        .select_related('invoice')
        .prefetch_related('bookings__room__room_type'),
        pk=reservation_id,
    )
    can_cancel = reservation.bookings.filter(
        status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]
    ).exists()
    return render(request, 'guests/portal/reservation_detail.html', {
        'reservation': reservation,
        'can_cancel': can_cancel,
    })


@guest_login_required
def guest_cancel_reservation(request, reservation_id):
    reservation = get_object_or_404(Reservation.objects.filter(guest=request.guest.guest), pk=reservation_id)
    if request.method == 'POST':
        cancellable = reservation.bookings.filter(
            status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]
        )
        for booking in cancellable:
            booking_services.cancel_booking(booking)
        messages.success(request, 'Reservation cancelled.')
    return redirect('guest_portal:reservation_detail', reservation_id=reservation.id)
