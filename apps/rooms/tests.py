from datetime import date
from decimal import Decimal

from django.test import TestCase

from .models import RatePlan, RoomType
from .services import nightly_rate


class NightlyRateTests(TestCase):
    def setUp(self):
        self.room_type = RoomType.objects.create(
            code=RoomType.Code.DOUBLE, name='Double Room',
            price_per_night_usd=Decimal('35.00'), price_per_night_khr=Decimal('140000.00'),
        )

    def test_falls_back_to_flat_rate_with_no_plan(self):
        self.assertEqual(nightly_rate(self.room_type, date(2026, 6, 1), 'USD'), Decimal('35.00'))

    def test_active_plan_overrides_flat_rate(self):
        RatePlan.objects.create(
            room_type=self.room_type, name='High season', priority=1,
            start_date=date(2026, 6, 10), end_date=date(2026, 6, 20),
            price_usd=Decimal('50.00'), price_khr=Decimal('200000.00'),
        )
        self.assertEqual(nightly_rate(self.room_type, date(2026, 6, 15), 'USD'), Decimal('50.00'))
        # Outside the plan's date range, falls back to the flat rate.
        self.assertEqual(nightly_rate(self.room_type, date(2026, 6, 25), 'USD'), Decimal('35.00'))

    def test_inactive_plan_is_ignored(self):
        RatePlan.objects.create(
            room_type=self.room_type, name='Disabled promo', priority=1, is_active=False,
            start_date=date(2026, 6, 10), end_date=date(2026, 6, 20),
            price_usd=Decimal('10.00'), price_khr=Decimal('40000.00'),
        )
        self.assertEqual(nightly_rate(self.room_type, date(2026, 6, 15), 'USD'), Decimal('35.00'))

    def test_weekday_restricted_plan_only_applies_on_matching_nights(self):
        # Saturday/Sunday-only weekend surcharge.
        RatePlan.objects.create(
            room_type=self.room_type, name='Weekend surcharge', priority=1,
            start_date=date(2026, 6, 1), end_date=date(2026, 6, 30),
            price_usd=Decimal('45.00'), price_khr=Decimal('180000.00'), weekdays=[6, 7],
        )
        saturday = date(2026, 6, 6)
        self.assertEqual(saturday.isoweekday(), 6)
        monday = date(2026, 6, 8)
        self.assertEqual(monday.isoweekday(), 1)

        self.assertEqual(nightly_rate(self.room_type, saturday, 'USD'), Decimal('45.00'))
        self.assertEqual(nightly_rate(self.room_type, monday, 'USD'), Decimal('35.00'))

    def test_higher_priority_plan_wins_on_overlap(self):
        RatePlan.objects.create(
            room_type=self.room_type, name='Season', priority=1,
            start_date=date(2026, 6, 1), end_date=date(2026, 6, 30),
            price_usd=Decimal('50.00'), price_khr=Decimal('200000.00'),
        )
        RatePlan.objects.create(
            room_type=self.room_type, name='Flash sale', priority=5,
            start_date=date(2026, 6, 10), end_date=date(2026, 6, 12),
            price_usd=Decimal('20.00'), price_khr=Decimal('80000.00'),
        )
        self.assertEqual(nightly_rate(self.room_type, date(2026, 6, 11), 'USD'), Decimal('20.00'))
        self.assertEqual(nightly_rate(self.room_type, date(2026, 6, 15), 'USD'), Decimal('50.00'))
