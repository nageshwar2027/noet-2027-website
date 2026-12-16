import re
from pathlib import Path

from django.core.exceptions import ValidationError

MAX_UPLOAD_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

ALLOWED_RECEIPT_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}

_RECEIPT_CONTENT_TYPES = {
    "pdf": {"application/pdf", "application/x-pdf"},
    "jpg": {"image/jpeg", "image/pjpeg", "image/jpg"},
    "jpeg": {"image/jpeg", "image/pjpeg", "image/jpg"},
    "png": {"image/png", "image/x-png"},
}

_PHONE_PATTERN = re.compile(r"^[+\d][\d\s\-().]{7,24}$")


def normalize_and_validate_mobile(value: str) -> str:
    """Validate and normalize a participant's mobile/contact number."""
    cleaned = re.sub(r"\s+", " ", (value or "").strip())
    if not cleaned:
        raise ValidationError("Mobile/contact number is required.")

    if not _PHONE_PATTERN.match(cleaned):
        raise ValidationError(
            "Please enter a valid mobile/contact number (digits, spaces, +, - allowed)."
        )

    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 10 or len(digits) > 15:
        raise ValidationError(
            "Mobile/contact number must contain between 10 and 15 digits."
        )

    if len(set(digits)) == 1:
        raise ValidationError("Please enter a valid mobile/contact number.")

    return cleaned


def _read_magic_header(file_obj, length: int = 16) -> bytes:
    """Safely read leading bytes from an uploaded/storage file and rewind."""
    pos = None
    try:
        pos = file_obj.tell()
    except Exception:
        pos = None
    try:
        file_obj.seek(0)
    except Exception:
        pass
    header = file_obj.read(length) or b""
    try:
        file_obj.seek(0 if pos is None else pos)
    except Exception:
        pass
    if isinstance(header, str):
        header = header.encode("latin1", errors="ignore")
    return header


def validate_payment_receipt_file(value) -> None:
    """Validate payment receipt format (PDF, JPG, PNG), magic bytes, and size."""
    if not value:
        raise ValidationError("Payment receipt / transaction slip is required.")

    size = getattr(value, "size", None)
    if size is None or size <= 0:
        raise ValidationError("The uploaded payment receipt file is empty.")

    if size > MAX_UPLOAD_SIZE_BYTES:
        raise ValidationError("The payment receipt file must be 10 MB or smaller.")

    ext = Path(getattr(value, "name", "") or "").suffix.lower().lstrip(".")
    if ext not in ALLOWED_RECEIPT_EXTENSIONS:
        raise ValidationError(
            "Payment receipt must be in PDF, JPG, or PNG format."
        )

    content_type = (getattr(value, "content_type", "") or "").split(";")[0].strip().lower()
    if content_type and content_type != "application/octet-stream":
        allowed_types = _RECEIPT_CONTENT_TYPES.get(ext, set())
        if content_type not in allowed_types:
            raise ValidationError(
                "Uploaded file MIME type does not match a valid PDF, JPG, or PNG receipt."
            )

    header = _read_magic_header(value, 16)
    if ext == "pdf" and not header.startswith(b"%PDF-"):
        raise ValidationError("Invalid PDF file. Please upload a genuine PDF receipt.")
    if ext in {"jpg", "jpeg"} and not header.startswith(b"\xff\xd8\xff"):
        raise ValidationError("Invalid JPG file. Please upload a genuine JPG/JPEG image.")
    if ext == "png" and not header.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValidationError("Invalid PNG file. Please upload a genuine PNG image.")


def validate_abstract_document_size(value) -> None:
    """Validate abstract document is non-empty, <= 10 MB, and has valid PDF header when PDF."""
    size = getattr(value, "size", None)
    if size is not None and size <= 0:
        raise ValidationError("The uploaded abstract file is empty.")
    if size is not None and size > MAX_UPLOAD_SIZE_BYTES:
        raise ValidationError("The abstract file must be 10 MB or smaller.")

    ext = Path(getattr(value, "name", "") or "").suffix.lower().lstrip(".")
    if ext == "pdf":
        header = _read_magic_header(value, 16)
        if not header.startswith(b"%PDF-"):
            raise ValidationError("Invalid PDF file. Please upload a genuine PDF document.")
