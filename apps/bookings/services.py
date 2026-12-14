"""Booking/reservation lifecycle helpers shared by the public and staff booking views."""
from datetime import timedelta
from decimal import Decimal

from apps.guests.models import Guest
from apps.housekeeping.services import create_turnover_task
from apps.payments.models import Currency, Invoice
from apps.rooms.models import Room
from apps.rooms.services import nightly_rate


def get_or_create_guest(cleaned_data):
    guest, created = Guest.objects.get_or_create(
        phone=cleaned_data['phone'],
        defaults={
            'first_name': cleaned_data['first_name'],
            'last_name': cleaned_data['last_name'],
            'email': cleaned_data.get('email', ''),
            'id_type': cleaned_data['id_type'],
            'id_number': cleaned_data['id_number'],
            'nationality': cleaned_data['nationality'],
        },
    )
    if not created:
        # Keep the guest's contact details fresh without clobbering unrelated fields.
        guest.first_name = cleaned_data['first_name']
        guest.last_name = cleaned_data['last_name']
        guest.email = cleaned_data.get('email', '') or guest.email
        guest.save(update_fields=['first_name', 'last_name', 'email'])
    return guest


def create_invoice_for_reservation(reservation, currency=Currency.USD):
    """Sum rate-plan-aware per-night prices across every room in the reservation."""
    subtotal = Decimal('0')
    for booking in reservation.bookings.select_related('room__room_type'):
        room_type = booking.room.room_type
        night = booking.check_in
        while night < booking.check_out:
            subtotal += nightly_rate(room_type, night, currency)
            night += timedelta(days=1)
    subtotal = subtotal.quantize(Decimal('0.01'))
    return Invoice.objects.create(
        reservation=reservation,
        currency=currency,
        room_subtotal=subtotal,
        tax_amount=Decimal('0'),
        total_amount=subtotal,
    )


def confirm_booking(booking):
    if booking.status == booking.Status.PENDING:
        booking.status = booking.Status.CONFIRMED
        booking.save(update_fields=['status', 'updated_at'])


def check_in_booking(booking):
    booking.status = booking.Status.CHECKED_IN
    booking.save(update_fields=['status', 'updated_at'])
    booking.room.status = Room.Status.OCCUPIED
    booking.room.save(update_fields=['status'])


def check_out_booking(booking):
    booking.status = booking.Status.CHECKED_OUT
    booking.save(update_fields=['status', 'updated_at'])
    booking.room.status = Room.Status.CLEANING
    booking.room.save(update_fields=['status'])
    create_turnover_task(booking.room)


def cancel_booking(booking):
    booking.status = booking.Status.CANCELLED
    booking.save(update_fields=['status', 'updated_at'])
