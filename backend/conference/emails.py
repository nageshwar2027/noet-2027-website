import json
import logging
import urllib.error
import urllib.request
from datetime import timedelta
from email.utils import parseaddr
from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.utils import timezone
from django.utils.html import escape

from .models import AbstractSubmission, EmailLog, Registration

logger = logging.getLogger(__name__)

CONFERENCE_FULL_TITLE = (
    "Two-Day National Conference on Net-Zero Emission Technologies for "
    "Sustainable Development: Challenges and Opportunities (NOET-2027)"
)
CONFERENCE_DATES = "29–30 January 2027"
CONFERENCE_VENUE = (
    "Department of Chemical Engineering, IIT (ISM) Dhanbad, "
    "Dhanbad – 826004, Jharkhand, India"
)
CONFERENCE_EMAIL = "n0et@iitism.ac.in"
REGISTRATION_DEADLINE = "20 January 2027"

RETRY_BACKOFF_MINUTES = [1, 5, 15, 60]


def _website_url() -> str:
    return getattr(
        settings, "CONFERENCE_WEBSITE_URL", "https://noet-2027-website.vercel.app"
    ).rstrip("/")


def _reply_to_email() -> str:
    return getattr(settings, "CONFERENCE_REPLY_TO_EMAIL", CONFERENCE_EMAIL)


def _format_ist(dt) -> str:
    if not dt:
        return ""
    local_dt = timezone.localtime(dt)
    return local_dt.strftime("%d %B %Y, %I:%M %p IST")


def _wrap_html(title: str, preheader: str, body_html: str) -> str:
    website = escape(_website_url())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{escape(title)}</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f5f9;font-family:Arial,Helvetica,sans-serif;color:#1e293b;line-height:1.6;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">{escape(preheader)}</div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#f1f5f9;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="620" cellspacing="0" cellpadding="0" style="max-width:620px;width:100%;background-color:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #dbeafe;box-shadow:0 4px 18px rgba(15,23,42,0.06);">
          <tr>
            <td style="background:linear-gradient(135deg,#0d1b2a 0%,#1658b5 100%);padding:24px 28px;color:#ffffff;">
              <p style="margin:0 0 6px 0;font-size:12px;letter-spacing:1.2px;text-transform:uppercase;color:#93c5fd;font-weight:bold;">
                NOET-2027 National Conference
              </p>
              <h1 style="margin:0;font-size:20px;line-height:1.3;color:#ffffff;font-weight:bold;">
                {escape(title)}
              </h1>
              <p style="margin:8px 0 0 0;font-size:13px;color:#dbeafe;">
                {escape(CONFERENCE_DATES)} &nbsp;|&nbsp; IIT (ISM) Dhanbad
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:28px;">
              {body_html}
            </td>
          </tr>
          <tr>
            <td style="background-color:#f8fafc;padding:18px 28px;border-top:1px solid #e2e8f0;font-size:12px;color:#64748b;">
              <p style="margin:0 0 6px 0;">
                <strong>{escape(CONFERENCE_FULL_TITLE)}</strong>
              </p>
              <p style="margin:0 0 4px 0;">
                Venue: {escape(CONFERENCE_VENUE)}
              </p>
              <p style="margin:0;">
                Official Website: <a href="{website}" style="color:#1677ff;text-decoration:none;">{website}</a>
                &nbsp;|&nbsp;
                Correspondence: <a href="mailto:{CONFERENCE_EMAIL}" style="color:#1677ff;text-decoration:none;">{CONFERENCE_EMAIL}</a>
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def _details_table_html(rows: list[tuple[str, str]]) -> str:
    tr_items = []
    for label, value in rows:
        tr_items.append(
            f"""<tr>
              <td style="padding:9px 12px;border-bottom:1px solid #e2e8f0;font-size:13px;font-weight:bold;color:#475569;width:40%;vertical-align:top;">{escape(label)}</td>
              <td style="padding:9px 12px;border-bottom:1px solid #e2e8f0;font-size:13px;color:#0f172a;vertical-align:top;">{escape(value)}</td>
            </tr>"""
        )
    return f"""<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse;margin:16px 0 20px 0;background-color:#f8fbff;border:1px solid #dbeafe;border-radius:8px;">
      {''.join(tr_items)}
    </table>"""


