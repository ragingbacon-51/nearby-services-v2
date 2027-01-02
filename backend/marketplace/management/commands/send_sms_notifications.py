from django.core.management.base import BaseCommand, CommandError

from marketplace.sms_notifications import send_pending


class Command(BaseCommand):
    help = "Send pending opt-in booking SMS notifications."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50)

    def handle(self, *args, **options):
        limit = options["limit"]
        if not 1 <= limit <= 500:
            raise CommandError("--limit must be between 1 and 500.")
        try:
            send_pending(limit)
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
