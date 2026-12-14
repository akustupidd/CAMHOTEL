from django.db import models
from django.utils.crypto import salted_hmac
from simple_history.models import HistoricalRecords


class Guest(models.Model):
    class IdType(models.TextChoices):
        NATIONAL_ID = 'NATIONAL_ID', 'National ID'
        PASSPORT = 'PASSPORT', 'Passport'

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    id_type = models.CharField(max_length=20, choices=IdType.choices, default=IdType.NATIONAL_ID)
    id_number = models.CharField(max_length=50)
    nationality = models.CharField(max_length=80, default='Cambodian')
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['last_name', 'first_name']
        indexes = [
            models.Index(fields=['phone']),
            models.Index(fields=['id_number']),
        ]

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'


class GuestAccount(models.Model):
    """Guest self-service login -- deliberately separate from accounts.User (staff auth).

    Session-based (see guests/auth.py + guests/middleware.py), not django.contrib.auth:
    a shared request.user would be ambiguous between staff and guests depending on which
    login happened last in a browser session, and staff-only code (request.user.is_admin_role
    etc.) would break when a guest hit it. request.guest is a fully separate attribute.
    """

    guest = models.OneToOneField(Guest, on_delete=models.CASCADE, related_name='account')
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=128)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

    def get_session_auth_hash(self):
        """Mirrors AbstractBaseUser.get_session_auth_hash() so a password change
        invalidates any session created before it, the same way Django's own auth does."""
        key_salt = 'apps.guests.models.GuestAccount.get_session_auth_hash'
        return salted_hmac(key_salt, self.password_hash, algorithm='sha256').hexdigest()
