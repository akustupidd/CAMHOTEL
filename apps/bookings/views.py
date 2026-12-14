from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.payments.models import Invoice
from apps.rooms.models import Room, RoomType

from . import services
from .forms import GuestDetailsForm, ReservationExtrasForm, RoomRequestFormSet, StaffGuestDetailsForm
from .models import Booking, Reservation


def _process_reservation_submission(guest_form, formset, *, initial_status, created_by=None, guest=None):
    """Validate the guest + room-request forms and create a Reservation with its
    Bookings. Returns the new Reservation, or None (with errors attached to the
    forms/formset for re-rendering) if validation or room-availability failed.

    If `guest` is given (booking through the guest portal, already logged in),
    guest_form only needs to carry the non-identity fields (special_requests) --
    services.get_or_create_guest is skipped since the Guest is already known."""
    if not (guest_form.is_valid() and formset.is_valid()):
        return None

    filled_forms = [f for f in formset.forms if f.is_filled()]
    assigned_room_ids = set()
    resolved = []
    for f in filled_forms:
        room = f.find_available_room(exclude_room_ids=assigned_room_ids)
        if room is None:
            f.add_error(
                'room_type',
                f"Sorry, no {f.cleaned_data['room_type'].name} rooms are available for these dates.",
            )
            return None
        assigned_room_ids.add(room.id)
        resolved.append((f, room))

    if guest is None:
        guest = services.get_or_create_guest(guest_form.cleaned_data)
    reservation = Reservation.objects.create(
        guest=guest,
        source=guest_form.cleaned_data.get('source', Reservation.Source.ONLINE),
        special_requests=guest_form.cleaned_data.get('special_requests', ''),
        created_by=created_by,
    )
    for f, room in resolved:
        Booking.objects.create(
            reservation=reservation,
            room=room,
            check_in=f.cleaned_data['check_in'],
            check_out=f.cleaned_data['check_out'],
            status=initial_status,
            num_guests=f.cleaned_data['num_guests'],
        )
    services.create_invoice_for_reservation(reservation)
    return reservation


def public_booking_form(request):
    logged_in_guest = request.guest.guest if request.guest else None
    guest_form_class = ReservationExtrasForm if logged_in_guest is not None else GuestDetailsForm

    if request.method == 'POST':
        guest_form = guest_form_class(request.POST)
        formset = RoomRequestFormSet(request.POST)
        reservation = _process_reservation_submission(
            guest_form, formset, initial_status=Booking.Status.PENDING, guest=logged_in_guest
        )
        if reservation is not None:
            return redirect('public:booking_confirmation', reservation_id=reservation.id)
    else:
        guest_form = guest_form_class()
        formset = RoomRequestFormSet()
        room_type_id = request.GET.get('room_type')
        if room_type_id and room_type_id.isdigit() and formset.forms:
            formset.forms[0].initial['room_type'] = room_type_id

    return render(request, 'bookings/public_form.html', {
        'guest_form': guest_form,
        'formset': formset,
        'room_types': RoomType.objects.all(),
        'logged_in_guest': logged_in_guest,
    })


def public_booking_confirmation(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('guest', 'invoice').prefetch_related('bookings__room__room_type'),
        pk=reservation_id,
    )
    return render(request, 'bookings/public_confirmation.html', {'reservation': reservation})


@login_required
def list_view(request):
    bookings = (
        Booking.objects.select_related('reservation__guest', 'room', 'room__room_type')
        .order_by('-check_in')
    )
    status = request.GET.get('status', '')
    query = request.GET.get('q', '').strip()

    if status:
        bookings = bookings.filter(status=status)
    if query:
        bookings = bookings.filter(
            Q(reservation__guest__first_name__icontains=query)
            | Q(reservation__guest__last_name__icontains=query)
            | Q(reservation__guest__phone__icontains=query)
            | Q(room__number__icontains=query)
        )

    paginator = Paginator(bookings, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'bookings/list.html', {
        'page_obj': page_obj,
        'status': status,
        'query': query,
        'status_choices': Booking.Status.choices,
    })


