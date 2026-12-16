from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("conference", "0005_registration_payment_receipt_abstract_title_emaillog"),
    ]

    operations = [
        migrations.AddField(
            model_name="abstractsubmission",
            name="phone",
            field=models.CharField(blank=True, default="", max_length=25),
        ),
        migrations.AddField(
            model_name="abstractsubmission",
            name="theme",
            field=models.CharField(blank=True, default="", max_length=150),
        ),
        migrations.AlterField(
            model_name="emaillog",
            name="email_type",
            field=models.CharField(
                choices=[
                    ("registration_confirmation", "Registration Confirmation"),
                    (
                        "registration_admin_notification",
                        "Registration Organizer Notification",
                    ),
                    ("abstract_confirmation", "Abstract Submission Confirmation"),
                    (
                        "abstract_next_steps",
                        "Abstract Next-Step Registration & Payment",
                    ),
                    ("abstract_admin_notification", "Abstract Organizer Notification"),
                ],
                max_length=50,
            ),
        ),
    ]
