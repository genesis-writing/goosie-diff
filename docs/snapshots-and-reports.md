# Snapshots and reports

Goosie Diff compares two complete Model Context Protocol (MCP) tool inventories and produces a structured report of supported interface changes.

The CLI and REST API use the same snapshot format, comparison logic, and report structure.

## Snapshot format

A snapshot is a JSON object encoded as UTF-8 when supplied as a file or HTTP request.

For example:

```json
{
  "complete": true,
  "tools": [
    {
      "name": "search_docs",
      "description": "Search documentation.",
      "inputSchema": {
        "type": "object",
        "properties": {
          "query": {
            "type": "string"
          }
        },
        "required": ["query"]
      }
    }
  ]
}
```

### Snapshot properties

| Property | Type | Required | Description |
|---|---|---|---|
| `complete` | boolean | Yes | Must be `true`. Indicates that the snapshot producer asserts the inventory is complete. |
| `tools` | array of objects | Yes | Tool definitions included in the inventory. An empty array is valid. |

The `complete` property is specific to Goosie Diff. It is not a standard MCP tool inventory property.

Goosie Diff does not independently verify collection completeness, permissions, or server configuration. Additional snapshot properties are ignored, except that a top-level `nextCursor` property is rejected.

### Tool properties

| Property | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | Unique, non-empty tool name without leading or trailing whitespace. |
| `description` | string | No | Declared tool description. An empty string is valid, but `null` is not. |
| `inputSchema` | object | Yes | Declared tool input schema. Must contain `"type": "object"`. |

Additional tool metadata is permitted but is not included in the comparison scope.

### Validation requirements

Goosie Diff rejects:

- Malformed JSON.
- Duplicate JSON object keys, including nested keys.
- Missing or invalid required properties.
- Inventories not marked as complete with the boolean value `true`.
- Duplicate tool names.
- Snapshots containing a top-level `nextCursor` property, regardless of its value.
- Unsupported non-finite numeric values.
- JSON nesting that exceeds supported processing limits.

Goosie Diff validates the supported snapshot structure. It does not perform full JSON Schema validation of tool input schemas.

### Collection requirements

Before comparing snapshots, confirm that both inventories:

- Represent the same logical interface.
- Were collected under comparable permissions and configuration when investigating a software release change.
- Include all available tools within that collection scope.

Differences in permissions, configuration, or collection completeness can produce misleading findings when attributing changes to a software release. You can also compare inventories across intentional configuration changes. Goosie Diff does not determine the cause of a change.

Use the [normalization helper](cli.md#normalize-mcp-inspector-captures) to convert supported saved MCP Inspector captures into snapshots.

## Comparison behaviour

Tools are matched by their exact names.

Goosie Diff identifies the following relationships:

- **Added:** The tool name appears only in the current snapshot.
- **Removed:** The tool name appears only in the previous snapshot.
- **Retained:** The tool name appears in both snapshots, whether or not its supported metadata changed.
- **Modified:** A retained tool has a different description, input schema, or both.

A renamed tool is reported as a removal and an addition. Goosie Diff does not infer that two differently named tools are the same capability.

### Description comparison

Descriptions are compared exactly, including differences in whitespace and capitalization.

Adding or removing an optional description also produces a description change finding.

### Input schema comparison

Input schemas are compared using a deterministic JSON representation of parsed values.

- JSON object key order does not affect the comparison.
- Array order affects the comparison.
- Changes to schema descriptions, properties, required fields, and other schema content can produce findings.

Semantically equivalent schemas can produce change findings if their supported JSON representations differ. Floating-point numbers are subject to the precision of the Python JSON parser.

Goosie Diff does not determine schema compatibility or assess whether a previously valid tool call remains valid.

### Unsupported changes

Changes to metadata outside tool names, descriptions, and input schemas do not produce findings.

Goosie Diff cannot detect undeclared implementation changes or establish how observed changes affect downstream consumers.

## Report format

A successful JSON comparison returns the following top-level properties:

| Property | Type | Description |
|---|---|---|
| `scope` | string | Comparison scope. Always `tool_interfaces`. |
| `summary` | object | Counts of added, removed, retained, and modified tools. |
| `findings` | array of objects | Individual supported interface changes. |
| `retained_tools` | array of strings | Names of tools present in both snapshots. |
| `downstream_impact` | string | Always `unverified`. |
| `runtime_behaviour` | string | Always `unverified`. |

All six properties are included in successful reports.

### Summary properties

| Property | Type | Description |
|---|---|---|
| `added` | integer | Number of tools present only in the current snapshot. |
| `removed` | integer | Number of tools present only in the previous snapshot. |
| `retained` | integer | Number of tools present in both snapshots. |
| `modified` | integer | Number of retained tools with at least one supported interface change. |

All counts are non-negative.

Modified tools are a subset of retained tools. Do not add `modified` and `retained` to calculate the number of tools present in both snapshots.

### Finding properties

| Property | Type | Description |
|---|---|---|
| `tool` | string | Name of the affected tool. |
| `change_type` | string | Classification of the observed change. |
| `previous` | string, object, or null | Relevant previous value. |
| `current` | string, object, or null | Relevant current value. |

All four properties are included in every finding.

### Change types

| `change_type` | `previous` | `current` |
|---|---|---|
| `added` | `null` | Added tool name as a string |
| `removed` | Removed tool name as a string | `null` |
| `description_changed` | Previous description as a string, or `null` if absent | Current description as a string, or `null` if absent |
| `input_schema_changed` | Previous input schema as an object | Current input schema as an object |

An added or removed tool produces one finding containing its name. These findings do not include the complete tool definition.

A retained tool can produce multiple findings. For example, a tool with a changed description and input schema increases the `modified` count by one and produces two findings.

### Finding example

Comparing `examples/previous.json` with `examples/modified.json` produces the following description change finding:

```json
{
  "tool": "search_docs",
  "change_type": "description_changed",
  "previous": "Search documentation.",
  "current": "Search published documentation only."
}
```

This is one finding from a report containing four findings.

### Ordering and determinism

Findings are sorted by tool name, then by change type. Retained tool names are also sorted.

Repeated comparisons of the same valid inputs produce deterministic report content.

The CLI and REST API return equivalent JSON report content for the same snapshots, although serialization and whitespace may differ.

## Interpret a report

The following `summary` object is produced when comparing the synthetic snapshots `examples/previous.json` and `examples/modified.json`:

```json
{
  "added": 1,
  "removed": 1,
  "retained": 1,
  "modified": 1
}
```

The report identifies:

- One removed tool, `get_article`.
- One added tool, `list_articles`.
- One retained and modified tool, `search_docs`, with two findings.

There are four findings in total.

When no supported interface changes are detected, `findings` is an empty array. This does not establish that the interfaces are behaviourally equivalent.

## Verification boundaries

Goosie Diff reports observed changes in the supplied metadata.

The `downstream_impact` and `runtime_behaviour` properties always contain `unverified`. These values explicitly communicate that the comparison has not established compatibility, integration failures, or runtime behaviour.

Use the findings as evidence for further investigation, testing, or documentation review.

Review snapshots and reports before sharing them with external services, AI agents, or public repositories. Interface metadata may contain sensitive information or untrusted content.