@login_required
def calendar_view(request):
    start = timezone.localdate()
    start_param = request.GET.get('start')
    if start_param:
        try:
            start = date.fromisoformat(start_param)
        except ValueError:
            pass

    days = [start + timedelta(days=i) for i in range(14)]
    rooms = Room.objects.select_related('room_type').order_by('number')

    bookings = Booking.objects.filter(
        status__in=Booking.BLOCKING_STATUSES,
        check_in__lt=days[-1] + timedelta(days=1),
        check_out__gt=days[0],
    ).select_related('reservation__guest')

    booked_map = {}
    for booking in bookings:
        day = max(booking.check_in, days[0])
        stay_end = min(booking.check_out, days[-1] + timedelta(days=1))
        while day < stay_end:
            booked_map[(booking.room_id, day)] = booking
            day += timedelta(days=1)

    grid = [
        {'room': room, 'cells': [booked_map.get((room.id, day)) for day in days]}
        for room in rooms
    ]

    return render(request, 'bookings/calendar.html', {
        'days': days,
        'grid': grid,
        'prev_start': start - timedelta(days=14),
        'next_start': start + timedelta(days=14),
        'today': timezone.localdate(),
    })


@login_required
def detail_view(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related('reservation__guest', 'room', 'room__room_type'), pk=booking_id
    )
    invoice = booking.invoice
    other_bookings = booking.reservation.bookings.exclude(pk=booking.pk).select_related('room', 'room__room_type')
    return render(request, 'bookings/detail.html', {
        'booking': booking,
        'invoice': invoice,
        'other_bookings': other_bookings,
    })


@login_required
def reservation_detail_view(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related('guest', 'invoice')
        .prefetch_related('bookings__room__room_type'),
        pk=reservation_id,
    )
    return render(request, 'bookings/reservation_detail.html', {'reservation': reservation})


@login_required
def confirm_action(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    if request.method == 'POST' and booking.status == Booking.Status.PENDING:
        services.confirm_booking(booking)
        messages.success(request, 'Booking confirmed.')
    return redirect('bookings:detail', booking_id=booking.id)


@login_required
def check_in_action(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    if request.method == 'POST' and booking.status in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
        services.check_in_booking(booking)
        messages.success(request, f'{booking.guest} checked in to Room {booking.room.number}.')
    return redirect('bookings:detail', booking_id=booking.id)


@login_required
def check_out_action(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    if request.method == 'POST' and booking.status == Booking.Status.CHECKED_IN:
        invoice = booking.invoice
        if invoice and invoice.status != Invoice.Status.PAID:
            messages.error(request, 'Cannot check out: the invoice is not fully paid yet.')
        else:
            services.check_out_booking(booking)
            messages.success(request, f'{booking.guest} checked out of Room {booking.room.number}.')
    return redirect('bookings:detail', booking_id=booking.id)


@login_required
def cancel_action(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    if request.method == 'POST' and booking.status in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
        services.cancel_booking(booking)
        messages.success(request, 'Booking cancelled.')
    return redirect('bookings:detail', booking_id=booking.id)


@login_required
def staff_create(request):
    if request.method == 'POST':
        guest_form = StaffGuestDetailsForm(request.POST)
        formset = RoomRequestFormSet(request.POST)
        reservation = _process_reservation_submission(
            guest_form, formset, initial_status=Booking.Status.CONFIRMED, created_by=request.user
        )
        if reservation is not None:
            messages.success(request, 'Booking created.')
            return redirect('bookings:reservation_detail', reservation_id=reservation.id)
    else:
        guest_form = StaffGuestDetailsForm()
        formset = RoomRequestFormSet()

    return render(request, 'bookings/staff_form.html', {'guest_form': guest_form, 'formset': formset})
