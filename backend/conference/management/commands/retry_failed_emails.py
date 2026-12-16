from django.core.management.base import BaseCommand
from django.db.models import F, Q
from django.utils import timezone

from conference.emails import deliver_email_log
from conference.models import EmailLog


class Command(BaseCommand):
    help = "Retry pending or failed conference emails that are eligible for delivery."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Retry eligible failed/pending emails even if next_retry_at is in the future.",
        )

    def handle(self, *args, **options):
        now = timezone.now()
        queryset = EmailLog.objects.filter(
            status__in=["pending", "failed"],
            attempts__lt=F("max_attempts"),
        ).order_by("created_at")

        if not options["force"]:
            queryset = queryset.filter(
                Q(next_retry_at__isnull=True) | Q(next_retry_at__lte=now)
            )

        logs = list(queryset)
        if not logs:
            self.stdout.write("No eligible emails to retry.")
            return

        sent_count = 0
        failed_count = 0
        for log in logs:
            result = deliver_email_log(log)
            if result.status == "sent":
                sent_count += 1
            else:
                failed_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Processed {len(logs)} email(s): {sent_count} sent, {failed_count} failed."
            )
        )
