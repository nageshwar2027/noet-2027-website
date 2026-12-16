import logging

from django.core.files.storage import default_storage
from django.db import transaction
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from .emails import (
    send_abstract_admin_notification,
    send_abstract_submission_emails,
    send_registration_admin_notification,
    send_registration_confirmation_email,
)
from .models import AbstractSubmission, Registration
from .serializers import AbstractSubmissionSerializer, RegistrationSerializer

logger = logging.getLogger(__name__)


class RegistrationCreateView(generics.CreateAPIView):
    """Public endpoint: create a registration only.

    Deliberately does not expose GET/PUT/PATCH/DELETE for attendee records.
    Organizers manage registrations through Django Admin.
    """

    queryset = Registration.objects.all()
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        saved_receipt_name = None
        try:
            with transaction.atomic():
                registration = serializer.save()
                saved_receipt_name = (
                    registration.payment_receipt.name
                    if registration.payment_receipt
                    else None
                )
                if (
                    not registration.pk
                    or not saved_receipt_name
                    or not registration.payment_receipt.storage.exists(
                        saved_receipt_name
                    )
                ):
                    raise RuntimeError(
                        "Registration payment receipt could not be verified in storage."
                    )
        except Exception:
            if saved_receipt_name:
                try:
                    default_storage.delete(saved_receipt_name)
                except Exception:
                    logger.exception(
                        "Failed to delete orphaned payment receipt %s",
                        saved_receipt_name,
                    )
            raise

        email_status = "sent"
        try:
            email_log = send_registration_confirmation_email(registration)
            if email_log.status != "sent":
                email_status = "pending_retry"
        except Exception:
            logger.exception(
                "Unexpected error dispatching registration confirmation email for id=%s",
                registration.id,
            )
            email_status = "pending_retry"

        try:
            send_registration_admin_notification(registration)
        except Exception:
            logger.exception(
                "Unexpected error dispatching organizer notification email for registration id=%s",
                registration.id,
            )

        return Response(
            {
                "message": (
                    "Registration submitted successfully. Your payment receipt has been "
                    "received and is pending verification."
                ),
                "id": registration.id,
                "registration_id": registration.registration_code,
                "email_status": email_status,
            },
            status=status.HTTP_201_CREATED,
        )


class AbstractSubmissionCreateView(generics.CreateAPIView):
    """Public endpoint for abstract uploads."""

    queryset = AbstractSubmission.objects.all()
    serializer_class = AbstractSubmissionSerializer
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        saved_doc_name = None
        try:
            with transaction.atomic():
                submission = serializer.save()
                saved_doc_name = (
                    submission.document.name if submission.document else None
                )
                if (
                    not submission.pk
                    or not saved_doc_name
                    or not submission.document.storage.exists(saved_doc_name)
                ):
                    raise RuntimeError(
                        "Abstract document could not be verified in storage."
                    )
        except Exception:
            if saved_doc_name:
                try:
                    default_storage.delete(saved_doc_name)
                except Exception:
                    logger.exception(
                        "Failed to delete orphaned abstract document %s",
                        saved_doc_name,
                    )
            raise

        email_status = "sent"
        try:
            confirm_log, next_log = send_abstract_submission_emails(submission)
            if confirm_log.status != "sent" or next_log.status != "sent":
                email_status = "pending_retry"
        except Exception:
            logger.exception(
                "Unexpected error dispatching abstract submission emails for id=%s",
                submission.id,
            )
            email_status = "pending_retry"

        try:
            send_abstract_admin_notification(submission)
        except Exception:
            logger.exception(
                "Unexpected error dispatching organizer notification email for abstract id=%s",
                submission.id,
            )

        return Response(
            {
                "message": "Abstract submitted successfully!",
                "id": submission.id,
                "abstract_id": submission.abstract_code,
                "email_status": email_status,
            },
            status=status.HTTP_201_CREATED,
        )
