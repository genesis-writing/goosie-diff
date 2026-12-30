# MCP interoperability experiment

## Objective

Verify that the utility detects a real, independently documented
interface change between two releases of the same MCP server.

## Environment

- Everything reference server: 2.2.1 and 2.5.1.
- MCP Inspector: 2.21.0.
- Transport: stdio.
- Negotiated protocol version: 2025-11-25.
- Python: 3.13.
- Collection date: December 29, 2026.

## Method

The original experiment collected tool metadata through MCP Inspector
using initialization and tools/list.

No inspected tools were invoked. Collection used comparable
configuration and the same logical server interface.

Both inventories contained 17 tools. In Phase 3, the saved Inspector
captures were normalized using the new offline helper and compared
without executing either server again.

## Results

| Metric | Self-comparison | Cross-release comparison |
|---|---:|---:|
| Added | 0 | 0 |
| Removed | 0 | 0 |
| Retained | 17 | 17 |
| Modified | 0 | 1 |
| Findings | 0 | 1 |

The utility detected an input schema change in get-resource-reference.

Descriptions within the schema were updated to clarify resource types
and the resource identifier. Parameter types, defaults and enum
values did not change.

Independent upstream evidence:

- https://github.com/modelcontextprotocol/servers/issues/3669
- https://github.com/modelcontextprotocol/servers/pull/5475

Phase 3 reproduced the complete Phase 2 JSON report, preserved all
tool metadata, and verified the original capture hashes.

## Limitations

The experiment demonstrates detection of declared interface changes,
including documentation embedded in schemas. It does not demonstrate
a breaking runtime change or improved agent performance.

Collection completeness is bounded by the original Inspector results,
configuration and permissions.

The original captures remain local. The repository examples are
synthetic; redistribution of third-party captures requires a licensing
and attribution review.

Historical package execution is not required or recommended for
reproducing the offline comparison workflow.
