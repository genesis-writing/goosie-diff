def build_report(result: dict) -> dict:
    """Convert comparison results into a structured report."""
    findings = []

    for name in result["removed"]:
        findings.append({
            "tool": name,
            "change_type": "removed",
            "previous": name,
            "current": None,
        })

    for name in result["added"]:
        findings.append({
            "tool": name,
            "change_type": "added",
            "previous": None,
            "current": name,
        })

    findings.extend(result["changes"])

    findings.sort(
        key=lambda finding: (
            finding["tool"],
            finding["change_type"],
        )
    )

    return {
        "scope": "tool_interfaces",
        "summary": {
            "added": len(result["added"]),
            "removed": len(result["removed"]),
            "retained": len(result["retained"]),
            "modified": len({
                change["tool"]
                for change in result["changes"]
            }),
        },
        "findings": findings,
        "retained_tools": result["retained"],
        "downstream_impact": "unverified",
        "runtime_behaviour": "unverified",
    }
