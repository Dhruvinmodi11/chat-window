"""
Utility functions for database operations
Eliminates code duplication across database functions
"""

import json
from datetime import datetime


def to_json_string(data):
    """
    Convert any data type to JSON string for JSONB database columns

    Args:
        data: Any data type (dict, str, list, etc.)

    Returns:
        str: JSON formatted string ready for database insertion

    Examples:
        >>> to_json_string({"name": "John"})
        '{"name": "John"}'

        >>> to_json_string("Hello")
        '{"content": "Hello"}'
    """
    if isinstance(data, dict):
        return json.dumps(data)
    elif isinstance(data, str):
        try:
            # Try to parse as JSON first, then re-stringify to ensure valid JSON
            parsed = json.loads(data)
            return json.dumps(parsed)
        except json.JSONDecodeError:
            # If not valid JSON, wrap in a simple structure
            return json.dumps({"content": data})
    elif isinstance(data, list):
        return json.dumps(data)
    else:
        # For any other type, convert to string and wrap
        return json.dumps({"content": str(data)})


def escape_sql_string(value):
    """
    Escape single quotes in strings for SQL queries
    This prevents SQL syntax errors when strings contain apostrophes

    Args:
        value: String value to escape

    Returns:
        str: Escaped string safe for SQL insertion

    Examples:
        >>> escape_sql_string("John's Data")
        "John''s Data"

        >>> escape_sql_string(None)
        ""
    """
    if value is None:
        return ""
    return str(value).replace("'", "''")


def parse_iso_timestamp(timestamp_str):
    """
    Parse ISO format timestamp string to Python datetime object
    Handles both UTC (Z) and timezone offset formats

    Args:
        timestamp_str: ISO format timestamp string

    Returns:
        datetime: Timezone-aware datetime object

    Examples:
        >>> parse_iso_timestamp("2024-01-15T10:30:00Z")
        datetime.datetime(2024, 1, 15, 10, 30, tzinfo=...)

        >>> parse_iso_timestamp("2024-01-15T10:30:00+00:00")
        datetime.datetime(2024, 1, 15, 10, 30, tzinfo=...)
    """
    if not timestamp_str:
        return None
    # Replace 'Z' with '+00:00' for ISO format compatibility
    normalized = timestamp_str.replace('Z', '+00:00')
    return datetime.fromisoformat(normalized)


def format_database_response(success, data=None, error=None):
    """
    Standardize database operation responses
    All database functions should return consistent format

    Args:
        success: Boolean indicating if operation succeeded
        data: Data to return on success (optional)
        error: Error message on failure (optional)

    Returns:
        dict: Standardized response dictionary

    Examples:
        >>> format_database_response(True, data={"id": "123"})
        {"success": True, "data": {"id": "123"}}

        >>> format_database_response(False, error="User not found")
        {"success": False, "error": "User not found"}
    """
    response = {"success": success}

    if success and data is not None:
        response["data"] = data
    elif not success and error is not None:
        response["error"] = error

    return response
