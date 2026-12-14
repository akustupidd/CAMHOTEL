from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('api/revenue/', views.revenue_chart_api, name='revenue_chart_api'),
]
