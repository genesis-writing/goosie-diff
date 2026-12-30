import argparse
import json
import sys
from pathlib import Path

from .snapshot import (
    reject_duplicate_keys,
    reject_invalid_constant,
    parse_finite_float,
    validate_snapshot,
)


def load_capture(path: str | Path) -> dict:
    """Load Inspector JSON using existing parsing safeguards."""
    with Path(path).open(encoding="utf-8") as file:
        return json.load(
            file,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_invalid_constant,
            parse_float=parse_finite_float,
        )


def normalize_capture(
    capture: dict, *, confirmed_complete: bool
) -> dict:
    """Convert a supported Inspector capture into a snapshot."""
    if confirmed_complete is not True:
        raise ValueError("Collection completeness must be confirmed.")

    if not isinstance(capture, dict):
        raise ValueError("Capture must be a JSON object.")

    if "error" in capture:
        raise ValueError("Capture contains an error response.")

    if "nextCursor" in capture:
        raise ValueError("Paginated captures are not supported.")

    if set(capture) != {"result"}:
        raise ValueError("Unsupported Inspector capture envelope.")

    result = capture["result"]

    if not isinstance(result, dict):
        raise ValueError("Capture result must be a JSON object.")

    if "nextCursor" in result:
        raise ValueError("Paginated captures are not supported.")

    if set(result) != {"tools"}:
        raise ValueError("Unsupported Inspector result structure.")

    snapshot = {
        "complete": True,
        "tools": result["tools"],
    }

    validate_snapshot(snapshot)

    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Normalize a saved MCP Inspector tool inventory."
    )

    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--confirm-complete",
        action="store_true",
        required=True,
        help="Confirm that collection completed without missing pages.",
    )

    args = parser.parse_args()

    try:
        capture = load_capture(args.input)
        snapshot = normalize_capture(
            capture,
            confirmed_complete=args.confirm_complete,
        )

        content = json.dumps(
            snapshot,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
            allow_nan=False,
        ) + "\n"

        with args.output.open("x", encoding="utf-8") as file:
            file.write(content)

    except RecursionError:
        print("Error: JSON nesting exceeds supported limits.", file=sys.stderr)
        return 1

    except (OSError, ValueError) as error:
        print(f"Error: {str(error)!r}", file=sys.stderr)
        return 1

    print(f"Created snapshot: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
