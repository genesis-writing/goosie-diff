import json

def extract_names(tools: list[dict]) -> set[str]:
    """Extract and validate unique tool names."""
    if not isinstance(tools, list):
        raise ValueError("Tool inventory must be a list.")

    names = set()

    for tool in tools:
        if not isinstance(tool, dict):
            raise ValueError("Each tool must be a dictionary.")

        name = tool.get("name")

        if not isinstance(name, str) or not name or name != name.strip():
            raise ValueError("Each tool must have a valid name.")

        if name in names:
            raise ValueError(f"Duplicate tool name: {name}")

        names.add(name)

    return names


def compare_tools(previous: list[dict], current: list[dict]) -> dict:
    """Compare two inventories by tool name."""
    previous_names = extract_names(previous)
    current_names = extract_names(current)

    return {
        "added": sorted(current_names - previous_names),
        "removed": sorted(previous_names - current_names),
        "retained": sorted(previous_names & current_names),
    }


def canonical_json(value) -> str:
    """Serialize JSON data consistently for comparison."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def compare_interfaces(previous: list[dict], current: list[dict]) -> dict:
    """Compare tool names, descriptions, and input schemas."""
    result = compare_tools(previous, current)

    previous_tools = {
        tool["name"]: tool for tool in previous
    }

    current_tools = {
        tool["name"]: tool for tool in current
    }

    changes = []

    for name in result["retained"]:
        before = previous_tools[name]
        after = current_tools[name]

        for field, change_type in (
            ("description", "description_changed"),
            ("inputSchema", "input_schema_changed"),
        ):
            old_value = before.get(field)
            new_value = after.get(field)

            if canonical_json(old_value) != canonical_json(new_value):
                changes.append({
                    "tool": name,
                    "change_type": change_type,
                    "previous": old_value,
                    "current": new_value,
                })

    result["changes"] = changes

    return result
