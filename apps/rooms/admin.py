from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import RatePlan, Room, RoomType


@admin.register(RoomType)
class RoomTypeAdmin(SimpleHistoryAdmin):
    list_display = ('name', 'code', 'price_per_night_usd', 'price_per_night_khr', 'max_occupancy')
    search_fields = ('name', 'code')
    list_filter = ('code',)


@admin.register(Room)
class RoomAdmin(SimpleHistoryAdmin):
    list_display = ('number', 'room_type', 'floor', 'status')
    list_filter = ('status', 'room_type', 'floor')
    search_fields = ('number',)
    list_editable = ('status',)


@admin.register(RatePlan)
class RatePlanAdmin(SimpleHistoryAdmin):
    list_display = ('name', 'room_type', 'start_date', 'end_date', 'price_usd', 'price_khr', 'priority', 'is_active')
    list_filter = ('room_type', 'is_active')
    search_fields = ('name',)
    autocomplete_fields = ('room_type',)