def _notice_box_html(heading: str, text: str, bg: str = "#fffbeb", border: str = "#f59e0b", heading_color: str = "#92400e") -> str:
    return f"""<div style="margin:18px 0;padding:14px 16px;background-color:{bg};border-left:4px solid {border};border-radius:6px;">
      <p style="margin:0 0 4px 0;font-size:13px;font-weight:bold;color:{heading_color};">{escape(heading)}</p>
      <p style="margin:0;font-size:13px;color:#334155;">{escape(text)}</p>
    </div>"""


def build_registration_confirmation_content(registration: Registration) -> tuple[str, str, str]:
    reg_id = registration.registration_code or f"NOET2027-REG-{registration.id}"
    receipt_name = Path(registration.payment_receipt.name).name if registration.payment_receipt else "Uploaded"
    submitted_str = _format_ist(registration.created_at)

    subject = f"NOET-2027 Registration Confirmation – {reg_id} (Payment Verification Pending)"

    rows = [
        ("Registration ID", reg_id),
        ("Participant Name", registration.full_name),
        ("Email Address", registration.email),
        ("Registered Mobile Number", registration.phone or "Not provided"),
        ("Participant Category", registration.participant_type),
        ("Institution / Organization", registration.institution or "Not specified"),
        ("Payment Mode", registration.payment_mode or "Not specified"),
        ("Transaction ID / UTR", registration.transaction_id or "Not specified"),
        ("Payment Receipt Uploaded", f"Received ({receipt_name})"),
        ("Payment Verification Status", "Pending Verification by Organizing Committee"),
        ("Submitted On", submitted_str),
        ("Conference Dates", CONFERENCE_DATES),
        ("Venue", "IIT (ISM) Dhanbad"),
    ]

    disclaimer = (
        "This email confirms receipt of your registration form and uploaded payment slip only. "
        "It does NOT indicate that your payment has been approved or verified. "
        "Your payment receipt is currently pending verification by the NOET-2027 Organizing Committee."
    )

    body_html = f"""
      <p style="margin:0 0 14px 0;font-size:15px;">Dear <strong>{escape(registration.full_name)}</strong>,</p>
      <p style="margin:0 0 14px 0;font-size:14px;">
        Thank you for registering for the <strong>{escape(CONFERENCE_FULL_TITLE)}</strong>.
        We confirm that your registration details and payment receipt / transaction slip have been successfully received and stored.
      </p>
      {_details_table_html(rows)}
      {_notice_box_html("Important Notice Regarding Payment Verification", disclaimer)}
      <p style="margin:16px 0 0 0;font-size:14px;">
        If you have any queries regarding your registration or payment verification, please contact the conference secretariat at
        <a href="mailto:{CONFERENCE_EMAIL}" style="color:#1677ff;">{CONFERENCE_EMAIL}</a> and quote your Registration ID (<strong>{escape(reg_id)}</strong>).
      </p>
      <p style="margin:18px 0 0 0;font-size:14px;">
        Warm regards,<br />
        <strong>NOET-2027 Organizing Committee</strong><br />
        Department of Chemical Engineering, IIT (ISM) Dhanbad
      </p>
    """

    html = _wrap_html(
        "Registration Confirmation",
        f"Registration {reg_id} received (payment verification pending).",
        body_html,
    )

    text_lines = [
        f"Dear {registration.full_name},",
        "",
        f"Thank you for registering for the {CONFERENCE_FULL_TITLE}.",
        "We confirm that your registration details and payment receipt upload have been successfully received.",
        "",
        "Registration Summary:",
        *[f"- {label}: {val}" for label, val in rows],
        "",
        "IMPORTANT NOTICE REGARDING PAYMENT VERIFICATION:",
        disclaimer,
        "",
        f"For any queries, please contact {CONFERENCE_EMAIL} and quote your Registration ID ({reg_id}).",
        "",
        "Warm regards,",
        "NOET-2027 Organizing Committee",
        "Department of Chemical Engineering, IIT (ISM) Dhanbad",
    ]
    return subject, "\n".join(text_lines), html


