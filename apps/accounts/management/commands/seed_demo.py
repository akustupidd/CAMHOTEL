from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.bookings.models import Booking, Reservation
from apps.bookings.services import create_invoice_for_reservation
from apps.guests.models import Guest
from apps.payments.models import Currency, Payment
from apps.rooms.models import Room, RoomType

User = get_user_model()

DEMO_PASSWORD = 'camhotel123'

ROOM_TYPES = [
    {
        'code': RoomType.Code.SINGLE,
        'name': 'Single Room',
        'description': 'Cozy room with one single bed, perfect for solo travelers.',
        'price_per_night_usd': Decimal('25.00'),
        'price_per_night_khr': Decimal('102000.00'),
        'max_occupancy': 1,
        'amenities': 'WiFi, Air conditioning, TV, Hot water',
    },
    {
        'code': RoomType.Code.DOUBLE,
        'name': 'Double Room',
        'description': 'Comfortable room with a double bed, great for couples.',
        'price_per_night_usd': Decimal('35.00'),
        'price_per_night_khr': Decimal('143000.00'),
        'max_occupancy': 2,
        'amenities': 'WiFi, Air conditioning, TV, Hot water, Mini fridge',
    },
    {
        'code': RoomType.Code.DELUXE,
        'name': 'Deluxe Room',
        'description': 'Spacious room with a balcony and city view.',
        'price_per_night_usd': Decimal('55.00'),
        'price_per_night_khr': Decimal('225000.00'),
        'max_occupancy': 3,
        'amenities': 'WiFi, Air conditioning, TV, Hot water, Mini fridge, Balcony',
    },
    {
        'code': RoomType.Code.SUITE,
        'name': 'Suite',
        'description': 'Our largest room with a separate living area.',
        'price_per_night_usd': Decimal('90.00'),
        'price_per_night_khr': Decimal('369000.00'),
        'max_occupancy': 4,
        'amenities': 'WiFi, Air conditioning, TV, Hot water, Mini fridge, Balcony, Living area',
    },
]

ROOMS = [
    ('101', RoomType.Code.SINGLE, 1),
    ('102', RoomType.Code.SINGLE, 1),
    ('103', RoomType.Code.SINGLE, 1),
    ('201', RoomType.Code.DOUBLE, 2),
    ('202', RoomType.Code.DOUBLE, 2),
    ('203', RoomType.Code.DOUBLE, 2),
    ('301', RoomType.Code.DELUXE, 3),
    ('302', RoomType.Code.DELUXE, 3),
    ('401', RoomType.Code.SUITE, 4),
]

GUESTS = [
    {'first_name': 'Sokha', 'last_name': 'Chan', 'phone': '012345001', 'nationality': 'Cambodian', 'id_number': 'KH0001'},
    {'first_name': 'Dara', 'last_name': 'Sok', 'phone': '012345002', 'nationality': 'Cambodian', 'id_number': 'KH0002'},
    {'first_name': 'Lina', 'last_name': 'Heng', 'phone': '012345003', 'nationality': 'Cambodian', 'id_number': 'KH0003'},
    {'first_name': 'James', 'last_name': 'Miller', 'phone': '012345004', 'nationality': 'American', 'id_type': Guest.IdType.PASSPORT, 'id_number': 'US99001'},
    {'first_name': 'Aiko', 'last_name': 'Tanaka', 'phone': '012345005', 'nationality': 'Japanese', 'id_type': Guest.IdType.PASSPORT, 'id_number': 'JP88002'},
    {'first_name': 'Sophea', 'last_name': 'Kim', 'phone': '012345006', 'nationality': 'Cambodian', 'id_number': 'KH0004'},
    {'first_name': 'Ben', 'last_name': 'Wright', 'phone': '012345007', 'nationality': 'British', 'id_type': Guest.IdType.PASSPORT, 'id_number': 'GB77003'},
]


