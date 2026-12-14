from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from apps.bookings.models import Booking

from .models import Guest


@login_required
def search(request):
    query = request.GET.get('q', '').strip()
    guests = Guest.objects.all()
    if query:
        guests = guests.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(id_number__icontains=query)
            | Q(email__icontains=query)
        )
    return render(request, 'guests/search.html', {'guests': guests[:50], 'query': query})


@login_required
def detail(request, guest_id):
    guest = get_object_or_404(Guest, pk=guest_id)
    bookings = (
        Booking.objects.filter(reservation__guest=guest)
        .select_related('room', 'room__room_type')
        .order_by('-check_in')
    )
    return render(request, 'guests/detail.html', {'guest': guest, 'bookings': bookings})