def build_abstract_confirmation_content(submission: AbstractSubmission) -> tuple[str, str, str]:
    abs_id = submission.abstract_code or f"NOET2027-ABS-{submission.id}"
    doc_name = Path(submission.document.name).name if submission.document else "abstract.pdf"
    ext = Path(doc_name).suffix.lower()
    file_desc = "abstract PDF" if ext == ".pdf" else f"abstract document ({ext.lstrip('.').upper()})"
    submitted_str = _format_ist(submission.submitted_at)
    title_display = submission.abstract_title or "Untitled Abstract"

    subject = f"NOET-2027 Abstract Submission Confirmation – {abs_id}"

    rows = [
        ("Abstract ID", abs_id),
        ("Corresponding Author", submission.name),
        ("Email Address", submission.email),
        ("Mobile / Contact Number", submission.phone or "Not specified"),
        ("Abstract Title", title_display),
        ("Thematic Track", submission.theme or "Not specified"),
        ("Institution / Organization", submission.institution or "Not specified"),
        ("Uploaded File", doc_name),
        ("Submission Date", submitted_str),
        ("Conference Dates", CONFERENCE_DATES),
        ("Venue", "IIT (ISM) Dhanbad"),
    ]

    disclaimer = (
        "Please note that this submission confirmation acknowledges receipt of your abstract only and "
        "does NOT mean acceptance of the abstract for presentation. All submitted abstracts are subject to "
        "peer review, and formal acceptance decisions will be communicated separately by the Organizing Committee."
    )

    body_html = f"""
      <p style="margin:0 0 14px 0;font-size:15px;">Dear <strong>{escape(submission.name)}</strong>,</p>
      <p style="margin:0 0 14px 0;font-size:14px;">
        Thank you for submitting your abstract to the <strong>{escape(CONFERENCE_FULL_TITLE)}</strong>.
        We confirm that your {escape(file_desc)} has been successfully received and securely stored.
      </p>
      {_details_table_html(rows)}
      {_notice_box_html("Peer Review & Acceptance Notice", disclaimer)}
      <p style="margin:16px 0 0 0;font-size:14px;">
        Please retain your Abstract ID (<strong>{escape(abs_id)}</strong>) for all future correspondence at
        <a href="mailto:{CONFERENCE_EMAIL}" style="color:#1677ff;">{CONFERENCE_EMAIL}</a>.
        You will also receive a separate email outlining the next steps for conference registration and fee payment.
      </p>
      <p style="margin:18px 0 0 0;font-size:14px;">
        Warm regards,<br />
        <strong>NOET-2027 Organizing Committee</strong><br />
        Department of Chemical Engineering, IIT (ISM) Dhanbad
      </p>
    """

    html = _wrap_html(
        "Abstract Submission Confirmation",
        f"Abstract {abs_id} received for NOET-2027.",
        body_html,
    )

    text_lines = [
        f"Dear {submission.name},",
        "",
        f"Thank you for submitting your abstract to the {CONFERENCE_FULL_TITLE}.",
        f"We confirm that your {file_desc} has been successfully received and securely stored.",
        "",
        "Abstract Submission Details:",
        *[f"- {label}: {val}" for label, val in rows],
        "",
        "IMPORTANT NOTICE:",
        disclaimer,
        "",
        f"Please quote your Abstract ID ({abs_id}) in all correspondence at {CONFERENCE_EMAIL}.",
        "You will also receive a separate email explaining the next steps for conference registration and fee payment.",
        "",
        "Warm regards,",
        "NOET-2027 Organizing Committee",
        "Department of Chemical Engineering, IIT (ISM) Dhanbad",
    ]
    return subject, "\n".join(text_lines), html


