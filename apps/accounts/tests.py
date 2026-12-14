from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase

from apps.accounts.permissions import sync_role_groups
from apps.bookings.models import Booking, Reservation
from apps.bookings.services import create_invoice_for_reservation
from apps.guests.models import Guest
from apps.payments.models import Payment
from apps.rooms.models import Room, RoomType

User = get_user_model()


class RoleGroupSyncTests(TestCase):
    def test_manager_group_gets_issue_refund_permission(self):
        sync_role_groups()
        manager = User.objects.create_user(username='mgr', password='pw', role=User.Role.MANAGER)
        self.assertTrue(manager.has_perm('payments.issue_refund'))

    def test_receptionist_group_has_no_issue_refund_by_default(self):
        sync_role_groups()
        receptionist = User.objects.create_user(username='desk', password='pw', role=User.Role.RECEPTIONIST)
        self.assertFalse(receptionist.has_perm('payments.issue_refund'))


class RefundPermissionViewTests(TestCase):
    def setUp(self):
        sync_role_groups()
        room_type = RoomType.objects.create(
            code=RoomType.Code.SINGLE, name='Single Room',
            price_per_night_usd=Decimal('25.00'), price_per_night_khr=Decimal('100000.00'),
        )
        room = Room.objects.create(number='101', room_type=room_type)
        guest = Guest.objects.create(first_name='Refund', last_name='Test', phone='0999', id_number='RID1')
        reservation = Reservation.objects.create(guest=guest)
        Booking.objects.create(
            reservation=reservation, room=room, check_in=date(2026, 5, 1), check_out=date(2026, 5, 3),
        )
        self.invoice = create_invoice_for_reservation(reservation)
        self.payment = Payment.objects.create(
            invoice=self.invoice, method=Payment.Method.CASH, currency=self.invoice.currency,
            amount=self.invoice.total_amount, status=Payment.Status.PAID,
        )
        self.invoice.refresh_status()

    def test_receptionist_without_permission_gets_403(self):
        User.objects.create_user(username='desk', password='pw', role=User.Role.RECEPTIONIST)
        self.client.login(username='desk', password='pw')
        response = self.client.post(f'/payments/payment/{self.payment.id}/refund/')
        self.assertEqual(response.status_code, 403)
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.PAID)

    def test_receptionist_granted_permission_directly_can_refund(self):
        receptionist = User.objects.create_user(username='desk2', password='pw', role=User.Role.RECEPTIONIST)
        perm = Permission.objects.get(content_type__app_label='payments', codename='issue_refund')
        receptionist.user_permissions.add(perm)
        self.client.login(username='desk2', password='pw')

        response = self.client.post(f'/payments/payment/{self.payment.id}/refund/')
        self.assertEqual(response.status_code, 302)
        self.payment.refresh_from_db()
        self.invoice.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.REFUNDED)
        self.assertEqual(self.invoice.status, self.invoice.Status.UNPAID)

    def test_manager_can_refund_via_group_permission(self):
        User.objects.create_user(username='mgr', password='pw', role=User.Role.MANAGER)
        self.client.login(username='mgr', password='pw')

        response = self.client.post(f'/payments/payment/{self.payment.id}/refund/')
        self.assertEqual(response.status_code, 302)
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.REFUNDED)
