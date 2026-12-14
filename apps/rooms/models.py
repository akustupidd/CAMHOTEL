from django.db import models
from simple_history.models import HistoricalRecords


class RoomType(models.Model):
    class Code(models.TextChoices):
        SINGLE = 'SINGLE', 'Single'
        DOUBLE = 'DOUBLE', 'Double'
        DELUXE = 'DELUXE', 'Deluxe'
        SUITE = 'SUITE', 'Suite'

    code = models.CharField(max_length=20, choices=Code.choices, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price_per_night_usd = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_night_khr = models.DecimalField(max_digits=14, decimal_places=2)
    max_occupancy = models.PositiveSmallIntegerField(default=2)
    amenities = models.TextField(
        blank=True,
        help_text='Comma-separated amenities, e.g. "WiFi, Air conditioning, TV"'
    )
    photo = models.ImageField(upload_to='room_types/', blank=True, null=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['price_per_night_usd']

    def __str__(self):
        return self.name

    @property
    def amenity_list(self):
        return [a.strip() for a in self.amenities.split(',') if a.strip()]


class RatePlan(models.Model):
    """A seasonal or weekend/weekday price override for a RoomType over a date range.

    When several plans cover the same night, the highest `priority` wins. If none
    apply, RoomType.price_per_night_usd/khr is used.
    """

    room_type = models.ForeignKey(RoomType, on_delete=models.CASCADE, related_name='rate_plans')
    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    price_usd = models.DecimalField(max_digits=10, decimal_places=2)
    price_khr = models.DecimalField(max_digits=14, decimal_places=2)
    priority = models.PositiveSmallIntegerField(
        default=0, help_text='Higher priority wins when two plans cover the same night.'
    )
    weekdays = models.JSONField(
        null=True, blank=True,
        help_text='Optional list of ISO weekdays (1=Monday..7=Sunday) this plan applies to. '
                   'Leave blank to apply to every night in the date range.',
    )
    is_active = models.BooleanField(default=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['room_type', 'start_date']
        indexes = [
            models.Index(fields=['room_type', 'start_date', 'end_date']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F('start_date')),
                name='rate_plan_end_on_or_after_start',
            ),
        ]

    def __str__(self):
        return f'{self.name} ({self.room_type.name}, {self.start_date} to {self.end_date})'

    def covers(self, night):
        if not (self.start_date <= night <= self.end_date):
            return False
        if self.weekdays and night.isoweekday() not in self.weekdays:
            return False
        return True


class Room(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        OCCUPIED = 'OCCUPIED', 'Occupied'
        CLEANING = 'CLEANING', 'Cleaning'
        MAINTENANCE = 'MAINTENANCE', 'Maintenance'

    number = models.CharField(max_length=10, unique=True)
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name='rooms')
    floor = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    notes = models.TextField(blank=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['number']

    def __str__(self):
        return f'Room {self.number} ({self.room_type.name})'
