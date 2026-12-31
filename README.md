# Goosie Diff

<img src="https://raw.githubusercontent.com/genesis-writing/goosie-diff/v0.1.1/docs/assets/goosie-mascot.png" alt="Goosie, a pink inspector robot holding a magnifying glass and wearing a goose sticker." width="220">

*Small tool. Sharp eye.*

[![PyPI version](https://img.shields.io/pypi/v/goosie-diff)](https://pypi.org/project/goosie-diff/)

Goosie Diff is a local-first utility for detecting changes between saved Model Context Protocol (MCP) tool inventories.

Compare two snapshots to identify changes to tool names, descriptions, and input schemas. Review the findings yourself or consume structured JSON reports in your development and automation workflows.

## Features

- Detect added and removed tools.
- Identify description and input schema changes in retained tools.
- Validate supported snapshot structures.
- Normalize saved MCP Inspector tool inventories.
- Generate human-readable and JSON reports.
- Compare snapshots programmatically through an optional local REST API with an OpenAPI 3.1 contract.

The core comparison runs locally, uses Python's standard library, and produces deterministic results without external service calls or AI inference.

## Requirements

- Python 3.12 or later.
- Two complete MCP tool snapshots in the supported JSON format.

The core utility has no third-party runtime dependencies. The optional REST API requires separately installed dependencies.

### Verified environments

The v0.1.0 release was verified in the following configurations:

| Operating system | Architecture | Python |
|---|---|---|
| macOS (local) | ARM64 | 3.13.18 |
| Linux (local) | x86-64 | 3.12.16 |
| Ubuntu 24.04 (GitHub Actions) | x86-64 | 3.12.16 |

All three environments passed the 95-test suite using installed wheels. macOS verification was performed with Wi-Fi disconnected. See the [release notes](https://github.com/genesis-writing/goosie-diff/releases/tag/v0.1.1) for v0.1.1 verification results.

## Installation

Install Goosie Diff from PyPI or a GitHub release wheel. The core installation does not require the source repository.

Create and activate a new Python virtual environment (on macOS or Linux). Use a patched Python interpreter. If `python3` does not select that interpreter, set `GOOSIE_DIFF_PYTHON` to its absolute path before running the commands:

```bash
"${GOOSIE_DIFF_PYTHON:-python3}" -m venv .venv
source .venv/bin/activate
```

### Install from PyPI

Install the version that corresponds to this guide:

```bash
python -m pip install goosie-diff==0.1.1
```

### Install from a release wheel

Alternatively, download the wheel and checksum file from [GitHub Releases](https://github.com/genesis-writing/goosie-diff/releases/tag/v0.1.1). Verify the wheel against the published checksum before installing it. Replace the example path with the actual location of your wheel file:

```bash
python -m pip install --no-index --no-deps \
  /absolute/path/to/goosie_diff-0.1.1-py3-none-any.whl
```

Installation from the downloaded wheel does not require internet access.

To build a wheel locally, see [Prepare a development environment](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/CONTRIBUTING.md#prepare-a-development-environment).

### Verify the installation

After installing using either method, run:

```bash
goosie-diff --help
```

The command displays the supported arguments and output formats.

## Quickstart

Compare the supplied synthetic snapshots to see how Goosie Diff detects interface changes.

The examples are not included in the wheel. On the [v0.1.1 GitHub release page](https://github.com/genesis-writing/goosie-diff/releases/tag/v0.1.1), download a source archive (ZIP or TAR.GZ). Extract the archive, then navigate to the extracted project directory. Keep the virtual environment from the installation procedure active.

### Compare two snapshots

From the project directory, with the virtual environment active, run:

```bash
goosie-diff examples/previous.json examples/modified.json
```

The report contains four findings:

| Tool | Change |
|---|---|
| `get_article` | Removed |
| `list_articles` | Added |
| `search_docs` | Description changed |
| `search_docs` | Input schema changed |

The `search_docs` tool is retained and modified. It accounts for two findings because both its description and input schema changed.

### Generate a JSON report

Use the `--format json` option to generate a structured report:

```bash
goosie-diff examples/previous.json \
  examples/modified.json --format json
```

The report's `summary` object contains:

```json
{
  "added": 1,
  "removed": 1,
  "retained": 1,
  "modified": 1
}
```

The complete report also includes individual findings, previous and current values, retained tool names, and verification status fields.

A successful comparison returns exit code `0`, regardless of whether changes were detected. When integrating Goosie Diff into automation, inspect the report's `findings` array to determine whether changes occurred.

## Documentation

| Document | Description |
|---|---|
| [CLI reference](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/docs/cli.md) | Command syntax, output formats, exit codes, and Inspector capture normalization. |
| [Snapshots and reports](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/docs/snapshots-and-reports.md) | Supported input structures, comparison behaviour, and report fields. |
| [REST API](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/docs/api.md) | Local server setup, request and response formats, error codes, and OpenAPI description. |
| [MCP interoperability experiment](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/docs/interoperability-experiment.md) | Results from comparing saved tool inventories from two releases of an MCP reference server. |

## Limitations

Goosie Diff compares declared interface metadata from two supplied snapshots.

It does not:

- Connect to MCP servers or invoke their tools.
- Independently verify snapshot completeness.
- Determine whether a change is breaking or affects downstream integrations.
- Verify runtime behaviour or perform security analysis.
- Compare third-party REST APIs or OpenAPI descriptions.

Collect snapshots from the same logical interface under comparable permissions and configuration. Incomplete or inconsistent inventories can lead to misleading findings.

## Privacy and security

Snapshots and reports are processed locally. The core utility does not require credentials, collect telemetry, or transmit data to external services.

Tool descriptions, schemas, and generated reports may contain sensitive information or untrusted content. Review them before sharing them with external services, AI agents, or public repositories.

The optional REST API is unauthenticated and intended for local use only. Do not expose it to a network or use it as a production service.

## Contributing

See the [contributor guide](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/CONTRIBUTING.md) for development setup, testing, and verification instructions.

## Licence

Goosie Diff's software and technical documentation are available under the [MIT licence](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/LICENSE), to the extent that the project holds applicable licensable rights.

Third-party dependencies retain their original licences. See the [third-party notices](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/THIRD-PARTY-NOTICES.md).

The mascot and branding are subject to a separate [brand usage policy](https://github.com/genesis-writing/goosie-diff/blob/v0.1.1/BRAND.md).

## AI-assisted development

Goosie Diff is a personal software development and learning project directed by Genesis Sorto.

Genesis established the product direction, made technical and creative decisions, performed hands-on verification, contributed to the API documentation, and reviewed the project's technical documentation.

AI authored the software implementation, automated tests, automation, and initial technical documentation, and generated the artwork. Documentation was refined through collaborative technical and editorial review.

The utility itself does not use AI to perform comparisons.
