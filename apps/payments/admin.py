from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Invoice, Payment


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ('created_at', 'paid_at')


@admin.register(Invoice)
class InvoiceAdmin(SimpleHistoryAdmin):
    list_display = ('invoice_number', 'reservation', 'currency', 'total_amount', 'status', 'created_at')
    list_filter = ('status', 'currency')
    search_fields = ('invoice_number', 'reservation__guest__first_name', 'reservation__guest__last_name')
    readonly_fields = ('invoice_number', 'created_at', 'updated_at')
    autocomplete_fields = ('reservation',)
    inlines = [PaymentInline]


@admin.register(Payment)
class PaymentAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'invoice', 'method', 'amount', 'currency', 'status', 'created_at', 'paid_at')
    list_filter = ('method', 'status', 'currency')
    search_fields = ('invoice__invoice_number', 'khqr_md5', 'bakong_transaction_ref')
    readonly_fields = ('created_at', 'paid_at')
