import json
import math
from pathlib import Path

from .compare import extract_names


def reject_duplicate_keys(pairs: list) -> dict:
    """Reject ambiguous JSON objects with duplicate keys."""
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")

        result[key] = value

    return result


def reject_invalid_constant(value: str) -> None:
    """Reject non-standard JSON numeric constants."""
    raise ValueError(f"Invalid JSON constant: {value}")


def parse_finite_float(value: str) -> float:
    """Reject numbers outside the supported finite range."""
    number = float(value)

    if not math.isfinite(number):
        raise ValueError(f"Unsupported JSON number: {value}")

    return number


def validate_snapshot(snapshot: dict) -> list[dict]:
    """Validate a complete tool snapshot."""
    if not isinstance(snapshot, dict):
        raise ValueError("Snapshot must be a JSON object.")

    if snapshot.get("complete") is not True:
        raise ValueError("Snapshot must be marked as complete.")

    if "nextCursor" in snapshot:
        raise ValueError("Paginated snapshots are not supported.")

    tools = snapshot.get("tools")

    extract_names(tools)

    for tool in tools:
        schema = tool.get("inputSchema")

        if not isinstance(schema, dict):
            raise ValueError(
                f"Tool {tool['name']} must have an inputSchema object."
            )

        if schema.get("type") != "object":
            raise ValueError(
                f"Tool {tool['name']} must declare an object inputSchema."
            )

        if "description" in tool:
            if not isinstance(tool["description"], str):
                raise ValueError(
                    f"Tool {tool['name']} must have a string description."
                )

    return tools


def load_snapshot(path: str | Path) -> list[dict]:
    """Load and validate a local JSON snapshot."""
    with Path(path).open(encoding="utf-8") as file:
        snapshot = json.load(
            file,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_invalid_constant,
            parse_float=parse_finite_float,
        )

    return validate_snapshot(snapshot)
