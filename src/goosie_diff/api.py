import json
from importlib.metadata import version

from fastapi import FastAPI, Request
from fastapi.responses import Response
from starlette.requests import ClientDisconnect
from starlette.exceptions import HTTPException

from .api_contract import (
    COMPARE_DESCRIPTION,
    REQUEST_BODY,
    COMPARE_RESPONSES,
)
from .compare import compare_interfaces
from .report import build_report
from .snapshot import (
    reject_duplicate_keys,
    reject_invalid_constant,
    parse_finite_float,
    validate_snapshot,
)


MAX_REQUEST_BYTES = 2 * 1024 * 1024

app = FastAPI(
    title="Goosie Diff",
    version=version("goosie-diff"),
    debug=False,
    docs_url=None,
    redoc_url=None,
    openapi_url="/openapi.json",
    redirect_slashes=False,
    telemetry={
        "auto_configure": False,
        "tracing": False,
        "metrics": False,
        "logs": False,
    },
)


def json_response(data: dict, status: int = 200) -> Response:
    return Response(
        content=json.dumps(data, allow_nan=False),
        status_code=status,
        media_type="application/json",
        headers={"Cache-Control": "no-store"},
    )


def error_response(status: int, code: str, message: str) -> Response:
    return json_response(
        {"error": {"code": code, "message": message}},
        status,
    )



@app.middleware("http")
async def enforce_local_access(request: Request, call_next):
    server = request.scope.get("server")

    if not server or server[0] != "127.0.0.1":
        return error_response(
            400, "invalid_host", "Use the local API address."
        )

    expected_host = f"127.0.0.1:{server[1]}"

    if request.headers.getlist("host") != [expected_host]:
        return error_response(
            400, "invalid_host", "Use the local API address."
        )

    if request.headers.getlist("origin"):
        return error_response(
            403, "origin_not_allowed",
            "Browser-origin requests are not supported."
        )

    try:
        response = await call_next(request)
    except Exception:
        response = error_response(
            500, "internal_error", "An internal error occurred."
        )
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(HTTPException)
async def handle_http_error(request: Request, error: HTTPException):
    if error.status_code == 404:
        code, message = "not_found", "Endpoint not found."
    elif error.status_code == 405:
        code, message = "method_not_allowed", "HTTP method not allowed."
    else:
        code, message = "http_error", "HTTP request failed."

    response = error_response(error.status_code, code, message)

    if error.headers:
        response.headers.update(error.headers)

    return response


@app.post(
    "/compare",
    summary="Compare snapshots",
    description=COMPARE_DESCRIPTION,
    responses=COMPARE_RESPONSES,
    openapi_extra={"requestBody": REQUEST_BODY},
)
async def compare_snapshots(request: Request) -> Response:
    content_type = request.headers.get("content-type", "")
    if content_type.split(";")[0].strip().lower() != "application/json":
        return error_response(415, "unsupported_media_type", "Use application/json.")

    encoding = request.headers.get("content-encoding", "identity")
    if encoding.lower() != "identity":
        return error_response(415, "unsupported_encoding", "Use uncompressed JSON.")

    body = bytearray()

    try:
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_REQUEST_BYTES:
                return error_response(413, "request_too_large", "Request exceeds 2 MiB.")
            body.extend(chunk)

        payload = json.loads(
            body.decode("utf-8"),
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_invalid_constant,
            parse_float=parse_finite_float,
        )

    except (ValueError, RecursionError, ClientDisconnect):
        return error_response(400, "invalid_json", "Invalid or unsupported JSON request.")

    if not isinstance(payload, dict) or set(payload) != {"previous", "current"}:
        return error_response(400, "invalid_request", "Provide previous and current snapshots.")

    snapshots = {}

    for label in ("previous", "current"):
        try:
            snapshots[label] = validate_snapshot(payload[label])
        except ValueError:
            return error_response(
                400,
                "invalid_snapshot",
                f"Invalid {label} snapshot. Check the snapshot requirements.",
            )

    try:
        result = compare_interfaces(
            snapshots["previous"],
            snapshots["current"],
        )

        return json_response(build_report(result))

    except RecursionError:
        return error_response(400, "invalid_snapshot", "Snapshot nesting exceeds supported limits.")


