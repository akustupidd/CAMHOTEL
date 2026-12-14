from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.bookings.models import Booking, Reservation
from apps.bookings.services import check_out_booking
from apps.guests.models import Guest
from apps.rooms.models import Room, RoomType

from . import services
from .models import HousekeepingTask, MaintenanceTicket

User = get_user_model()


class HousekeepingHookTests(TestCase):
    def setUp(self):
        room_type = RoomType.objects.create(
            code=RoomType.Code.SINGLE, name='Single Room',
            price_per_night_usd=25, price_per_night_khr=100000,
        )
        self.room = Room.objects.create(number='101', room_type=room_type, status=Room.Status.OCCUPIED)
        guest = Guest.objects.create(first_name='Housekeeping', last_name='Test', phone='0555', id_number='HK1')
        reservation = Reservation.objects.create(guest=guest)
        self.booking = Booking.objects.create(
            reservation=reservation, room=self.room, check_in=date(2026, 6, 1), check_out=date(2026, 6, 3),
            status=Booking.Status.CHECKED_IN,
        )

    def test_check_out_creates_turnover_task_and_sets_room_cleaning(self):
        check_out_booking(self.booking)
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, Room.Status.CLEANING)

        task = HousekeepingTask.objects.get(room=self.room)
        self.assertEqual(task.task_type, HousekeepingTask.TaskType.TURNOVER)
        self.assertEqual(task.status, HousekeepingTask.Status.PENDING)

    def test_marking_task_done_frees_the_room(self):
        check_out_booking(self.booking)
        task = HousekeepingTask.objects.get(room=self.room)

        services.mark_task_done(task)

        task.refresh_from_db()
        self.room.refresh_from_db()
        self.assertEqual(task.status, HousekeepingTask.Status.DONE)
        self.assertIsNotNone(task.completed_at)
        self.assertEqual(self.room.status, Room.Status.AVAILABLE)


class MaintenanceTicketTests(TestCase):
    def setUp(self):
        room_type = RoomType.objects.create(
            code=RoomType.Code.DOUBLE, name='Double Room',
            price_per_night_usd=35, price_per_night_khr=143000,
        )
        self.room = Room.objects.create(number='201', room_type=room_type)
        self.staff = User.objects.create_user(username='desk', password='pw', role=User.Role.RECEPTIONIST)

    def test_reporting_issue_marks_room_under_maintenance(self):
        ticket = services.report_maintenance_issue(self.room, self.staff, 'AC broken', MaintenanceTicket.Priority.HIGH)
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, Room.Status.MAINTENANCE)
        self.assertEqual(ticket.status, MaintenanceTicket.Status.OPEN)
        self.assertEqual(ticket.reported_by, self.staff)

    def test_resolving_ticket_routes_room_through_cleaning_not_straight_to_available(self):
        ticket = services.report_maintenance_issue(self.room, self.staff, 'Leaky faucet')

        services.resolve_maintenance_ticket(ticket)

        ticket.refresh_from_db()
        self.room.refresh_from_db()
        self.assertEqual(ticket.status, MaintenanceTicket.Status.RESOLVED)
        self.assertIsNotNone(ticket.resolved_at)
        # Not AVAILABLE yet -- a cleaning task must be completed first.
        self.assertEqual(self.room.status, Room.Status.CLEANING)
        self.assertTrue(
            HousekeepingTask.objects.filter(room=self.room, status=HousekeepingTask.Status.PENDING).exists()
        )


class HousekeepingViewTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username='desk2', password='pw', role=User.Role.RECEPTIONIST)
        room_type = RoomType.objects.create(
            code=RoomType.Code.SUITE, name='Suite', price_per_night_usd=90, price_per_night_khr=360000,
        )
        self.room = Room.objects.create(number='301', room_type=room_type)
        self.client.login(username='desk2', password='pw')

    def test_board_loads(self):
        response = self.client.get('/housekeeping/')
        self.assertEqual(response.status_code, 200)

    def test_report_issue_view_creates_ticket(self):
        response = self.client.post(f'/housekeeping/rooms/{self.room.id}/report-issue/', {
            'description': 'Broken window', 'priority': 'HIGH',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MaintenanceTicket.objects.filter(room=self.room, description='Broken window').exists())
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, Room.Status.MAINTENANCE)

    def test_logged_out_user_redirected_from_board(self):
        self.client.logout()
        response = self.client.get('/housekeeping/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])
