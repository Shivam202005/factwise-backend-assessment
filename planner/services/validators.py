
import json
import uuid

from django.utils import timezone
from django.utils.dateparse import parse_datetime


def parse_request(request):
    """Convert a JSON request string into a dictionary."""

    if not isinstance(request, str):
        raise ValueError("Request must be a JSON string.")

    try:
        data = json.loads(request)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON request.") from exc

    if not isinstance(data, dict):
        raise ValueError("Request must contain a JSON object.")

    return data


def validate_string(data, field, max_length, allow_empty=False):
    """Validate required string fields and length constraints."""

    if field not in data:
        raise ValueError(f"Missing required field: {field}")

    value = data[field]

    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string.")

    if not allow_empty and not value.strip():
        raise ValueError(f"{field} cannot be empty.")

    if len(value) > max_length:
        raise ValueError(
            f"{field} cannot exceed {max_length} characters."
        )

    return value.strip()


def validate_id(value, field="id"):
    """Validate that an identifier is a valid UUID."""

    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string.")

    try:
        return uuid.UUID(value)
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError(f"Invalid {field}.") from exc


def get_object(model, value, field="id"):
    """Fetch an object or raise a readable exception."""

    object_id = validate_id(value, field)

    try:
        return model.objects.get(pk=object_id)
    except model.DoesNotExist as exc:
        raise ValueError(
            f"{model.__name__} not found: {value}"
        ) from exc


def validate_datetime(value):
    """Validate and normalize an ISO-8601 datetime."""

    if not isinstance(value, str):
        raise ValueError("creation_time must be a string.")

    try:
        result = parse_datetime(value)
    except ValueError as exc:
        raise ValueError("Invalid creation_time.") from exc

    if result is None:
        raise ValueError(
            "creation_time must use ISO-8601 format."
        )

    if timezone.is_naive(result):
        result = timezone.make_aware(result)

    return result
