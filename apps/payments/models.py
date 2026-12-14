import uuid

from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords


class Currency(models.TextChoices):
    USD = 'USD', 'US Dollar'
    KHR = 'KHR', 'Cambodian Riel'


class Invoice(models.Model):
    class Status(models.TextChoices):
        UNPAID = 'UNPAID', 'Unpaid'
        PENDING = 'PENDING', 'Pending'
        PAID = 'PAID', 'Paid'
        FAILED = 'FAILED', 'Failed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    reservation = models.OneToOneField('bookings.Reservation', on_delete=models.CASCADE, related_name='invoice')
    invoice_number = models.CharField(max_length=30, unique=True, editable=False)
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.USD)
    room_subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNPAID, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = f'INV-{uuid.uuid4().hex[:10].upper()}'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.invoice_number

    @property
    def amount_paid(self):
        paid = self.payments.filter(status=Payment.Status.PAID).aggregate(
            total=models.Sum('amount')
        )['total']
        return paid or 0

    @property
    def balance_due(self):
        return self.total_amount - self.amount_paid

    def refresh_status(self):
        """Recompute status from linked payments; call after a payment changes."""
        if self.amount_paid >= self.total_amount:
            self.status = self.Status.PAID
        elif self.payments.filter(status=Payment.Status.PENDING).exists():
            self.status = self.Status.PENDING
        else:
            self.status = self.Status.UNPAID
        self.save(update_fields=['status', 'updated_at'])


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'CASH', 'Cash'
        BAKONG_KHQR = 'BAKONG_KHQR', 'Bakong KHQR'
        CARD = 'CARD', 'Card'

    class Status(models.TextChoices):
        UNPAID = 'UNPAID', 'Unpaid'
        PENDING = 'PENDING', 'Pending'
        PAID = 'PAID', 'Paid'
        FAILED = 'FAILED', 'Failed'
        REFUNDED = 'REFUNDED', 'Refunded'

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments')
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH)
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.USD)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNPAID, db_index=True)

    # Bakong KHQR specific fields
    khqr_qr_string = models.TextField(blank=True)
    khqr_md5 = models.CharField(max_length=64, blank=True, db_index=True)
    bakong_transaction_ref = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-created_at']
        permissions = [
            ('issue_refund', 'Can issue refunds'),
        ]

    def __str__(self):
        return f'{self.get_method_display()} - {self.amount} {self.currency} ({self.status})'

    def mark_paid(self, bakong_transaction_ref=''):
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        if bakong_transaction_ref:
            self.bakong_transaction_ref = bakong_transaction_ref
        self.save(update_fields=['status', 'paid_at', 'bakong_transaction_ref'])
        self.invoice.refresh_status()

    def mark_refunded(self):
        self.status = self.Status.REFUNDED
        self.save(update_fields=['status'])
        self.invoice.refresh_status()
