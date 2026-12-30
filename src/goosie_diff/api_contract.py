TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {
            "type": "string",
            "minLength": 1,
            "description": "Unique tool name without surrounding whitespace.",
        },
        "description": {
            "type": "string",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {"const": "object"},
            },
            "required": ["type"],
        },
    },
    "required": ["name", "inputSchema"],
}


SNAPSHOT_SCHEMA = {
    "type": "object",
    "properties": {
        "complete": {
            "const": True,
        },
        "tools": {
            "type": "array",
            "items": TOOL_SCHEMA,
        },
    },
    "required": ["complete", "tools"],
    "not": {"required": ["nextCursor"]},
}


COMPARE_REQUEST_SCHEMA = {
    "type": "object",
    "properties": {
        "previous": SNAPSHOT_SCHEMA,
        "current": SNAPSHOT_SCHEMA,
    },
    "required": ["previous", "current"],
    "additionalProperties": False,
}


FINDING_SCHEMA = {
    "type": "object",
    "properties": {
        "tool": {"type": "string"},
        "change_type": {
            "enum": [
                "added",
                "removed",
                "description_changed",
                "input_schema_changed",
            ],
        },
        "previous": {"type": ["string", "object", "null"]},
        "current": {"type": ["string", "object", "null"]},
    },
    "required": ["tool", "change_type", "previous", "current"],
    "additionalProperties": False,
}

SUMMARY_SCHEMA = {
    "type": "object",
    "properties": {
        name: {"type": "integer", "minimum": 0}
        for name in ("added", "removed", "retained", "modified")
    },
    "required": ["added", "removed", "retained", "modified"],
    "additionalProperties": False,
}

REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "scope": {"const": "tool_interfaces"},
        "summary": SUMMARY_SCHEMA,
        "findings": {
            "type": "array",
            "items": FINDING_SCHEMA,
        },
        "retained_tools": {
            "type": "array",
            "items": {"type": "string"},
            "uniqueItems": True,
        },
        "downstream_impact": {"const": "unverified"},
        "runtime_behaviour": {"const": "unverified"},
    },
    "required": [
        "scope",
        "summary",
        "findings",
        "retained_tools",
        "downstream_impact",
        "runtime_behaviour",
    ],
    "additionalProperties": False,
}


def error_schema(*codes):
    return {
        "type": "object",
        "properties": {
            "error": {
                "type": "object",
                "properties": {
                    "code": {"enum": list(codes)},
                    "message": {"type": "string"},
                },
                "required": ["code", "message"],
                "additionalProperties": False,
            },
        },
        "required": ["error"],
        "additionalProperties": False,
    }


COMPARE_DESCRIPTION = (
    "Compare two complete MCP tool snapshots. "
    "Detect changes to tool names, descriptions, and input schemas. "
    "Tool names must be unique within each snapshot. "
    "Completeness is asserted by the caller, not independently verified. "
    "Duplicate JSON keys and non-finite numbers are rejected. "
    "Requires uncompressed UTF-8 JSON, limited to 2 MiB. "
    "Only local requests are supported; browser-origin requests are rejected. "
    "Downstream impact and runtime behaviour are not verified."
)

REQUEST_BODY = {
    "required": True,
    "content": {
        "application/json": {
            "schema": COMPARE_REQUEST_SCHEMA,
            "example": {
                "previous": {"complete": True, "tools": []},
                "current": {"complete": True, "tools": []},
            },
        },
    },
}


def documented_response(description, schema):
    return {
        "description": description,
        "content": {
            "application/json": {"schema": schema},
        },
    }


COMPARE_RESPONSES = {
    200: documented_response(
        "Comparison completed successfully.",
        REPORT_SCHEMA,
    ),
    400: documented_response(
        "Invalid request, JSON, snapshot, or host.",
        error_schema(
            "invalid_request",
            "invalid_json",
            "invalid_snapshot",
            "invalid_host",
        ),
    ),
    403: documented_response(
        "Browser-origin requests are not supported.",
        error_schema("origin_not_allowed"),
    ),
    413: documented_response(
        "Request exceeds the 2 MiB limit.",
        error_schema("request_too_large"),
    ),
    415: documented_response(
        "Unsupported media type or content encoding.",
        error_schema(
            "unsupported_media_type",
            "unsupported_encoding",
        ),
    ),
}


FINDING_SCHEMA["oneOf"] = [
    dict(
        properties=dict(
            change_type=dict(const=kind),
            previous=dict(type=before),
            current=dict(type=after),
        )
    )
    for kind, before, after in (
        ("added", "null", "string"),
        ("removed", "string", "null"),
        ("description_changed", ["string", "null"], ["string", "null"]),
        ("input_schema_changed", "object", "object"),
    )
]

COMPARE_RESPONSES[500] = documented_response(
    "Unexpected internal error.",
    error_schema("internal_error"),
)

COMPARE_DESCRIPTION += (
    " Only names, descriptions, and input schemas are compared. "
    "Full schema compatibility analysis is not performed. "
    "Unknown routes return 404; unsupported methods return 405."
)