def build_abstract_next_steps_content(submission: AbstractSubmission) -> tuple[str, str, str]:
    abs_id = submission.abstract_code or f"NOET2027-ABS-{submission.id}"
    title_display = submission.abstract_title or "Your Submitted Abstract"
    website = _website_url()
    reg_url = f"{website}/#registration"

    subject = f"NOET-2027 Next Steps: Conference Registration & Fee Payment – {abs_id}"

    fee_rows = [
        ("Industrial Personnel", "₹12,000"),
        ("Faculty & Scientists", "₹8,000"),
        ("Students & Scholars", "₹3,000"),
        ("Others", "₹8,000"),
    ]
    bank_rows = [
        ("Online Registration Deadline", REGISTRATION_DEADLINE),
        ("Bank Name", "Canara Bank, Seraidhela Branch, Dhanbad, 828127"),
        ("Account Name", "IIT ISM CEP ACCOUNT"),
        ("Account Number", "110261358281"),
        ("IFSC Code", "CNRB0000986"),
        ("SWIFT Code", "CNRBINBBBFD"),
        ("UPI ID (QR Code)", "3336765837358281@cnrb"),
        ("Transaction Remark", 'Please mention "DCEP 0137 O & NOET-2027" while making the transaction'),
    ]

    separation_note = (
        "Please note that conference registration and payment verification are separate from abstract submission "
        "and peer review. Submitting a registration and payment receipt does not constitute abstract acceptance, "
        "and uploaded payment slips will be verified independently by the Organizing Committee."
    )

    body_html = f"""
      <p style="margin:0 0 14px 0;font-size:15px;">Dear <strong>{escape(submission.name)}</strong>,</p>
      <p style="margin:0 0 14px 0;font-size:14px;">
        Thank you for submitting your abstract (<strong>{escape(abs_id)}</strong>: <em>{escape(title_display)}</em>)
        to the <strong>{escape(CONFERENCE_FULL_TITLE)}</strong>.
        Your abstract submission has been successfully recorded.
      </p>
      <p style="margin:0 0 14px 0;font-size:14px;">
        <strong>Next Step – Complete Your Conference Registration &amp; Fee Payment:</strong><br />
        To participate in the conference, please complete the online registration process on the official NOET-2027 website:
        <a href="{escape(reg_url)}" style="color:#1677ff;font-weight:bold;">{escape(website)}</a>.
      </p>
      <div style="margin:16px 0;padding:14px 16px;background-color:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;">
        <p style="margin:0 0 8px 0;font-size:14px;font-weight:bold;color:#1e3a8a;">Mandatory Registration Requirements</p>
        <ol style="margin:0;padding-left:20px;font-size:13px;color:#1e293b;">
          <li style="margin-bottom:6px;">Complete the applicable registration fee payment using the official bank details or UPI QR code below.</li>
          <li style="margin-bottom:6px;">Visit <a href="{escape(reg_url)}" style="color:#1677ff;">{escape(reg_url)}</a> and fill in your registration details, including your <strong>mandatory contact/mobile number</strong>.</li>
          <li>Upload your <strong>payment receipt / transaction slip</strong> (PDF, JPG, or PNG format) before submitting the registration form.</li>
        </ol>
      </div>

      <p style="margin:18px 0 6px 0;font-size:14px;font-weight:bold;color:#0f172a;">Official Registration Fees</p>
      {_details_table_html(fee_rows)}

      <p style="margin:18px 0 6px 0;font-size:14px;font-weight:bold;color:#0f172a;">Official Bank &amp; Payment Details</p>
      {_details_table_html(bank_rows)}

      {_notice_box_html("Registration & Verification Policy", separation_note, bg="#f8fafc", border="#1677ff", heading_color="#0f172a")}

      <p style="margin:14px 0 0 0;font-size:14px;">
        <strong>Conference Dates:</strong> {escape(CONFERENCE_DATES)}<br />
        <strong>Venue:</strong> {escape(CONFERENCE_VENUE)}
      </p>
      <p style="margin:14px 0 0 0;font-size:14px;">
        For assistance, please write to <a href="mailto:{CONFERENCE_EMAIL}" style="color:#1677ff;">{CONFERENCE_EMAIL}</a>.
      </p>
      <p style="margin:18px 0 0 0;font-size:14px;">
        Warm regards,<br />
        <strong>NOET-2027 Organizing Committee</strong><br />
        Department of Chemical Engineering, IIT (ISM) Dhanbad
      </p>
    """

    html = _wrap_html(
        "Next Steps: Registration & Fee Payment",
        f"Next steps for conference registration following abstract {abs_id}.",
        body_html,
    )

    text_lines = [
        f"Dear {submission.name},",
        "",
        f"Thank you for submitting your abstract ({abs_id}: {title_display}) to the {CONFERENCE_FULL_TITLE}.",
        "Your abstract submission has been successfully recorded.",
        "",
        "NEXT STEP: COMPLETE YOUR CONFERENCE REGISTRATION & FEE PAYMENT",
        f"Please complete the online registration process on the official website: {website}",
        f"Registration Section: {reg_url}",
        "",
        "Mandatory Registration Requirements:",
        "1. Pay the applicable registration fee using the official bank details or UPI ID below.",
        "2. Fill in the online registration form, including your mandatory contact/mobile number.",
        "3. Upload your payment receipt / transaction slip (PDF, JPG, or PNG) in the registration form.",
        "",
        "Official Registration Fees:",
        *[f"- {k}: {v}" for k, v in fee_rows],
        "",
        "Official Bank & Payment Details:",
        *[f"- {k}: {v}" for k, v in bank_rows],
        "",
        "Important Note:",
        separation_note,
        "",
        f"Conference Dates: {CONFERENCE_DATES}",
        f"Venue: {CONFERENCE_VENUE}",
        f"Contact: {CONFERENCE_EMAIL}",
        "",
        "Warm regards,",
        "NOET-2027 Organizing Committee",
        "Department of Chemical Engineering, IIT (ISM) Dhanbad",
    ]
    return subject, "\n".join(text_lines), html


