from django.contrib import admin

from .emails import deliver_email_log
from .models import AbstractSubmission, EmailLog, Registration


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = (
        "registration_code",
        "full_name",
        "email",
        "phone",
        "participant_type",
        "transaction_id",
        "has_payment_receipt",
        "payment_verified",
        "created_at",
    )
    search_fields = ("full_name", "email", "phone", "institution", "transaction_id")
    list_filter = ("created_at", "participant_type", "payment_verified")
    readonly_fields = ("registration_code", "created_at")

    @admin.display(boolean=True, description="Receipt")
    def has_payment_receipt(self, obj):
        return bool(obj.payment_receipt and obj.payment_receipt.name)


@admin.register(AbstractSubmission)
class AbstractSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "abstract_code",
        "name",
        "email",
        "phone",
        "abstract_title",
        "theme",
        "institution",
        "submitted_at",
    )
    search_fields = ("name", "email", "phone", "abstract_title", "theme", "institution")
    list_filter = ("submitted_at", "theme")
    readonly_fields = ("abstract_code", "submitted_at")


@admin.action(description="Retry selected failed/pending emails")
def retry_selected_emails(modeladmin, request, queryset):
    retried = 0
    sent = 0
    for email_log in queryset.exclude(status="sent"):
        retried += 1
        result = deliver_email_log(email_log)
        if result.status == "sent":
            sent += 1
    modeladmin.message_user(
        request,
        f"Retried {retried} email(s); {sent} delivered successfully.",
    )


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "email_type",
        "recipient_email",
        "status",
        "attempts",
        "provider",
        "sent_at",
        "created_at",
    )
    list_filter = ("status", "email_type", "provider", "created_at")
    search_fields = ("recipient_email", "subject", "idempotency_key", "last_error")
    readonly_fields = (
        "idempotency_key",
        "registration",
        "abstract_submission",
        "attempts",
        "provider",
        "provider_message_id",
        "last_error",
        "next_retry_at",
        "sent_at",
        "created_at",
        "updated_at",
    )
    actions = [retry_selected_emails]
