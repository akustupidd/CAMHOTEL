from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField, RangeOperators
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Func, Q, Value
from simple_history.models import HistoricalRecords


class Reservation(models.Model):
    """Groups one or more per-room Bookings placed together in a single transaction."""

    class Source(models.TextChoices):
        WALK_IN = 'WALK_IN', 'Walk-in'
        PHONE = 'PHONE', 'Phone'
        ONLINE = 'ONLINE', 'Online'

    guest = models.ForeignKey('guests.Guest', on_delete=models.PROTECT, related_name='reservations')
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.WALK_IN)
    special_requests = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reservations_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Reservation #{self.pk} - {self.guest}'


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        CHECKED_IN = 'CHECKED_IN', 'Checked-in'
        CHECKED_OUT = 'CHECKED_OUT', 'Checked-out'
        CANCELLED = 'CANCELLED', 'Cancelled'

    # Statuses that count as "the room is spoken for" and must not overlap.
    BLOCKING_STATUSES = [Status.PENDING, Status.CONFIRMED, Status.CHECKED_IN]

    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='bookings')
    room = models.ForeignKey('rooms.Room', on_delete=models.PROTECT, related_name='bookings')
    check_in = models.DateField(db_index=True)
    check_out = models.DateField(db_index=True)
    # Postgres-generated column, kept in sync with check_in/check_out by the DB itself;
    # backs the exclusion constraint that prevents double-booking a room.
    stay_range = models.GeneratedField(
        expression=Func(
            F('check_in'), F('check_out'), Value('[)'),
            function='daterange',
            output_field=DateRangeField(),
        ),
        output_field=DateRangeField(),
        db_persist=True,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    num_guests = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords(excluded_fields=['stay_range'])

    class Meta:
        ordering = ['-check_in']
        indexes = [
            models.Index(fields=['check_in']),
            models.Index(fields=['check_out']),
            models.Index(fields=['room', 'check_in', 'check_out']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(check_out__gt=F('check_in')),
                name='booking_check_out_after_check_in',
            ),
            ExclusionConstraint(
                name='exclude_overlapping_room_bookings',
                expressions=[
                    ('room', RangeOperators.EQUAL),
                    ('stay_range', RangeOperators.OVERLAPS),
                ],
                condition=Q(status__in=['PENDING', 'CONFIRMED', 'CHECKED_IN']),
            ),
        ]

    def __str__(self):
        return f'{self.guest} - Room {self.room.number} ({self.check_in} to {self.check_out})'

    # Read-through accessors onto the parent Reservation, so callers (views, templates,
    # reports) that only ever cared about "the booking's guest/source/etc." don't need
    # to know these now live one hop away on Reservation.
    @property
    def guest(self):
        return self.reservation.guest

    @property
    def source(self):
        return self.reservation.source

    def get_source_display(self):
        return self.reservation.get_source_display()

    @property
    def special_requests(self):
        return self.reservation.special_requests

    @property
    def created_by(self):
        return self.reservation.created_by

    @property
    def invoice(self):
        return getattr(self.reservation, 'invoice', None)

    def clean(self):
        super().clean()
        if self.check_in and self.check_out and self.check_out <= self.check_in:
            raise ValidationError('Check-out date must be after check-in date.')

        if self.room_id and self.check_in and self.check_out:
            overlapping = Booking.objects.filter(
                room_id=self.room_id,
                status__in=self.BLOCKING_STATUSES,
                check_in__lt=self.check_out,
                check_out__gt=self.check_in,
            ).exclude(pk=self.pk)
            if overlapping.exists():
                raise ValidationError(
                    'This room is already booked for an overlapping date range.'
                )

    @property
    def nights(self):
        return (self.check_out - self.check_in).days
