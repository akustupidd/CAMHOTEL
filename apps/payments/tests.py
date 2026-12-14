from datetime import date
from decimal import Decimal

from django.test import TestCase

from apps.bookings.models import Booking, Reservation
from apps.bookings.services import create_invoice_for_reservation
from apps.guests.models import Guest
from apps.rooms.models import RatePlan, Room, RoomType

from .models import Currency, Invoice, Payment


class InvoiceTotalTests(TestCase):
    def setUp(self):
        self.room_type = RoomType.objects.create(
            code=RoomType.Code.DOUBLE, name='Double Room',
            price_per_night_usd=Decimal('35.00'), price_per_night_khr=Decimal('140000.00'),
        )
        self.room = Room.objects.create(number='201', room_type=self.room_type)
        self.guest = Guest.objects.create(
            first_name='Lina', last_name='Heng', phone='0333', id_number='ID3',
        )
        self.reservation = Reservation.objects.create(guest=self.guest)
        self.booking = Booking.objects.create(
            reservation=self.reservation, room=self.room,
            check_in=date(2026, 3, 1), check_out=date(2026, 3, 4),  # 3 nights
        )

    def test_invoice_total_matches_nights_times_nightly_rate(self):
        invoice = create_invoice_for_reservation(self.reservation)
        self.assertEqual(invoice.room_subtotal, Decimal('105.00'))
        self.assertEqual(invoice.total_amount, Decimal('105.00'))
        self.assertEqual(invoice.currency, Currency.USD)

    def test_invoice_total_in_khr(self):
        invoice = create_invoice_for_reservation(self.reservation, currency=Currency.KHR)
        self.assertEqual(invoice.total_amount, Decimal('420000.00'))

    def test_balance_due_before_any_payment(self):
        invoice = create_invoice_for_reservation(self.reservation)
        self.assertEqual(invoice.amount_paid, 0)
        self.assertEqual(invoice.balance_due, Decimal('105.00'))

    def test_balance_due_after_partial_payment(self):
        invoice = create_invoice_for_reservation(self.reservation)
        Payment.objects.create(
            invoice=invoice, method=Payment.Method.CASH, currency=invoice.currency,
            amount=Decimal('50.00'), status=Payment.Status.PAID,
        )
        self.assertEqual(invoice.amount_paid, Decimal('50.00'))
        self.assertEqual(invoice.balance_due, Decimal('55.00'))

    def test_invoice_splits_across_a_rate_plan_boundary(self):
        # Stay is Mar 1 (3 nights: 1, 2, 3). A rate plan covers only Mar 2-3.
        RatePlan.objects.create(
            room_type=self.room_type, name='Mid-week special', priority=1,
            start_date=date(2026, 3, 2), end_date=date(2026, 3, 3),
            price_usd=Decimal('20.00'), price_khr=Decimal('80000.00'),
        )
        invoice = create_invoice_for_reservation(self.reservation)
        # 1 night at the flat $35 rate (Mar 1) + 2 nights at the $20 plan rate (Mar 2-3).
        self.assertEqual(invoice.total_amount, Decimal('75.00'))

    def test_invoice_covers_multiple_rooms_in_one_reservation(self):
        other_room = Room.objects.create(number='202', room_type=self.room_type)
        Booking.objects.create(
            reservation=self.reservation, room=other_room,
            check_in=date(2026, 3, 1), check_out=date(2026, 3, 4),  # 3 more nights
        )
        invoice = create_invoice_for_reservation(self.reservation)
        self.assertEqual(invoice.total_amount, Decimal('210.00'))


class PaymentStatusTransitionTests(TestCase):
    def setUp(self):
        room_type = RoomType.objects.create(
            code=RoomType.Code.SUITE, name='Suite',
            price_per_night_usd=Decimal('90.00'), price_per_night_khr=Decimal('360000.00'),
        )
        room = Room.objects.create(number='401', room_type=room_type)
        guest = Guest.objects.create(first_name='Ben', last_name='Wright', phone='0444', id_number='ID4')
        reservation = Reservation.objects.create(guest=guest)
        Booking.objects.create(
            reservation=reservation, room=room, check_in=date(2026, 4, 1), check_out=date(2026, 4, 3),
        )
        self.invoice = create_invoice_for_reservation(reservation)

    def test_mark_paid_transitions_payment_and_invoice(self):
        payment = Payment.objects.create(
            invoice=self.invoice, method=Payment.Method.BAKONG_KHQR, currency=self.invoice.currency,
            amount=self.invoice.total_amount, status=Payment.Status.PENDING,
        )
        self.assertIsNone(payment.paid_at)

        payment.mark_paid(bakong_transaction_ref='TXN123')

        payment.refresh_from_db()
        self.invoice.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertIsNotNone(payment.paid_at)
        self.assertEqual(payment.bakong_transaction_ref, 'TXN123')
        self.assertEqual(self.invoice.status, Invoice.Status.PAID)

    def test_invoice_status_pending_while_payment_pending(self):
        Payment.objects.create(
            invoice=self.invoice, method=Payment.Method.BAKONG_KHQR, currency=self.invoice.currency,
            amount=self.invoice.total_amount, status=Payment.Status.PENDING,
        )
        self.invoice.refresh_status()
        self.assertEqual(self.invoice.status, Invoice.Status.PENDING)

    def test_invoice_stays_unpaid_with_no_payments(self):
        self.invoice.refresh_status()
        self.assertEqual(self.invoice.status, Invoice.Status.UNPAID)
