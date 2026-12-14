from django.db import migrations


def backfill_reservations(apps, schema_editor):
    Booking = apps.get_model('bookings', 'Booking')
    Reservation = apps.get_model('bookings', 'Reservation')
    Invoice = apps.get_model('payments', 'Invoice')

    for booking in Booking.objects.all():
        reservation = Reservation.objects.create(
            guest_id=booking.guest_id,
            source=booking.source,
            special_requests=booking.special_requests,
            created_by_id=booking.created_by_id,
        )
        # created_at has auto_now_add=True, so it must be set via a bare update()
        # (bypasses save()) to preserve the original booking's timestamp.
        Reservation.objects.filter(pk=reservation.pk).update(created_at=booking.created_at)

        booking.reservation_id = reservation.id
        booking.save(update_fields=['reservation'])

        Invoice.objects.filter(booking_id=booking.id).update(reservation_id=reservation.id)


def unbackfill_reservations(apps, schema_editor):
    Booking = apps.get_model('bookings', 'Booking')
    Invoice = apps.get_model('payments', 'Invoice')
    Reservation = apps.get_model('bookings', 'Reservation')

    Booking.objects.update(reservation=None)
    Invoice.objects.update(reservation=None)
    Reservation.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ('bookings', '0003_alter_booking_created_by_alter_booking_guest_and_more'),
        ('payments', '0003_historicalinvoice_reservation_invoice_reservation_and_more'),
    ]

    operations = [
        migrations.RunPython(backfill_reservations, unbackfill_reservations),
    ]
