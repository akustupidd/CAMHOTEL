from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from apps.bookings.models import Booking
from apps.payments.models import Currency, Payment
from apps.rooms.models import Room


@login_required
def home(request):
    today = timezone.localdate()

    room_counts = dict(Room.objects.values_list('status').annotate(count=Count('id')))
    total_rooms = sum(room_counts.values())
    occupied = room_counts.get(Room.Status.OCCUPIED, 0)
    occupancy_rate = round(occupied / total_rooms * 100, 1) if total_rooms else 0

    todays_checkins = (
        Booking.objects.filter(check_in=today)
        .exclude(status=Booking.Status.CANCELLED)
        .select_related('reservation__guest', 'room')
    )
    todays_checkouts = (
        Booking.objects.filter(check_out=today)
        .exclude(status=Booking.Status.CANCELLED)
        .select_related('reservation__guest', 'room')
    )

    room_status_counts = [
        (code, label, room_counts.get(code, 0)) for code, label in Room.Status.choices
    ]

    return render(request, 'dashboard/home.html', {
        'total_rooms': total_rooms,
        'occupied_rooms': occupied,
        'occupancy_rate': occupancy_rate,
        'room_status_counts': room_status_counts,
        'todays_checkins': todays_checkins,
        'todays_checkouts': todays_checkouts,
        'can_view_revenue': request.user.is_manager_role,
    })


@login_required
def revenue_chart_api(request):
    """Feeds the dashboard's Chart.js widgets. USD-denominated payments only, to keep the
    two currencies from being summed together on one axis."""
    if not request.user.is_manager_role:
        return JsonResponse({'error': 'Manager access required.'}, status=403)

    today = timezone.localdate()
    paid_usd = Payment.objects.filter(status=Payment.Status.PAID, currency=Currency.USD)

    daily_start = today - timedelta(days=13)
    daily_totals = {
        row['day']: float(row['total'])
        for row in (
            paid_usd.filter(paid_at__date__gte=daily_start)
            .annotate(day=TruncDate('paid_at'))
            .values('day')
            .annotate(total=Sum('amount'))
        )
    }
    daily_labels = [daily_start + timedelta(days=i) for i in range(14)]

    def month_before(d):
        return (d.replace(day=1) - timedelta(days=1)).replace(day=1)

    monthly_start = today.replace(day=1)
    for _ in range(5):
        monthly_start = month_before(monthly_start)

    monthly_totals = {
        row['month'].date(): float(row['total'])
        for row in (
            paid_usd.filter(paid_at__date__gte=monthly_start)
            .annotate(month=TruncMonth('paid_at'))
            .values('month')
            .annotate(total=Sum('amount'))
        )
    }

    def month_after(d):
        return (d.replace(day=28) + timedelta(days=4)).replace(day=1)

    monthly_labels = []
    cursor = monthly_start
    while cursor <= today.replace(day=1):
        monthly_labels.append(cursor)
        cursor = month_after(cursor)

    return JsonResponse({
        'daily': {
            'labels': [d.isoformat() for d in daily_labels],
            'totals': [daily_totals.get(d, 0) for d in daily_labels],
        },
        'monthly': {
            'labels': [m.strftime('%b %Y') for m in monthly_labels],
            'totals': [monthly_totals.get(m, 0) for m in monthly_labels],
        },
    })
