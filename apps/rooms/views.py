from django.shortcuts import render

from .models import Room, RoomType


def home(request):
    featured_types = RoomType.objects.all()[:3]
    available_rooms = Room.objects.filter(status=Room.Status.AVAILABLE).count()
    return render(request, 'rooms/home.html', {
        'featured_types': featured_types,
        'available_rooms': available_rooms,
    })


def room_list(request):
    room_types = RoomType.objects.all()
    return render(request, 'rooms/room_list.html', {'room_types': room_types})
