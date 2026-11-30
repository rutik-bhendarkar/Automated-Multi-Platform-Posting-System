"""Validation utilities for the prospect discovery application."""


def validate_query(query: str) -> str:
    """Validate and clean a query string.

    Args:
        query: The raw query string.

    Returns:
        Cleaned query string.

    Raises:
        ValueError: If the query is invalid.
    """
    if not query:
        raise ValueError("Query must not be empty")

    # Trim whitespace
    trimmed = query.strip()

    # Check for empty after trimming
    if not trimmed:
        raise ValueError("Query must not be whitespace only")

    # Check maximum length (500 characters)
    max_length = 500
    if len(trimmed) > max_length:
        raise ValueError(f"Query must not exceed {max_length} characters")

    return trimmed


def validate_target_type(target_type: str) -> str:
    """Validate the target type.

    Args:
        target_type: The target type to validate.

    Returns:
        Validated target type.

    Raises:
        ValueError: If the target type is invalid.
    """
    valid_types = ["individual", "business", "organization", "unknown"]
    if target_type not in valid_types:
        raise ValueError(
            f"target_type must be one of: {', '.join(valid_types)}"
        )
    return target_type