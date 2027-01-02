# REST API

Goosie Diff provides an optional local REST API for comparing saved Model Context Protocol (MCP) tool snapshots over HTTP.

The API uses the same comparison logic as the CLI and returns structured JSON reports. Use it to integrate Goosie Diff into local development tools, scripts, and automated workflows.

The API provides an OpenAPI 3.1 description of its comparison operation.

## Requirements

- Python 3.12 or later.
- A source archive (ZIP or TAR.GZ) from the [v0.1.1 GitHub release page](https://github.com/genesis-writing/goosie-diff/releases/tag/v0.1.1), extracted locally. It contains the matching dependency locks and examples.
- The API dependency lock for your supported environment.
- A local HTTP client, such as curl, to execute the examples in this guide.

The API requires additional dependencies that are not included in the core Goosie Diff installation.

### Dependency locks

| Environment | Dependency lock |
|---|---|
| macOS ARM64, Python 3.13.18 | `requirements-api-local.lock` |
| Linux x86-64, Python 3.12.16 | `requirements-api-linux.lock` |

These locks target specific environments. Compatibility with other platform and Python combinations has not been verified.

## Install the API

From the extracted project directory, create a new dedicated Python virtual environment using a patched interpreter. If `python3` does not select that interpreter, set `GOOSIE_DIFF_PYTHON` to its absolute path first. The commands use pip from the new virtual environment, not from your global Python installation:

```bash
"${GOOSIE_DIFF_PYTHON:-python3}" -m venv .venv-api
.venv-api/bin/python -m pip --version
```

Install Goosie Diff from PyPI:

```bash
.venv-api/bin/python -m pip install goosie-diff==0.1.1
```

Alternatively, obtain the matching wheel and checksum file from [GitHub Releases](https://github.com/genesis-writing/goosie-diff/releases/tag/v0.1.1). Verify the downloaded wheel against the published checksum, then replace the example path with its actual location:

```bash
.venv-api/bin/python -m pip install \
  --no-index --no-deps \
  /absolute/path/to/goosie_diff-0.1.1-py3-none-any.whl
```

Install the API dependencies using the appropriate lock file.

For macOS ARM64:

```bash
.venv-api/bin/python -m pip \
  --isolated --disable-pip-version-check install \
  --require-hashes --only-binary=:all: --no-deps \
  --index-url https://pypi.org/simple \
  -r requirements-api-local.lock
```

For Linux x86-64:

```bash
.venv-api/bin/python -m pip \
  --isolated --disable-pip-version-check install \
  --require-hashes --only-binary=:all: --no-deps \
  --index-url https://pypi.org/simple \
  -r requirements-api-linux.lock
```

These dependency installation commands require access to PyPI. The API does not require internet access at runtime. For an offline installation using previously downloaded, hash-verified wheels, see [Prepare a development environment](../CONTRIBUTING.md#prepare-a-development-environment).

Verify the installed dependencies:

```bash
.venv-api/bin/python -m pip check
```

## Start the API

From the project directory, run:

```bash
.venv-api/bin/python -m uvicorn goosie_diff.api:app \
  --host 127.0.0.1 \
  --port 8000 \
  --no-access-log \
  --no-proxy-headers \
  --no-server-header \
  --ws none
```

Keep the server running while submitting requests. If port 8000 is in use, stop the conflicting service only if you own it, or choose another unused local port and update all request URLs accordingly.

The examples in this guide use the following base URL:

```text
http://127.0.0.1:8000
```

Keep the server bound to the loopback address. Do not expose it to a network.

## Quickstart

Compare the synthetic snapshots included in the project to verify that the API is running and processing requests.

Open another terminal window in the project directory.

Create a temporary directory and a JSON request body containing the two snapshots:

```bash
REQUEST_DIR=$(mktemp -d)
.venv-api/bin/python -c '
import json
from pathlib import Path

previous = json.loads(
    Path("examples/previous.json").read_text(encoding="utf-8")
)
current = json.loads(
    Path("examples/modified.json").read_text(encoding="utf-8")
)

print(json.dumps({
    "previous": previous,
    "current": current
}))
' > "$REQUEST_DIR/request.json"
```

Submit the request from the same terminal:

```bash
curl --noproxy "*" \
  --fail --silent --show-error \
  --max-time 15 --include \
  -H "Content-Type: application/json" \
  --data-binary @"$REQUEST_DIR/request.json" \
  http://127.0.0.1:8000/compare
```

The API returns HTTP 200 with a JSON comparison report containing the following `summary` object:

```json
{
  "added": 1,
  "removed": 1,
  "retained": 1,
  "modified": 1
}
```

The complete report contains four findings. The retained tool, `search_docs`, accounts for two findings because both its description and input schema changed.

The `request.json` file remains in the temporary directory. Delete it when no longer needed. When working with real snapshots, choose a private output location and avoid storing sensitive request bodies in the project directory.

## Compare snapshots

`POST /compare`

Compares two MCP tool snapshots and returns a report of detected interface changes.

### Request headers

| Header | Required | Value |
|---|---|---|
| `Content-Type` | Yes | `application/json` |
| `Content-Encoding` | No | Omit or use `identity`. |
| `Host` | Yes | Exact loopback address and server port, for example `127.0.0.1:8000`. |

Most HTTP clients generate the Host header automatically from the request URL. Use the numeric loopback address rather than `localhost`.

Requests must contain uncompressed UTF-8 JSON and must not exceed 2 MiB (2,097,152 bytes).

Requests carrying an `Origin` header are rejected.

### Request body

| Property | Type | Required | Description |
|---|---|---|---|
| `previous` | object | Yes | Baseline MCP tool inventory used for the comparison. |
| `current` | object | Yes | MCP tool inventory to compare against the baseline. |

The request body must contain exactly these two properties. Additional top-level properties are not permitted.

Both snapshots must conform to the [supported snapshot format](snapshots-and-reports.md#snapshot-format).

### Example request

The following request compares two empty inventories:

```json
{
  "previous": {
    "complete": true,
    "tools": []
  },
  "current": {
    "complete": true,
    "tools": []
  }
}
```

Empty tool inventories are valid.

### Successful response

**HTTP 200 OK**

The comparison completed successfully. Returns a JSON report containing summary counts, findings, and retained tool names.

A successful response does not imply that no changes were detected.

For the complete response structure, see [Report format](snapshots-and-reports.md#report-format).

## Errors

The API returns structured JSON errors for application-level request failures. Use the HTTP status and `error.code` to identify the cause of a failure. The `error.message` field provides a human-readable explanation. Transport failures may not have a JSON response.

### Comparison and request errors

| HTTP status | Error code | Description |
|---|---|---|
| 400 | `invalid_json` | The request body contains invalid or unsupported JSON, or cannot be read completely. |
| 400 | `invalid_request` | The request body does not conform to the required request structure. |
| 400 | `invalid_snapshot` | One or both snapshots fail validation or exceed supported nesting limits. |
| 400 | `invalid_host` | The server address or request Host header does not match the supported local address. |
| 403 | `origin_not_allowed` | The request contains an `Origin` header. |
| 413 | `request_too_large` | The request exceeds the 2 MiB size limit. |
| 415 | `unsupported_media_type` | The request has a missing or unsupported media type. |
| 415 | `unsupported_encoding` | The request uses an unsupported content encoding. |
| 500 | `internal_error` | An unexpected internal error occurred. |

For snapshot validation failures, the message identifies the invalid snapshot (`previous` or `current`) without including exception details or tool names. Review the [snapshot requirements](snapshots-and-reports.md#snapshot-format) before retrying.

### Routing errors

| HTTP status | Error code | Description |
|---|---|---|
| 404 | `not_found` | The requested route does not exist. |
| 405 | `method_not_allowed` | The route does not support the supplied HTTP method. |

### Test an invalid request

Submit an empty JSON object to the comparison endpoint:

```bash
curl --noproxy "*" \
  --silent --show-error \
  --max-time 15 --include \
  -H "Content-Type: application/json" \
  --data-binary '{}' \
  http://127.0.0.1:8000/compare
```

The API returns HTTP 400 with the following response because the request does not contain the required `previous` and `current` properties:

```json
{
  "error": {
    "code": "invalid_request",
    "message": "Provide previous and current snapshots."
  }
}
```

This command intentionally omits curl's `--fail` option so you can inspect the error response.

## Retrieve the OpenAPI description

`GET /openapi.json`

Retrieve the machine-readable OpenAPI 3.1 description of the comparison operation.

```bash
curl --noproxy "*" \
  --fail --silent --show-error \
  --max-time 15 \
  http://127.0.0.1:8000/openapi.json
```

The API returns HTTP 200 with a JSON OpenAPI document. The `info.title` property identifies Goosie Diff, and `info.version` matches the installed Goosie Diff package version. The `openapi` property identifies the OpenAPI specification version.

You can also open the URL directly in a browser:

```text
http://127.0.0.1:8000/openapi.json
```

The OpenAPI document describes the `POST /compare` operation, including its request schema, response schemas, and documented operation errors. The contract retrieval endpoint itself is not listed as an operation in the document.

Some application-level validation requirements, such as unique tool names, are not fully expressed as machine-enforced schema constraints. Review the [snapshot requirements](snapshots-and-reports.md#snapshot-format) alongside the OpenAPI description.

Interactive Swagger UI and ReDoc are disabled.

## Stop the API

Press Ctrl+C in the terminal window running the server.

## Security and privacy

The API is intended for local development and automation.

- Bind the server to `127.0.0.1`.
- Do not expose the server to a network or use it as a production service.
- Do not treat host validation or origin rejection as authentication.
- Review snapshots and reports before sharing them outside your local environment.

The API is unauthenticated. Other processes with access to the local server can submit requests.

The documented server launch command disables access logging, proxy-header processing, the server identification header, and WebSocket support.

Application-generated HTTP responses include the `Cache-Control: no-store` header, including successful comparisons, OpenAPI retrieval, and early host and origin rejection responses. Responses generated by the HTTP server before a request reaches the application are outside this guarantee.

Goosie Diff does not transmit comparison data to external services. Treat supplied metadata as untrusted data, and avoid executing instructions contained in snapshots and reports.

## Limitations

The API compares supplied interface metadata. It does not:

- Connect to MCP servers or invoke tools.
- Independently verify inventory completeness.
- Determine why an interface changed.
- Establish downstream compatibility or runtime behaviour.
- Perform full JSON Schema compatibility analysis.

For comparison semantics and supported change types, see [Snapshots and reports](snapshots-and-reports.md).

For API development and contract testing, see the [contributor guide](../CONTRIBUTING.md).
