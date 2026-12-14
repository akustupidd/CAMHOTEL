from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO

import openpyxl
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.decorators import manager_required
from apps.bookings.models import Booking
from apps.payments.models import Currency, Payment


def _date_range(request):
    today = timezone.localdate()
    default_from = today - timedelta(days=30)

    try:
        date_from = date.fromisoformat(request.GET.get('date_from', '')) if request.GET.get('date_from') else default_from
    except ValueError:
        date_from = default_from
    try:
        date_to = date.fromisoformat(request.GET.get('date_to', '')) if request.GET.get('date_to') else today
    except ValueError:
        date_to = today

    return date_from, date_to


def _bookings_in_range(date_from, date_to):
    return (
        Booking.objects.filter(check_in__gte=date_from, check_in__lte=date_to)
        .exclude(status=Booking.Status.CANCELLED)
        .select_related('reservation__guest', 'room', 'room__room_type', 'reservation__invoice')
        .order_by('check_in')
    )


def _revenue_summary(date_from, date_to):
    payments = Payment.objects.filter(
        status=Payment.Status.PAID,
        paid_at__date__gte=date_from,
        paid_at__date__lte=date_to,
    )
    totals = {code: Decimal('0') for code, _ in Currency.choices}
    for row in payments.values('currency').annotate(total=Sum('amount')):
        totals[row['currency']] = row['total']
    return totals


@manager_required
def index(request):
    date_from, date_to = _date_range(request)
    bookings = _bookings_in_range(date_from, date_to)
    revenue = _revenue_summary(date_from, date_to)

    return render(request, 'reports/index.html', {
        'date_from': date_from,
        'date_to': date_to,
        'bookings': bookings,
        'revenue': revenue,
        'booking_count': bookings.count(),
    })


@manager_required
def export_excel(request):
    date_from, date_to = _date_range(request)
    bookings = _bookings_in_range(date_from, date_to)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Bookings'
    headers = [
        'Booking ID', 'Guest', 'Phone', 'Room', 'Room Type', 'Check-in', 'Check-out',
        'Nights', 'Status', 'Source', 'Invoice Total', 'Currency', 'Invoice Status',
    ]
    ws.append(headers)
    for booking in bookings:
        invoice = getattr(booking, 'invoice', None)
        ws.append([
            booking.id,
            str(booking.guest),
            booking.guest.phone,
            booking.room.number,
            booking.room.room_type.name,
            booking.check_in.isoformat(),
            booking.check_out.isoformat(),
            booking.nights,
            booking.get_status_display(),
            booking.get_source_display(),
            float(invoice.total_amount) if invoice else None,
            invoice.currency if invoice else '',
            invoice.get_status_display() if invoice else '',
        ])
    for i, header in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(len(header) + 2, 14)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="camhotel_bookings_{date_from}_{date_to}.xlsx"'
    wb.save(response)
    return response


@manager_required
def export_pdf(request):
    date_from, date_to = _date_range(request)
    bookings = _bookings_in_range(date_from, date_to)
    revenue = _revenue_summary(date_from, date_to)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    styles = getSampleStyleSheet()
    elements = [
        Paragraph('CAMHOTEL Bookings Report', styles['Title']),
        Paragraph(f'{date_from} to {date_to}', styles['Normal']),
        Paragraph(
            f"Revenue: {revenue.get('USD', 0)} USD &nbsp;&nbsp; {revenue.get('KHR', 0)} KHR",
            styles['Normal'],
        ),
        Spacer(1, 0.25 * inch),
    ]

    data = [['ID', 'Guest', 'Room', 'Check-in', 'Check-out', 'Nights', 'Status', 'Total']]
    for booking in bookings:
        invoice = getattr(booking, 'invoice', None)
        data.append([
            booking.id,
            str(booking.guest),
            booking.room.number,
            booking.check_in.isoformat(),
            booking.check_out.isoformat(),
            booking.nights,
            booking.get_status_display(),
            f'{invoice.total_amount} {invoice.currency}' if invoice else '-',
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f5132')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f2f2')]),
    ]))
    elements.append(table)
    doc.build(elements)

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="camhotel_bookings_{date_from}_{date_to}.pdf"'
    return response
