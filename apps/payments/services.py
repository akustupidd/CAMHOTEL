"""Thin wrapper around the `bakong-khqr` package.

Kept separate from views/models so the rest of the app never imports
`bakong_khqr` directly -- if the SDK's interface changes, only this module
needs updating.
"""
from django.conf import settings

from bakong_khqr import KHQR

from .models import Invoice, Payment


class BakongNotConfigured(Exception):
    """Raised when BAKONG_TOKEN / BAKONG_ACCOUNT_ID are missing from the environment."""


def get_khqr_client() -> KHQR:
    if not settings.BAKONG_TOKEN or not settings.BAKONG_ACCOUNT_ID:
        raise BakongNotConfigured(
            'BAKONG_TOKEN and BAKONG_ACCOUNT_ID must be set in .env before generating a KHQR code. '
            'Register a developer token at https://api-bakong.nbc.gov.kh/register'
        )
    return KHQR(settings.BAKONG_TOKEN)


def create_khqr_payment(invoice: Invoice) -> Payment:
    """Generate a KHQR code for an invoice's outstanding balance and record it as a pending Payment."""
    khqr = get_khqr_client()
    amount = invoice.balance_due

    qr_string = khqr.create_qr(
        account_id=settings.BAKONG_ACCOUNT_ID,
        merchant_name=settings.BAKONG_MERCHANT_NAME,
        merchant_city=settings.BAKONG_MERCHANT_CITY,
        amount=float(amount),
        currency=invoice.currency,
        bill_number=invoice.invoice_number,
        store_label='CAMHOTEL',
    )
    md5 = khqr.generate_md5(qr_string)

    payment = Payment.objects.create(
        invoice=invoice,
        method=Payment.Method.BAKONG_KHQR,
        currency=invoice.currency,
        amount=amount,
        status=Payment.Status.PENDING,
        khqr_qr_string=qr_string,
        khqr_md5=md5,
    )

    if invoice.status == Invoice.Status.UNPAID:
        invoice.status = Invoice.Status.PENDING
        invoice.save(update_fields=['status', 'updated_at'])

    return payment


def get_deeplink(payment: Payment) -> str | None:
    """Best-effort deep link so a guest can tap to open the Bakong app on mobile."""
    khqr = get_khqr_client()
    try:
        return khqr.generate_deeplink(qr=payment.khqr_qr_string, appName=settings.BAKONG_MERCHANT_NAME)
    except ValueError:
        return None


def check_payment_status(payment: Payment) -> str:
    """Poll Bakong once for this payment's current status.

    Marks the Payment (and its Invoice) paid on success. Call this from a
    client-polled status endpoint rather than a server-side loop -- see
    payments/urls.py + the "waiting for payment" template's polling JS,
    which caps polling at a 10 minute hard timeout.
    """
    if payment.status == Payment.Status.PAID:
        return payment.status

    khqr = get_khqr_client()
    status = khqr.check_payment(payment.khqr_md5)

    if status == 'PAID':
        payment.mark_paid()

    return payment.status
