from datetime import date, datetime
from decimal import Decimal
from typing import Any

from bson import Decimal128, ObjectId


def serialize_mongodb_value(value: Any) -> Any:
    """Convert MongoDB-specific values into JSON-compatible values."""

    if isinstance(value, Decimal128):
        return str(value.to_decimal())

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, ObjectId):
        return str(value)

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            str(key): serialize_mongodb_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            serialize_mongodb_value(item)
            for item in value
        ]

    if isinstance(value, bytes):
        return value.hex()

    return value


def serialize_mongodb_document(document: dict) -> dict:
    """Serialize a complete MongoDB document."""

    if not isinstance(document, dict):
        raise TypeError("Document must be a dictionary.")

    return {
        str(key): serialize_mongodb_value(value)
        for key, value in document.items()
    }


def serialize_mongodb_documents(documents: list[dict]) -> list[dict]:
    """Serialize multiple MongoDB documents."""

    return [
        serialize_mongodb_document(document)
        for document in documents
    ]


def normalize_field_name(field_name: str) -> str:
    """Normalize a database field name."""

    if not isinstance(field_name, str):
        raise TypeError("Field name must be a string.")

    normalized = field_name.strip()

    if not normalized:
        raise ValueError("Field name cannot be empty.")

    return normalized


def validate_pagination(
    limit: int,
    skip: int = 0,
    maximum_limit: int = 10000,
) -> tuple[int, int]:
    """Validate pagination parameters."""

    if isinstance(limit, bool) or not isinstance(limit, int):
        raise TypeError("Limit must be an integer.")

    if isinstance(skip, bool) or not isinstance(skip, int):
        raise TypeError("Skip must be an integer.")

    if limit < 1 or limit > maximum_limit:
        raise ValueError(
            f"Limit must be between 1 and {maximum_limit}."
        )

    if skip < 0:
        raise ValueError("Skip cannot be negative.")

    return limit, skip


def validate_mongodb_filters(filters: dict) -> dict:
    """Validate the basic structure of MongoDB filters."""

    if not isinstance(filters, dict):
        raise TypeError("Filters must be a dictionary.")

    for key in filters:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Filter keys must be non-empty strings.")

    return filters


def build_pagination_metadata(
    total_records: int,
    page: int,
    page_size: int,
) -> dict:
    """Build pagination metadata."""

    if total_records < 0:
        raise ValueError("Total records cannot be negative.")

    if page < 1:
        raise ValueError("Page must be greater than zero.")

    if page_size < 1:
        raise ValueError("Page size must be greater than zero.")

    total_pages = (
        (total_records + page_size - 1) // page_size
    )

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_previous": page > 1,
        "has_next": page < total_pages,
        "skip": (page - 1) * page_size,
    }


def safe_get(
    document: dict,
    field: str,
    default: Any = None,
) -> Any:
    """Safely retrieve a field from a document."""

    if not isinstance(document, dict):
        return default

    return document.get(field, default)


def remove_mongodb_id(document: dict) -> dict:
    """Return a document without its MongoDB internal ID."""

    if not isinstance(document, dict):
        raise TypeError("Document must be a dictionary.")

    return {
        key: value
        for key, value in document.items()
        if key != "_id"
    }