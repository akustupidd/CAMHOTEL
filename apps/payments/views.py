from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.accounts.decorators import permission_required_role

from . import services
from .models import Invoice, Payment


def _latest_active_khqr_payment(invoice):
    return invoice.payments.filter(
        method=Payment.Method.BAKONG_KHQR,
        status=Payment.Status.PENDING,
    ).order_by('-created_at').first()


@login_required
def invoice_detail(request, invoice_id):
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    return render(request, 'payments/invoice_detail.html', {'invoice': invoice})


def khqr_payment_screen(request, invoice_id):
    """Guest- and staff-facing KHQR payment screen (QR image + live status polling)."""
    invoice = get_object_or_404(Invoice, pk=invoice_id)

    if invoice.status == Invoice.Status.PAID:
        return redirect(reverse('payments:receipt', args=[invoice.id]))

    payment = _latest_active_khqr_payment(invoice)
    qr_image_data_uri = None
    deeplink = None
    config_error = None

    try:
        if payment is None:
            payment = services.create_khqr_payment(invoice)
        khqr = services.get_khqr_client()
        qr_image_data_uri = khqr.qr_image(payment.khqr_qr_string, format='base64_uri')
        deeplink = services.get_deeplink(payment)
    except services.BakongNotConfigured as exc:
        config_error = str(exc)

    return render(request, 'payments/khqr_payment.html', {
        'invoice': invoice,
        'payment': payment,
        'qr_image_data_uri': qr_image_data_uri,
        'deeplink': deeplink,
        'config_error': config_error,
        'poll_timeout_ms': 10 * 60 * 1000,   # hard timeout: 10 minutes
        'poll_interval_ms': 4 * 1000,        # poll every 4 seconds
    })


def payment_status_api(request, payment_id):
    """Polled by the KHQR payment screen's JS. One Bakong API call per request -- no server-side loop."""
    payment = get_object_or_404(Payment, pk=payment_id)
    try:
        status = services.check_payment_status(payment)
    except services.BakongNotConfigured as exc:
        return JsonResponse({'error': str(exc)}, status=400)

    return JsonResponse({
        'status': status,
        'invoice_status': payment.invoice.status,
        'redirect_url': reverse('payments:receipt', args=[payment.invoice_id]) if status == Payment.Status.PAID else None,
    })


@login_required
def record_cash_payment(request, invoice_id):
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    if request.method == 'POST' and invoice.status != Invoice.Status.PAID:
        payment = Payment.objects.create(
            invoice=invoice,
            method=Payment.Method.CASH,
            currency=invoice.currency,
            amount=invoice.balance_due,
            status=Payment.Status.PAID,
            paid_at=timezone.now(),
        )
        invoice.refresh_status()
        messages.success(request, f'Cash payment of {payment.amount} {payment.currency} recorded.')
    return redirect(reverse('payments:invoice_detail', args=[invoice.id]))


def receipt_view(request, invoice_id):
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    return render(request, 'payments/receipt.html', {'invoice': invoice})


@permission_required_role('payments.issue_refund')
def refund_payment(request, payment_id):
    payment = get_object_or_404(Payment, pk=payment_id)
    if request.method == 'POST' and payment.status == Payment.Status.PAID:
        payment.mark_refunded()
        messages.success(request, f'Refunded {payment.amount} {payment.currency}.')
    return redirect(reverse('payments:invoice_detail', args=[payment.invoice_id]))
