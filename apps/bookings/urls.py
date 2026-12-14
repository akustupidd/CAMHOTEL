from django.urls import path

from . import views

app_name = 'bookings'

urlpatterns = [
    path('', views.list_view, name='list'),
    path('calendar/', views.calendar_view, name='calendar'),
    path('new/', views.staff_create, name='create'),
    path('reservations/<int:reservation_id>/', views.reservation_detail_view, name='reservation_detail'),
    path('<int:booking_id>/', views.detail_view, name='detail'),
    path('<int:booking_id>/confirm/', views.confirm_action, name='confirm'),
    path('<int:booking_id>/check-in/', views.check_in_action, name='check_in'),
    path('<int:booking_id>/check-out/', views.check_out_action, name='check_out'),
    path('<int:booking_id>/cancel/', views.cancel_action, name='cancel'),
]
