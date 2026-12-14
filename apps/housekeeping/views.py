from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.rooms.models import Room

from . import services
from .forms import MaintenanceTicketForm
from .models import HousekeepingTask, MaintenanceTicket


@login_required
def board(request):
    tasks = (
        HousekeepingTask.objects.exclude(status=HousekeepingTask.Status.DONE)
        .select_related('room', 'room__room_type', 'assigned_to')
    )
    tickets = (
        MaintenanceTicket.objects.exclude(status__in=[MaintenanceTicket.Status.RESOLVED, MaintenanceTicket.Status.CLOSED])
        .select_related('room', 'room__room_type', 'reported_by', 'assigned_to')
    )
    rooms = Room.objects.select_related('room_type').order_by('number')
    return render(request, 'housekeeping/board.html', {
        'tasks': tasks,
        'tickets': tickets,
        'rooms': rooms,
    })


@login_required
def mark_task_done(request, task_id):
    task = get_object_or_404(HousekeepingTask, pk=task_id)
    if request.method == 'POST' and task.status != HousekeepingTask.Status.DONE:
        services.mark_task_done(task)
        messages.success(request, f'Room {task.room.number} marked clean and available.')
    return redirect('housekeeping:board')


@login_required
def report_issue(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    if request.method == 'POST':
        form = MaintenanceTicketForm(request.POST)
        if form.is_valid():
            services.report_maintenance_issue(
                room, request.user, form.cleaned_data['description'], form.cleaned_data['priority']
            )
            messages.success(request, f'Maintenance ticket opened for Room {room.number}.')
            return redirect('housekeeping:board')
    else:
        form = MaintenanceTicketForm()
    return render(request, 'housekeeping/report_issue.html', {'form': form, 'room': room})


@login_required
def resolve_ticket(request, ticket_id):
    ticket = get_object_or_404(MaintenanceTicket, pk=ticket_id)
    resolvable = ticket.status in (MaintenanceTicket.Status.OPEN, MaintenanceTicket.Status.IN_PROGRESS)
    if request.method == 'POST' and resolvable:
        services.resolve_maintenance_ticket(ticket)
        messages.success(request, f'Ticket resolved -- Room {ticket.room.number} sent for cleaning.')
    return redirect('housekeeping:board')
