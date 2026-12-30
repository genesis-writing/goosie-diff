import argparse
import json
import sys

from .snapshot import load_snapshot
from .compare import compare_interfaces
from .report import build_report



def format_text(report: dict) -> str:
    """Format a structured report for human readers."""
    summary = report["summary"]

    lines = [
        "MCP tool interface comparison",
        "",
        f"Added:    {summary['added']}",
        f"Removed:  {summary['removed']}",
        f"Retained: {summary['retained']}",
        f"Modified: {summary['modified']}",
        "",
        "Findings:",
    ]

    if not report["findings"]:
        lines.append("  No supported interface changes detected.")

    for finding in report["findings"]:
        change_type = finding["change_type"]
        name = finding["tool"]

        if change_type == "added":
            lines.append(f"  + {name!r}")

        elif change_type == "removed":
            lines.append(f"  - {name!r}")

        else:
            lines.append(f"  ~ {name!r}: {change_type}")

            before = json.dumps(
                finding["previous"], sort_keys=True
            )

            after = json.dumps(
                finding["current"], sort_keys=True
            )

            lines.append(f"    Previous: {before}")
            lines.append(f"    Current:  {after}")

    lines.extend(["", "Retained tools:"])

    for name in report["retained_tools"]:
        lines.append(f"  = {name!r}")

    lines.extend([
        "",
        "Scope: tool names, descriptions, and input schemas.",
        "Downstream impact: unverified.",
        "Runtime behaviour: unverified.",
    ])

    return "\n".join(lines)



def main() -> int:
    """Run the command-line interface."""
    parser = argparse.ArgumentParser(
        description="Compare two saved MCP tool inventories."
    )

    parser.add_argument(
        "previous",
        help="Path to the previous JSON snapshot.",
    )

    parser.add_argument(
        "current",
        help="Path to the current JSON snapshot.",
    )

    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text).",
    )

    args = parser.parse_args()

    try:
        previous = load_snapshot(args.previous)
        current = load_snapshot(args.current)

        result = compare_interfaces(previous, current)
        report = build_report(result)

        if args.format == "json":
            print(json.dumps(report, indent=2))
        else:
            print(format_text(report))

        return 0

    except RecursionError:
        print("Error: JSON nesting exceeds supported limits.", file=sys.stderr)
        return 1

    except (OSError, ValueError) as error:
        print(f"Error: {str(error)!r}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
