from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class HousekeepingTask(models.Model):
    class TaskType(models.TextChoices):
        CLEANING = 'CLEANING', 'Cleaning'
        TURNOVER = 'TURNOVER', 'Turnover'
        INSPECTION = 'INSPECTION', 'Inspection'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        IN_PROGRESS = 'IN_PROGRESS', 'In progress'
        DONE = 'DONE', 'Done'

    room = models.ForeignKey('rooms.Room', on_delete=models.CASCADE, related_name='housekeeping_tasks')
    task_type = models.CharField(max_length=20, choices=TaskType.choices, default=TaskType.CLEANING)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='housekeeping_tasks'
    )
    scheduled_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['room', 'status']),
        ]

    def __str__(self):
        return f'{self.get_task_type_display()} - Room {self.room.number} ({self.get_status_display()})'


class MaintenanceTicket(models.Model):
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        URGENT = 'URGENT', 'Urgent'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In progress'
        RESOLVED = 'RESOLVED', 'Resolved'
        CLOSED = 'CLOSED', 'Closed'

    room = models.ForeignKey('rooms.Room', on_delete=models.CASCADE, related_name='maintenance_tickets')
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='maintenance_tickets_reported'
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='maintenance_tickets_assigned',
    )
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['room', 'status']),
        ]

    def __str__(self):
        return f'Room {self.room.number} - {self.get_priority_display()} ({self.get_status_display()})'
