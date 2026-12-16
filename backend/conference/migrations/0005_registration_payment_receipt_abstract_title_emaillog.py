import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

import conference.validators


class Migration(migrations.Migration):

    dependencies = [
        ("conference", "0004_validate_abstract_document"),
    ]

    operations = [
        migrations.AddField(
            model_name="abstractsubmission",
            name="abstract_title",
            field=models.CharField(blank=True, default="", max_length=300),
        ),
        migrations.AddField(
            model_name="registration",
            name="payment_receipt",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to="payment_receipts/",
                validators=[
                    django.core.validators.FileExtensionValidator(
                        allowed_extensions=["pdf", "jpg", "jpeg", "png"]
                    ),
                    conference.validators.validate_payment_receipt_file,
                ],
            ),
        ),
        migrations.AddField(
            model_name="registration",
            name="payment_verified",
            field=models.BooleanField(
                default=False,
                help_text="Confirm only after verifying the uploaded payment receipt.",
            ),
        ),
        migrations.AlterField(
            model_name="registration",
            name="phone",
            field=models.CharField(blank=True, max_length=25, null=True),
        ),
        migrations.CreateModel(
            name="EmailLog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "email_type",
                    models.CharField(
                        choices=[
                            ("registration_confirmation", "Registration Confirmation"),
                            (
                                "abstract_confirmation",
                                "Abstract Submission Confirmation",
                            ),
                            (
                                "abstract_next_steps",
                                "Abstract Next-Step Registration & Payment",
                            ),
                        ],
                        max_length=50,
                    ),
                ),
                ("recipient_email", models.EmailField(max_length=254)),
                ("subject", models.CharField(max_length=255)),
                ("body_text", models.TextField()),
                ("body_html", models.TextField()),
                ("idempotency_key", models.CharField(max_length=120, unique=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pending"),
                            ("sent", "Sent"),
                            ("failed", "Failed"),
                        ],
                        default="pending",
                        max_length=20,
                    ),
                ),
                ("attempts", models.PositiveIntegerField(default=0)),
                ("max_attempts", models.PositiveIntegerField(default=5)),
                (
                    "provider",
                    models.CharField(blank=True, default="", max_length=50),
                ),
                (
                    "provider_message_id",
                    models.CharField(blank=True, default="", max_length=200),
                ),
                ("last_error", models.TextField(blank=True, default="")),
                ("next_retry_at", models.DateTimeField(blank=True, null=True)),
                ("sent_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "abstract_submission",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="email_logs",
                        to="conference.abstractsubmission",
                    ),
                ),
                (
                    "registration",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="email_logs",
                        to="conference.registration",
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
    ]