class Command(BaseCommand):
    help = 'Seed demo data: users, room types, rooms, guests, and a spread of bookings/invoices/payments.'

    def handle(self, *args, **options):
        with transaction.atomic():
            self.seed_users()
            room_types = self.seed_room_types()
            rooms = self.seed_rooms(room_types)
            guests = self.seed_guests()
            self.seed_bookings(rooms, guests)

        call_command('sync_role_groups')
        self.stdout.write(self.style.SUCCESS('Demo data seeded.'))
        self.stdout.write(f'Demo staff logins (password for all: "{DEMO_PASSWORD}"):')
        self.stdout.write('  admin / manager / receptionist')

    def seed_users(self):
        specs = [
            ('admin', User.Role.ADMIN, True),
            ('manager', User.Role.MANAGER, False),
            ('receptionist', User.Role.RECEPTIONIST, False),
        ]
        for username, role, is_superuser in specs:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'role': role,
                    'is_staff': True,
                    'is_superuser': is_superuser,
                    'email': f'{username}@camhotel.test',
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()

    def seed_room_types(self):
        room_types = {}
        for spec in ROOM_TYPES:
            room_type, _ = RoomType.objects.get_or_create(code=spec['code'], defaults=spec)
            room_types[spec['code']] = room_type
        return room_types

    def seed_rooms(self, room_types):
        rooms = {}
        for number, type_code, floor in ROOMS:
            room, _ = Room.objects.get_or_create(
                number=number,
                defaults={'room_type': room_types[type_code], 'floor': floor},
            )
            rooms[number] = room
        return rooms

    def seed_guests(self):
        guests = []
        for spec in GUESTS:
            spec = {**spec}
            spec.setdefault('id_type', Guest.IdType.NATIONAL_ID)
            guest, _ = Guest.objects.get_or_create(phone=spec['phone'], defaults=spec)
            guests.append(guest)
        return guests

    def seed_bookings(self, rooms, guests):
        if Booking.objects.exists():
            self.stdout.write('Bookings already exist, skipping booking/invoice/payment seed.')
            return

        today = timezone.localdate()

        # (room_numbers, guest_index, check_in_offset, check_out_offset, status, source, paid)
        # room_numbers is a list -- most reservations book one room, one books two at once.
        plan = [
            (['101'], 0, -10, -7, Booking.Status.CHECKED_OUT, Reservation.Source.WALK_IN, Payment.Method.CASH),
            (['201'], 1, -5, -2, Booking.Status.CHECKED_OUT, Reservation.Source.PHONE, Payment.Method.BAKONG_KHQR),
            (['301'], 2, -1, 2, Booking.Status.CHECKED_IN, Reservation.Source.WALK_IN, Payment.Method.CASH),
            (['302'], 3, -2, 0, Booking.Status.CHECKED_IN, Reservation.Source.ONLINE, Payment.Method.CASH),
            (['102'], 4, 0, 3, Booking.Status.CONFIRMED, Reservation.Source.WALK_IN, None),
            (['401'], 5, 5, 8, Booking.Status.PENDING, Reservation.Source.ONLINE, None),
            (['202'], 6, -40, -37, Booking.Status.CHECKED_OUT, Reservation.Source.WALK_IN, Payment.Method.CASH),
            (['203'], 0, -70, -67, Booking.Status.CHECKED_OUT, Reservation.Source.PHONE, Payment.Method.BAKONG_KHQR),
            (['103'], 1, -100, -97, Booking.Status.CHECKED_OUT, Reservation.Source.WALK_IN, Payment.Method.CASH),
            # Multi-room reservation: a family booking two rooms together for the same trip.
            (['101', '201'], 2, 15, 18, Booking.Status.CONFIRMED, Reservation.Source.ONLINE, None),
        ]

        for room_numbers, guest_idx, in_offset, out_offset, status, source, paid_method in plan:
            check_in = today + timedelta(days=in_offset)
            check_out = today + timedelta(days=out_offset)

            reservation = Reservation.objects.create(guest=guests[guest_idx], source=source)
            for room_number in room_numbers:
                Booking.objects.create(
                    reservation=reservation,
                    room=rooms[room_number],
                    check_in=check_in,
                    check_out=check_out,
                    status=status,
                    num_guests=1,
                )
            invoice = create_invoice_for_reservation(reservation)

            if paid_method:
                paid_at = timezone.make_aware(
                    timezone.datetime.combine(check_in, timezone.datetime.min.time())
                )
                Payment.objects.create(
                    invoice=invoice,
                    method=paid_method,
                    currency=invoice.currency,
                    amount=invoice.total_amount,
                    status=Payment.Status.PAID,
                    paid_at=paid_at,
                )
                invoice.refresh_status()

            if status in (Booking.Status.CHECKED_IN, Booking.Status.CHECKED_OUT):
                for room_number in room_numbers:
                    room = rooms[room_number]
                    room.status = Room.Status.OCCUPIED if status == Booking.Status.CHECKED_IN else Room.Status.AVAILABLE
                    room.save(update_fields=['status'])
