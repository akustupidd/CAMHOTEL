from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.guests.models import Guest
from apps.rooms.models import Room, RoomType

from .models import Booking, Reservation


class BookingOverlapTests(TestCase):
    def setUp(self):
        self.room_type = RoomType.objects.create(
            code=RoomType.Code.SINGLE, name='Single Room',
            price_per_night_usd=25, price_per_night_khr=100000,
        )
        self.room = Room.objects.create(number='101', room_type=self.room_type)
        self.guest = Guest.objects.create(
            first_name='Sokha', last_name='Chan', phone='0111', id_number='ID1',
        )
        self.other_guest = Guest.objects.create(
            first_name='Dara', last_name='Sok', phone='0222', id_number='ID2',
        )
        self.reservation = Reservation.objects.create(guest=self.guest)
        self.other_reservation = Reservation.objects.create(guest=self.other_guest)
        self.existing = Booking.objects.create(
            reservation=self.reservation, room=self.room,
            check_in=date(2026, 1, 10), check_out=date(2026, 1, 15),
            status=Booking.Status.CONFIRMED,
        )

    def test_clean_rejects_overlapping_stay(self):
        overlapping = Booking(
            reservation=self.other_reservation, room=self.room,
            check_in=date(2026, 1, 12), check_out=date(2026, 1, 18),
            status=Booking.Status.PENDING,
        )
        with self.assertRaises(ValidationError):
            overlapping.clean()

    def test_clean_allows_back_to_back_stay(self):
        adjacent = Booking(
            reservation=self.other_reservation, room=self.room,
            check_in=date(2026, 1, 15), check_out=date(2026, 1, 20),
            status=Booking.Status.PENDING,
        )
        adjacent.clean()  # should not raise

    def test_clean_rejects_checkout_before_checkin(self):
        backwards = Booking(
            reservation=self.reservation, room=self.room,
            check_in=date(2026, 2, 5), check_out=date(2026, 2, 1),
        )
        with self.assertRaises(ValidationError):
            backwards.clean()

    def test_cancelled_booking_does_not_block_overlap(self):
        self.existing.status = Booking.Status.CANCELLED
        self.existing.save()

        replacement = Booking(
            reservation=self.other_reservation, room=self.room,
            check_in=date(2026, 1, 10), check_out=date(2026, 1, 15),
        )
        replacement.clean()  # should not raise once the original is cancelled

    def test_db_exclusion_constraint_rejects_overlap(self):
        """Belt-and-braces DB constraint, in case something bypasses Booking.clean()."""
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Booking.objects.create(
                    reservation=self.other_reservation, room=self.room,
                    check_in=date(2026, 1, 12), check_out=date(2026, 1, 18),
                    status=Booking.Status.CONFIRMED,
                )

    def test_nights_property(self):
        self.assertEqual(self.existing.nights, 5)

    def test_guest_and_source_read_through_reservation(self):
        self.assertEqual(self.existing.guest, self.guest)
        self.assertEqual(self.existing.source, self.reservation.source)


class ReservationMultiRoomTests(TestCase):
    def setUp(self):
        self.room_type = RoomType.objects.create(
            code=RoomType.Code.DOUBLE, name='Double Room',
            price_per_night_usd=35, price_per_night_khr=143000,
        )
        self.room_a = Room.objects.create(number='201', room_type=self.room_type)
        self.room_b = Room.objects.create(number='202', room_type=self.room_type)
        self.guest = Guest.objects.create(
            first_name='James', last_name='Miller', phone='0333', id_number='ID3',
        )

    def test_one_reservation_can_group_two_room_bookings(self):
        reservation = Reservation.objects.create(guest=self.guest, source=Reservation.Source.ONLINE)
        Booking.objects.create(
            reservation=reservation, room=self.room_a,
            check_in=date(2026, 3, 1), check_out=date(2026, 3, 4),
        )
        Booking.objects.create(
            reservation=reservation, room=self.room_b,
            check_in=date(2026, 3, 1), check_out=date(2026, 3, 4),
        )
        self.assertEqual(reservation.bookings.count(), 2)
        self.assertTrue(all(b.guest == self.guest for b in reservation.bookings.all()))
