from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import AbstractSubmission, Registration
from .validators import (
    normalize_and_validate_mobile,
    validate_abstract_document_size,
    validate_payment_receipt_file,
)


class RegistrationSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=25,
        error_messages={
            "required": "Mobile/contact number is required.",
            "blank": "Mobile/contact number is required.",
        },
    )
    payment_receipt = serializers.FileField(
        required=True,
        allow_null=False,
        error_messages={
            "required": "Payment receipt / transaction slip upload is required.",
            "null": "Payment receipt / transaction slip upload is required.",
        },
    )

    class Meta:
        model = Registration
        fields = [
            "full_name",
            "email",
            "phone",
            "institution",
            "participant_type",
            "payment_mode",
            "transaction_id",
            "payment_receipt",
        ]

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Please enter your full name.")
        return value

    def validate_email(self, value):
        return value.strip()

    def validate_phone(self, value):
        try:
            return normalize_and_validate_mobile(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)

    def validate_payment_receipt(self, value):
        try:
            validate_payment_receipt_file(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value


class AbstractSubmissionSerializer(serializers.ModelSerializer):
    abstract_title = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=300,
        error_messages={
            "required": "Abstract title is required.",
            "blank": "Abstract title is required.",
        },
    )

    class Meta:
        model = AbstractSubmission
        fields = [
            "id",
            "name",
            "email",
            "institution",
            "abstract_title",
            "document",
            "submitted_at",
        ]
        read_only_fields = ["id", "submitted_at"]

    def validate_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Please enter your full name.")
        return value

    def validate_email(self, value):
        return value.strip()

    def validate_abstract_title(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError(
                "Please enter an abstract title (at least 5 characters)."
            )
        return value

    def validate_document(self, value):
        try:
            validate_abstract_document_size(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value
