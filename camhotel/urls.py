"""
URL configuration for camhotel project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.bookings import views as booking_views
from apps.rooms import views as room_views

public_patterns = ([
    path('', room_views.home, name='home'),
    path('rooms/', room_views.room_list, name='room_list'),
    path('book/', booking_views.public_booking_form, name='booking_form'),
    path('book/<int:reservation_id>/confirmation/', booking_views.public_booking_confirmation, name='booking_confirmation'),
], 'public')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include(public_patterns, namespace='public')),
    path('accounts/', include('apps.accounts.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    path('bookings/', include('apps.bookings.urls')),
    path('guests/', include('apps.guests.urls')),
    path('guest/', include('apps.guests.portal_urls')),
    path('payments/', include('apps.payments.urls')),
    path('reports/', include('apps.reports.urls')),
    path('housekeeping/', include('apps.housekeeping.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
