from django.urls import path

from . import views

app_name = 'guests'

urlpatterns = [
    path('', views.search, name='search'),
    path('<int:guest_id>/', views.detail, name='detail'),
]
