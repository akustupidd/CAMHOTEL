from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import HousekeepingTask, MaintenanceTicket


@admin.register(HousekeepingTask)
class HousekeepingTaskAdmin(SimpleHistoryAdmin):
    list_display = ('room', 'task_type', 'status', 'assigned_to', 'scheduled_date', 'created_at')
    list_filter = ('status', 'task_type')
    search_fields = ('room__number',)
    autocomplete_fields = ('room', 'assigned_to')


@admin.register(MaintenanceTicket)
class MaintenanceTicketAdmin(SimpleHistoryAdmin):
    list_display = ('room', 'priority', 'status', 'reported_by', 'assigned_to', 'created_at')
    list_filter = ('status', 'priority')
    search_fields = ('room__number', 'description')
    autocomplete_fields = ('room', 'reported_by', 'assigned_to')
