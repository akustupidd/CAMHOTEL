from django.utils import timezone

from apps.rooms.models import Room

from .models import HousekeepingTask, MaintenanceTicket


def create_turnover_task(room):
    return HousekeepingTask.objects.create(room=room, task_type=HousekeepingTask.TaskType.TURNOVER)


def mark_task_done(task):
    task.status = HousekeepingTask.Status.DONE
    task.completed_at = timezone.now()
    task.save(update_fields=['status', 'completed_at'])
    task.room.status = Room.Status.AVAILABLE
    task.room.save(update_fields=['status'])


def report_maintenance_issue(room, reported_by, description, priority=MaintenanceTicket.Priority.MEDIUM):
    ticket = MaintenanceTicket.objects.create(
        room=room, reported_by=reported_by, description=description, priority=priority,
    )
    room.status = Room.Status.MAINTENANCE
    room.save(update_fields=['status'])
    return ticket


def resolve_maintenance_ticket(ticket):
    """Resolving a ticket always routes the room through a cleaning task first --
    one single path (HousekeepingTask -> mark_task_done) is what returns a room to
    AVAILABLE, rather than two different code paths reaching the same state."""
    ticket.status = MaintenanceTicket.Status.RESOLVED
    ticket.resolved_at = timezone.now()
    ticket.save(update_fields=['status', 'resolved_at'])
    room = ticket.room
    room.status = Room.Status.CLEANING
    room.save(update_fields=['status'])
    return create_turnover_task(room)
