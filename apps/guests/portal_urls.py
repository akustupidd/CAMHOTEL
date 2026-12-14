from django.urls import path

from . import portal_views as views

app_name = 'guest_portal'

urlpatterns = [
    path('register/', views.guest_register, name='register'),
    path('login/', views.guest_login_view, name='login'),
    path('logout/', views.guest_logout_view, name='logout'),
    path('dashboard/', views.guest_dashboard, name='dashboard'),
    path('reservations/<int:reservation_id>/', views.guest_reservation_detail, name='reservation_detail'),
    path('reservations/<int:reservation_id>/cancel/', views.guest_cancel_reservation, name='cancel_reservation'),
]