def _sanitize_error(exc: Exception) -> str:
    msg = str(exc) or exc.__class__.__name__
    for secret_name in ("RESEND_API_KEY", "BREVO_API_KEY", "EMAIL_HOST_PASSWORD"):
        secret_val = getattr(settings, secret_name, "")
        if secret_val and secret_val in msg:
            msg = msg.replace(secret_val, "[REDACTED]")
    return msg[:1000]


def _send_via_resend(email_log: EmailLog) -> str:
    payload = {
        "from": settings.DEFAULT_FROM_EMAIL,
        "to": [email_log.recipient_email],
        "reply_to": _reply_to_email(),
        "subject": email_log.subject,
        "html": email_log.body_html,
        "text": email_log.body_text,
    }
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {settings.RESEND_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "noet-2027-backend/1.0",
        },
        method="POST",
    )
    timeout = getattr(settings, "EMAIL_TIMEOUT", 10)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8") or "{}")
            return str(body.get("id", ""))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:300]
        raise RuntimeError(f"Resend HTTP {exc.code}: {detail}") from exc


def _send_via_brevo(email_log: EmailLog) -> str:
    sender_name, sender_email = parseaddr(settings.DEFAULT_FROM_EMAIL)
    if not sender_email:
        sender_email = _reply_to_email()
    sender_obj = {"email": sender_email}
    if sender_name:
        sender_obj["name"] = sender_name

    payload = {
        "sender": sender_obj,
        "to": [{"email": email_log.recipient_email}],
        "replyTo": {"email": _reply_to_email()},
        "subject": email_log.subject,
        "htmlContent": email_log.body_html,
        "textContent": email_log.body_text,
    }
    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "api-key": settings.BREVO_API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    timeout = getattr(settings, "EMAIL_TIMEOUT", 10)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8") or "{}")
            return str(body.get("messageId", ""))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:300]
        raise RuntimeError(f"Brevo HTTP {exc.code}: {detail}") from exc


def _send_via_django_backend(email_log: EmailLog) -> str:
    msg = EmailMultiAlternatives(
        subject=email_log.subject,
        body=email_log.body_text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email_log.recipient_email],
        reply_to=[_reply_to_email()],
    )
    msg.attach_alternative(email_log.body_html, "text/html")
    sent_count = msg.send(fail_silently=False)
    if sent_count < 1:
        raise RuntimeError("Email backend returned 0 sent messages.")
    return ""


