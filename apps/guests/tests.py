from django.test import TestCase

from .auth import set_guest_password
from .models import Guest, GuestAccount


class GuestPortalAuthTests(TestCase):
    """Covers apps/guests/middleware.py + decorators.py + auth.py.

    request.guest is a SimpleLazyObject -- `is None` / `is not None` checks against it
    never trigger its lazy evaluation (that only happens on attribute access or a
    truthiness check), so any such comparison would silently always take the "logged
    in" branch. These tests pin down the actual behavior end-to-end so that mistake
    can't creep back in unnoticed.
    """

    def setUp(self):
        self.guest = Guest.objects.create(
            first_name='Anna', last_name='Lee', phone='0777', id_number='GID1',
        )
        self.account = GuestAccount.objects.create(guest=self.guest, email='anna@example.com')
        set_guest_password(self.account, 'correcthorsebattery')

    def test_dashboard_redirects_to_login_when_logged_out(self):
        response = self.client.get('/guest/dashboard/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/guest/login/', response['Location'])

    def test_register_page_is_visible_when_logged_out(self):
        response = self.client.get('/guest/register/')
        self.assertEqual(response.status_code, 200)

    def test_login_page_is_visible_when_logged_out(self):
        response = self.client.get('/guest/login/')
        self.assertEqual(response.status_code, 200)

    def test_wrong_password_shows_error_not_a_redirect(self):
        response = self.client.post('/guest/login/', {'email': 'anna@example.com', 'password': 'nope'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid email or password')

    def test_correct_password_logs_in_and_dashboard_becomes_reachable(self):
        response = self.client.post(
            '/guest/login/', {'email': 'anna@example.com', 'password': 'correcthorsebattery'}
        )
        self.assertRedirects(response, '/guest/dashboard/')

        dashboard = self.client.get('/guest/dashboard/')
        self.assertEqual(dashboard.status_code, 200)

    def test_login_page_redirects_away_once_already_logged_in(self):
        self.client.post('/guest/login/', {'email': 'anna@example.com', 'password': 'correcthorsebattery'})
        response = self.client.get('/guest/login/')
        self.assertRedirects(response, '/guest/dashboard/')

    def test_logout_then_dashboard_requires_login_again(self):
        self.client.post('/guest/login/', {'email': 'anna@example.com', 'password': 'correcthorsebattery'})
        self.client.get('/guest/logout/')
        response = self.client.get('/guest/dashboard/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/guest/login/', response['Location'])

    def test_registering_with_a_taken_email_shows_error(self):
        response = self.client.post('/guest/register/', {
            'first_name': 'Bob', 'last_name': 'New', 'phone': '0888', 'email': 'anna@example.com',
            'id_type': 'NATIONAL_ID', 'id_number': 'GID2', 'nationality': 'Cambodian',
            'password': 'anotherpass123', 'password_confirm': 'anotherpass123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already exists')
        self.assertEqual(GuestAccount.objects.filter(email='anna@example.com').count(), 1)

    def test_staff_pages_stay_unreachable_to_a_guest_session(self):
        self.client.post('/guest/login/', {'email': 'anna@example.com', 'password': 'correcthorsebattery'})
        response = self.client.get('/bookings/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])
