from django.core.validators import FileExtensionValidator
from django.db import models

from .validators import (
    validate_abstract_document_size,
    validate_payment_receipt_file,
)


class Registration(models.Model):
    PARTICIPANT_CHOICES = [
        ("Industrial Personnel", "Industrial Personnel"),
        ("Faculty/Scientist", "Faculty/Scientist"),
        ("Student/Scholar", "Student/Scholar"),
        ("Others", "Others"),
    ]

    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    participant_type = models.CharField(
        max_length=50, choices=PARTICIPANT_CHOICES, default="Others"
    )
    institution = models.CharField(max_length=200, blank=True, null=True)
    qualification = models.CharField(max_length=100, blank=True, null=True)
    designation = models.CharField(max_length=100, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    pin = models.CharField(max_length=20, blank=True, null=True)
    phone = models.CharField(max_length=25, blank=True, null=True)
    accommodation = models.BooleanField(default=False)
    payment_mode = models.CharField(max_length=50, blank=True, null=True)
    amount_paid = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payment_date = models.DateField(null=True, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    payment_receipt = models.FileField(
        upload_to="payment_receipts/",
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=["pdf", "jpg", "jpeg", "png"]),
            validate_payment_receipt_file,
        ],
    )
    payment_verified = models.BooleanField(
        default=False,
        help_text="Confirm only after verifying the uploaded payment receipt.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def registration_code(self) -> str:
        return f"NOET2027-REG-{self.id:04d}" if self.id else ""

    def __str__(self):
        return f"{self.full_name} - {self.email}"


class AbstractSubmission(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=25, blank=True, default="")
    institution = models.CharField(max_length=200, blank=True)
    abstract_title = models.CharField(max_length=300, blank=True, default="")
    theme = models.CharField(max_length=150, blank=True, default="")
    document = models.FileField(
        upload_to="abstracts/",
        validators=[
            FileExtensionValidator(allowed_extensions=["pdf", "doc", "docx"]),
            validate_abstract_document_size,
        ],
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    @property
    def abstract_code(self) -> str:
        return f"NOET2027-ABS-{self.id:04d}" if self.id else ""

    def __str__(self):
        return f"{self.name} ({self.email})"


class EmailLog(models.Model):
    EMAIL_TYPE_CHOICES = [
        ("registration_confirmation", "Registration Confirmation"),
        ("registration_admin_notification", "Registration Organizer Notification"),
        ("abstract_confirmation", "Abstract Submission Confirmation"),
        ("abstract_next_steps", "Abstract Next-Step Registration & Payment"),
        ("abstract_admin_notification", "Abstract Organizer Notification"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("sent", "Sent"),
        ("failed", "Failed"),
    ]

    email_type = models.CharField(max_length=50, choices=EMAIL_TYPE_CHOICES)
    recipient_email = models.EmailField()
    subject = models.CharField(max_length=255)
    body_text = models.TextField()
    body_html = models.TextField()
    idempotency_key = models.CharField(max_length=120, unique=True)
    registration = models.ForeignKey(
        Registration,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="email_logs",
    )
    abstract_submission = models.ForeignKey(
        AbstractSubmission,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="email_logs",
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending"
    )
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=5)
    provider = models.CharField(max_length=50, blank=True, default="")
    provider_message_id = models.CharField(max_length=200, blank=True, default="")
    last_error = models.TextField(blank=True, default="")
    next_retry_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.email_type} -> {self.recipient_email} [{self.status}]"
