import json
import shutil
import tempfile
from unittest.mock import patch

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from .emails import send_abstract_submission_emails, send_registration_confirmation_email
from .models import AbstractSubmission, EmailLog, Registration


def _make_pdf_file(name="receipt.pdf"):
    return SimpleUploadedFile(
        name,
        b"%PDF-1.4\n% minimal valid pdf content\n",
        content_type="application/pdf",
    )


def _make_png_file(name="receipt.png"):
    return SimpleUploadedFile(
        name,
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",
        content_type="image/png",
    )


def _make_jpg_file(name="receipt.jpg"):
    return SimpleUploadedFile(
        name,
        b"\xff\xd8\xff\xe0\x00\x10JFIF",
        content_type="image/jpeg",
    )


class PublicApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self._media_dir = tempfile.mkdtemp()
        self._override = override_settings(
            MEDIA_ROOT=self._media_dir,
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        )
        self._override.enable()

    def tearDown(self):
        self._override.disable()
        shutil.rmtree(self._media_dir, ignore_errors=True)

    def test_health(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_registration_rejects_missing_mobile_or_receipt(self):
        get_response = self.client.get("/api/register/")
        self.assertEqual(get_response.status_code, 405)

        # Missing phone and payment_receipt
        missing_both = self.client.post(
            "/api/register/",
            {
                "full_name": "Test Participant",
                "email": "test@example.com",
                "institution": "IIT ISM",
                "participant_type": "Others",
            },
            format="multipart",
        )
        self.assertEqual(missing_both.status_code, 400)
        self.assertIn("phone", missing_both.json())
        self.assertIn("payment_receipt", missing_both.json())
        self.assertEqual(Registration.objects.count(), 0)

        # Invalid mobile number
        bad_phone = self.client.post(
            "/api/register/",
            {
                "full_name": "Test Participant",
                "email": "test@example.com",
                "phone": "12345",
                "participant_type": "Others",
                "payment_receipt": _make_pdf_file(),
            },
            format="multipart",
        )
        self.assertEqual(bad_phone.status_code, 400)
        self.assertIn("phone", bad_phone.json())
        self.assertEqual(Registration.objects.count(), 0)

        # Disallowed file format / spoofed PDF header
        bad_ext = self.client.post(
            "/api/register/",
            {
                "full_name": "Test Participant",
                "email": "test@example.com",
                "phone": "+91 9876543210",
                "participant_type": "Others",
                "payment_receipt": SimpleUploadedFile(
                    "malware.exe", b"MZ...", content_type="application/octet-stream"
                ),
            },
            format="multipart",
        )
        self.assertEqual(bad_ext.status_code, 400)
        self.assertIn("payment_receipt", bad_ext.json())
        self.assertEqual(Registration.objects.count(), 0)

        spoofed_pdf = self.client.post(
            "/api/register/",
            {
                "full_name": "Test Participant",
                "email": "test@example.com",
                "phone": "+91 9876543210",
                "participant_type": "Others",
                "payment_receipt": SimpleUploadedFile(
                    "fake.pdf", b"NOT A PDF", content_type="application/pdf"
                ),
            },
            format="multipart",
        )
        self.assertEqual(spoofed_pdf.status_code, 400)
        self.assertIn("payment_receipt", spoofed_pdf.json())
        self.assertEqual(Registration.objects.count(), 0)

    def test_registration_success_stores_receipt_and_sends_confirmation_email(self):
        for receipt in (_make_pdf_file(), _make_png_file(), _make_jpg_file()):
            mail.outbox.clear()
            response = self.client.post(
                "/api/register/",
                {
                    "full_name": "Asha Kumari",
                    "email": "asha@example.com",
                    "phone": "+91 9876543210",
                    "institution": "IIT (ISM) Dhanbad",
                    "participant_type": "Student/Scholar",
                    "payment_mode": "UPI",
                    "transaction_id": "UTR99887766",
                    "payment_receipt": receipt,
                },
                format="multipart",
            )
            self.assertEqual(response.status_code, 201)
            payload = response.json()
            self.assertIn("registration_id", payload)
            self.assertEqual(payload["email_status"], "sent")
            self.assertNotIn("email", payload)
            self.assertNotIn("phone", payload)

            self.assertEqual(len(mail.outbox), 1)
            sent_msg = mail.outbox[0]
            self.assertEqual(sent_msg.to, ["asha@example.com"])
            self.assertIn("NOET-2027", sent_msg.subject)
            self.assertIn("Asha Kumari", sent_msg.body)
            self.assertIn("+91 9876543210", sent_msg.body)
            self.assertIn("29–30 January 2027", sent_msg.body)
            self.assertIn("IIT (ISM) Dhanbad", sent_msg.body)
            self.assertIn("pending verification", sent_msg.body.lower())
            self.assertIn("does not indicate", sent_msg.body.lower())

        reg = Registration.objects.first()
        self.assertTrue(bool(reg.payment_receipt.name))
        self.assertFalse(reg.payment_verified)

        # Idempotency check: re-invoking confirmation does not duplicate email
        mail.outbox.clear()
        send_registration_confirmation_email(reg)
        self.assertEqual(len(mail.outbox), 0)

    def test_abstract_submission_and_two_separate_emails(self):
        invalid = SimpleUploadedFile(
            "abstract.exe", b"not an accepted document", content_type="application/octet-stream"
        )
        invalid_response = self.client.post(
            "/api/submit-abstract/",
            {
                "name": "Test Participant",
                "email": "author@example.com",
                "institution": "IIT ISM",
                "abstract_title": "Green Hydrogen Storage Systems",
                "document": invalid,
            },
            format="multipart",
        )
        self.assertEqual(invalid_response.status_code, 400)
        self.assertEqual(AbstractSubmission.objects.count(), 0)

        valid_pdf = _make_pdf_file("abstract.pdf")
        valid_response = self.client.post(
            "/api/submit-abstract/",
            {
                "name": "Dr. Vikram Rao",
                "email": "vikram@example.com",
                "institution": "IIT (ISM) Dhanbad",
                "abstract_title": "Catalytic Carbon Capture Using Novel Sorbents",
                "document": valid_pdf,
            },
            format="multipart",
        )
        self.assertEqual(valid_response.status_code, 201)
        data = valid_response.json()
        self.assertEqual(AbstractSubmission.objects.count(), 1)
        self.assertIn("abstract_id", data)
        self.assertEqual(data["email_status"], "sent")

        self.assertEqual(len(mail.outbox), 2)
        confirm_email, next_email = mail.outbox[0], mail.outbox[1]

        self.assertEqual(confirm_email.to, ["vikram@example.com"])
        self.assertIn("Dr. Vikram Rao", confirm_email.body)
        self.assertIn(data["abstract_id"], confirm_email.body)
        self.assertIn("Catalytic Carbon Capture Using Novel Sorbents", confirm_email.body)
        self.assertIn("does not mean acceptance", confirm_email.body.lower())

        self.assertEqual(next_email.to, ["vikram@example.com"])
        self.assertIn("Next Step", next_email.subject)
        self.assertIn("https://noet-2027-website.vercel.app", next_email.body)
        self.assertIn("IIT ISM CEP ACCOUNT", next_email.body)
        self.assertIn("110261358281", next_email.body)
        self.assertIn("CNRB0000986", next_email.body)
        self.assertIn("29–30 January 2027", next_email.body)
        self.assertIn("separate from abstract submission", next_email.body.lower())

        # Idempotency check: re-invoking does not duplicate either email
        mail.outbox.clear()
        submission = AbstractSubmission.objects.first()
        send_abstract_submission_emails(submission)
        self.assertEqual(len(mail.outbox), 0)

    def test_email_failure_does_not_lose_record_and_retries_safely(self):
        with patch(
            "conference.emails._resolve_provider_and_send",
            side_effect=RuntimeError("SMTP temporarily down"),
        ):
            response = self.client.post(
                "/api/register/",
                {
                    "full_name": "Meera Nair",
                    "email": "meera@example.com",
                    "phone": "9876543210",
                    "institution": "NIT Trichy",
                    "participant_type": "Faculty/Scientist",
                    "payment_receipt": _make_pdf_file(),
                },
                format="multipart",
            )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["email_status"], "pending_retry")
        self.assertEqual(Registration.objects.count(), 1)
        log = EmailLog.objects.get(recipient_email="meera@example.com")
        self.assertEqual(log.status, "failed")
        self.assertEqual(log.attempts, 1)
        self.assertIn("SMTP temporarily down", log.last_error)

        # Now retry with working backend
        call_command("retry_failed_emails", "--force")
        log.refresh_from_db()
        self.assertEqual(log.status, "sent")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["meera@example.com"])

    def test_abstract_endpoint_is_post_only(self):
        response = self.client.get("/api/submit-abstract/")
        self.assertEqual(response.status_code, 405)

    def test_abstract_rejects_missing_title(self):
        response = self.client.post(
            "/api/submit-abstract/",
            {
                "name": "Test Participant",
                "email": "author@example.com",
                "institution": "IIT ISM",
                "document": _make_pdf_file("abstract.pdf"),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("abstract_title", response.json())
        self.assertEqual(AbstractSubmission.objects.count(), 0)

    def test_historical_rows_without_new_fields_remain_intact(self):
        legacy_reg = Registration.objects.create(
            full_name="Legacy Attendee",
            email="legacy@example.com",
            participant_type="Others",
        )
        legacy_abs = AbstractSubmission.objects.create(
            name="Legacy Author",
            email="legacy_author@example.com",
            document=_make_pdf_file("legacy.pdf"),
        )
        self.assertIsNone(legacy_reg.phone)
        self.assertFalse(bool(legacy_reg.payment_receipt.name))
        self.assertEqual(legacy_abs.abstract_title, "")
        self.assertIn("Legacy Attendee", str(legacy_reg))
        self.assertIn("Legacy Author", str(legacy_abs))

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        BREVO_API_KEY="secret-brevo-key-123",
        RESEND_API_KEY="",
        DEFAULT_FROM_EMAIL="NOET-2027 Secretariat <n0et@iitism.ac.in>",
    )
    def test_brevo_provider_dispatch_and_secret_redaction(self):
        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self):
                return json.dumps({"messageId": "<brevo-msg-001@brevo.com>"}).encode(
                    "utf-8"
                )

        captured = {}

        def fake_urlopen(req, timeout=10):
            captured["url"] = req.full_url
            captured["headers"] = dict(req.header_items())
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return FakeResp()

        with patch("conference.emails.urllib.request.urlopen", side_effect=fake_urlopen):
            response = self.client.post(
                "/api/register/",
                {
                    "full_name": "Rohan Das",
                    "email": "rohan@example.com",
                    "phone": "+91 9123456789",
                    "institution": "IIT (ISM) Dhanbad",
                    "participant_type": "Student/Scholar",
                    "payment_receipt": _make_pdf_file(),
                },
                format="multipart",
            )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(captured["url"], "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(captured["body"]["to"], [{"email": "rohan@example.com"}])
        self.assertEqual(
            captured["body"]["sender"],
            {"email": "n0et@iitism.ac.in", "name": "NOET-2027 Secretariat"},
        )
        log = EmailLog.objects.get(recipient_email="rohan@example.com")
        self.assertEqual(log.provider, "brevo")
        self.assertEqual(log.provider_message_id, "<brevo-msg-001@brevo.com>")
        self.assertEqual(log.status, "sent")

        # Verify secret is redacted if an error message ever echoes it
        with patch(
            "conference.emails.urllib.request.urlopen",
            side_effect=RuntimeError("Auth failed for key secret-brevo-key-123"),
        ):
            abs_resp = self.client.post(
                "/api/submit-abstract/",
                {
                    "name": "Priya Sen",
                    "email": "priya@example.com",
                    "abstract_title": "Green Ammonia Synthesis Pathways",
                    "document": _make_pdf_file("priya.pdf"),
                },
                format="multipart",
            )
        self.assertEqual(abs_resp.status_code, 201)
        self.assertEqual(abs_resp.json()["email_status"], "pending_retry")
        err_log = EmailLog.objects.filter(recipient_email="priya@example.com").first()
        self.assertNotIn("secret-brevo-key-123", err_log.last_error)
        self.assertIn("[REDACTED]", err_log.last_error)
