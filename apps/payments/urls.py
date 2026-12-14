from django.urls import path

from . import views

app_name = 'payments'

urlpatterns = [
    path('invoice/<int:invoice_id>/', views.invoice_detail, name='invoice_detail'),
    path('invoice/<int:invoice_id>/khqr/', views.khqr_payment_screen, name='khqr_payment_screen'),
    path('invoice/<int:invoice_id>/cash/', views.record_cash_payment, name='record_cash_payment'),
    path('invoice/<int:invoice_id>/receipt/', views.receipt_view, name='receipt'),
    path('payment/<int:payment_id>/status/', views.payment_status_api, name='payment_status_api'),
    path('payment/<int:payment_id>/refund/', views.refund_payment, name='refund_payment'),
]
