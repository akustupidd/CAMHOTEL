from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Guest


@admin.register(Guest)
class GuestAdmin(SimpleHistoryAdmin):
    list_display = ('full_name', 'phone', 'email', 'id_type', 'id_number', 'nationality', 'created_at')
    search_fields = ('first_name', 'last_name', 'phone', 'email', 'id_number')
    list_filter = ('id_type', 'nationality')
