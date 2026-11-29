from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from marketplace.models import Booking, InAppNotification


class Command(BaseCommand):
    help = "Close payment_due bookings older than --days that have no payment or only a failed one."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=14)

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=options["days"])
        stale = Booking.objects.filter(status=Booking.Status.PAYMENT_DUE, created_at__lt=cutoff).filter(
            Q(sandbox_payment__isnull=True) | Q(sandbox_payment__status="failed"))
        count = 0
        for booking in stale:
            booking.status = Booking.Status.CLOSED_NO_PAYMENT
            booking.save(update_fields=["status"])
            InAppNotification.objects.create(
                recipient=booking.customer, booking=booking, kind=InAppNotification.Kind.BOOKING,
                message="Your booking was closed because payment was not completed.")
            count += 1
        self.stdout.write(f"Closed {count} stale booking(s).")