def _resolve_provider_and_send(email_log: EmailLog) -> tuple[str, str]:
    backend = getattr(settings, "EMAIL_BACKEND", "")
    # Honor explicit test/local backends such as locmem, filebased, or dummy
    if any(
        token in backend
        for token in (".locmem.", ".filebased.", ".dummy.")
    ):
        msg_id = _send_via_django_backend(email_log)
        return backend.rsplit(".", 1)[-1], msg_id

    if getattr(settings, "RESEND_API_KEY", ""):
        return "resend", _send_via_resend(email_log)

    if getattr(settings, "BREVO_API_KEY", ""):
        return "brevo", _send_via_brevo(email_log)

    msg_id = _send_via_django_backend(email_log)
    provider_name = backend.rsplit(".", 1)[-1] if backend else "django"
    return provider_name, msg_id


def deliver_email_log(email_log: EmailLog) -> EmailLog:
    """Attempt to send an EmailLog idempotently without raising exceptions."""
    if email_log.status == "sent":
        return email_log

    now = timezone.now()
    try:
        provider, message_id = _resolve_provider_and_send(email_log)
    except Exception as exc:
        safe_err = _sanitize_error(exc)
        attempts = email_log.attempts + 1
        delay_idx = min(attempts - 1, len(RETRY_BACKOFF_MINUTES) - 1)
        next_retry = (
            now + timedelta(minutes=RETRY_BACKOFF_MINUTES[delay_idx])
            if attempts < email_log.max_attempts
            else None
        )
        email_log.status = "failed"
        email_log.attempts = attempts
        email_log.last_error = safe_err
        email_log.next_retry_at = next_retry
        email_log.save(
            update_fields=[
                "status",
                "attempts",
                "last_error",
                "next_retry_at",
                "updated_at",
            ]
        )
        logger.warning(
            "Email delivery failed (id=%s, type=%s, attempt=%s): %s",
            email_log.id,
            email_log.email_type,
            attempts,
            safe_err,
        )
        return email_log

    email_log.status = "sent"
    email_log.attempts = email_log.attempts + 1
    email_log.provider = provider
    email_log.provider_message_id = message_id
    email_log.last_error = ""
    email_log.next_retry_at = None
    email_log.sent_at = now
    email_log.save(
        update_fields=[
            "status",
            "attempts",
            "provider",
            "provider_message_id",
            "last_error",
            "next_retry_at",
            "sent_at",
            "updated_at",
        ]
    )
    logger.info(
        "Email delivered (id=%s, type=%s, provider=%s)",
        email_log.id,
        email_log.email_type,
        provider,
    )
    return email_log


def _queue_and_deliver(
    *,
    email_type: str,
    recipient_email: str,
    subject: str,
    body_text: str,
    body_html: str,
    idempotency_key: str,
    registration: Registration | None = None,
    abstract_submission: AbstractSubmission | None = None,
) -> EmailLog:
    with transaction.atomic():
        email_log, _created = EmailLog.objects.get_or_create(
            idempotency_key=idempotency_key,
            defaults={
                "email_type": email_type,
                "recipient_email": recipient_email,
                "subject": subject,
                "body_text": body_text,
                "body_html": body_html,
                "registration": registration,
                "abstract_submission": abstract_submission,
                "status": "pending",
            },
        )
    return deliver_email_log(email_log)


def send_registration_confirmation_email(registration: Registration) -> EmailLog:
    subject, body_text, body_html = build_registration_confirmation_content(
        registration
    )
    return _queue_and_deliver(
        email_type="registration_confirmation",
        recipient_email=registration.email,
        subject=subject,
        body_text=body_text,
        body_html=body_html,
        idempotency_key=f"reg_confirm:{registration.id}",
        registration=registration,
    )


