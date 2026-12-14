from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Booking, Reservation


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    autocomplete_fields = ('room',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Reservation)
class ReservationAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'guest', 'source', 'created_by', 'created_at')
    list_filter = ('source', 'created_at')
    search_fields = ('guest__first_name', 'guest__last_name', 'guest__phone')
    autocomplete_fields = ('guest',)
    readonly_fields = ('created_at', 'updated_at')
    inlines = [BookingInline]


@admin.register(Booking)
class BookingAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'guest', 'room', 'check_in', 'check_out', 'status', 'source', 'created_at')
    list_filter = ('status', 'reservation__source', 'check_in', 'check_out')
    search_fields = (
        'reservation__guest__first_name', 'reservation__guest__last_name',
        'reservation__guest__phone', 'room__number',
    )
    date_hierarchy = 'check_in'
    autocomplete_fields = ('reservation', 'room')
    readonly_fields = ('created_at', 'updated_at')