def send_registration_admin_notification(registration: Registration) -> EmailLog | None:
    organizer_email = getattr(settings, "ORGANIZER_NOTIFICATION_EMAIL", "").strip()
    if not organizer_email:
        return None

    reg_id = registration.registration_code or f"NOET2027-REG-{registration.id}"
    receipt_name = (
        Path(registration.payment_receipt.name).name
        if registration.payment_receipt
        else "None"
    )
    subject = f"[NOET-2027 Admin] New Registration {reg_id} – {registration.full_name}"
    rows = [
        ("Registration ID", reg_id),
        ("Participant Name", registration.full_name),
        ("Email Address", registration.email),
        ("Mobile Number", registration.phone or "Not provided"),
        ("Category", registration.participant_type),
        ("Institution", registration.institution or "Not specified"),
        ("Payment Mode", registration.payment_mode or "Not specified"),
        ("Transaction ID", registration.transaction_id or "Not specified"),
        ("Receipt File", receipt_name),
        ("Submitted On", _format_ist(registration.created_at)),
    ]
    body_html = _wrap_html(
        "New Conference Registration Received",
        f"New registration {reg_id} from {registration.full_name}.",
        f"""
        <p style="margin:0 0 12px 0;font-size:14px;">A new participant registration has been recorded in NOET-2027.</p>
        {_details_table_html(rows)}
        <p style="margin:12px 0 0 0;font-size:13px;">Please review and verify the uploaded payment receipt in Django Admin.</p>
        """,
    )
    body_text = "\n".join(
        [
            f"New NOET-2027 Registration: {reg_id}",
            *[f"- {k}: {v}" for k, v in rows],
            "",
            "Please review and verify the uploaded payment receipt in Django Admin.",
        ]
    )
    return _queue_and_deliver(
        email_type="registration_admin_notification",
        recipient_email=organizer_email,
        subject=subject,
        body_text=body_text,
        body_html=body_html,
        idempotency_key=f"reg_admin_notify:{registration.id}",
        registration=registration,
    )


def send_abstract_submission_emails(
    submission: AbstractSubmission,
) -> tuple[EmailLog, EmailLog]:
    confirm_subj, confirm_text, confirm_html = build_abstract_confirmation_content(
        submission
    )
    confirm_log = _queue_and_deliver(
        email_type="abstract_confirmation",
        recipient_email=submission.email,
        subject=confirm_subj,
        body_text=confirm_text,
        body_html=confirm_html,
        idempotency_key=f"abs_confirm:{submission.id}",
        abstract_submission=submission,
    )

    next_subj, next_text, next_html = build_abstract_next_steps_content(submission)
    next_log = _queue_and_deliver(
        email_type="abstract_next_steps",
        recipient_email=submission.email,
        subject=next_subj,
        body_text=next_text,
        body_html=next_html,
        idempotency_key=f"abs_next_steps:{submission.id}",
        abstract_submission=submission,
    )

    return confirm_log, next_log


def send_abstract_admin_notification(
    submission: AbstractSubmission,
) -> EmailLog | None:
    organizer_email = getattr(settings, "ORGANIZER_NOTIFICATION_EMAIL", "").strip()
    if not organizer_email:
        return None

    abs_id = submission.abstract_code or f"NOET2027-ABS-{submission.id}"
    doc_name = (
        Path(submission.document.name).name if submission.document else "None"
    )
    subject = f"[NOET-2027 Admin] New Abstract {abs_id} – {submission.name}"
    rows = [
        ("Abstract ID", abs_id),
        ("Author Name", submission.name),
        ("Email Address", submission.email),
        ("Mobile Number", submission.phone or "Not specified"),
        ("Abstract Title", submission.abstract_title or "Untitled"),
        ("Thematic Track", submission.theme or "Not specified"),
        ("Institution", submission.institution or "Not specified"),
        ("Document File", doc_name),
        ("Submitted On", _format_ist(submission.submitted_at)),
    ]
    body_html = _wrap_html(
        "New Abstract Submission Received",
        f"New abstract {abs_id} from {submission.name}.",
        f"""
        <p style="margin:0 0 12px 0;font-size:14px;">A new abstract submission has been recorded in NOET-2027.</p>
        {_details_table_html(rows)}
        <p style="margin:12px 0 0 0;font-size:13px;">You can download the abstract document and review details in Django Admin.</p>
        """,
    )
    body_text = "\n".join(
        [
            f"New NOET-2027 Abstract Submission: {abs_id}",
            *[f"- {k}: {v}" for k, v in rows],
            "",
            "You can download the abstract document and review details in Django Admin.",
        ]
    )
    return _queue_and_deliver(
        email_type="abstract_admin_notification",
        recipient_email=organizer_email,
        subject=subject,
        body_text=body_text,
        body_html=body_html,
        idempotency_key=f"abs_admin_notify:{submission.id}",
        abstract_submission=submission,
    )
