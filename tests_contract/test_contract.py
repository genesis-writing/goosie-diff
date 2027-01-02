import copy
import http.client
import json
import os
import socket
import subprocess
import time
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError
from openapi_spec_validator import validate


ROOT = Path(__file__).resolve().parents[1]

SERVER_CODE = """
import socket
import sys
import uvicorn
from goosie_diff.api import app

listener = socket.socket(fileno=int(sys.argv[1]))

config = uvicorn.Config(
    app,
    access_log=False,
    proxy_headers=False,
    server_header=False,
    ws="none",
    log_level="warning",
)

uvicorn.Server(config).run(sockets=[listener])
"""


class ContractTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        value = os.environ.get("GOOSIE_DIFF_API_PYTHON")
        if not value:
            raise RuntimeError("Set GOOSIE_DIFF_API_PYTHON to the API environment's absolute Python path.")
        api_python = Path(value).expanduser()
        if not api_python.is_absolute() or not api_python.is_file() or not os.access(api_python, os.X_OK):
            raise RuntimeError("GOOSIE_DIFF_API_PYTHON must identify an executable Python file.")

        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(128)
            cls.port = listener.getsockname()[1]

            cls.process = subprocess.Popen(
                [
                    str(api_python),
                    "-c",
                    SERVER_CODE,
                    str(listener.fileno()),
                ],
                cwd=ROOT,
                pass_fds=(listener.fileno(),),
            )

        cls.addClassCleanup(cls.stop_server)

        deadline = time.monotonic() + 10

        while time.monotonic() < deadline:
            if cls.process.poll() is not None:
                raise RuntimeError("API server stopped unexpectedly.")

            try:
                status, _, cls.spec = cls.exchange(
                    method="GET",
                    path="/openapi.json",
                )

                if status == 200:
                    break

            except (OSError, http.client.HTTPException):
                pass

            time.sleep(0.05)
        else:
            raise RuntimeError("API server failed to start.")

        cls.operation = cls.spec["paths"]["/compare"]["post"]
        cls.request_media = cls.operation["requestBody"]["content"][
            "application/json"
        ]

    @classmethod
    def stop_server(cls):
        if cls.process.poll() is None:
            cls.process.terminate()

            try:
                cls.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.process.kill()
                cls.process.wait(timeout=5)

    @classmethod
    def exchange(
        cls,
        body=None,
        method="POST",
        path="/compare",
        headers=None,
    ):
        request_headers = {"Content-Type": "application/json"}
        request_headers.update(headers or {})

        connection = http.client.HTTPConnection(
            "127.0.0.1",
            cls.port,
            timeout=5,
        )

        try:
            connection.request(
                method,
                path,
                body=body,
                headers=request_headers,
            )

            response = connection.getresponse()

            return (
                response.status,
                response.getheader("Content-Type"),
                json.loads(response.read()),
            )
        finally:
            connection.close()

    def payload(self):
        return {
            "previous": json.loads(
                (ROOT / "examples/previous.json").read_text()
            ),
            "current": json.loads(
                (ROOT / "examples/modified.json").read_text()
            ),
        }

    def response_schema(self, status):
        return self.operation["responses"][str(status)][
            "content"
        ]["application/json"]["schema"]

    def validate_response(self, response, expected_status):
        status, content_type, data = response

        self.assertEqual(status, expected_status)
        self.assertEqual(
            content_type.split(";")[0],
            "application/json",
        )

        Draft202012Validator(
            self.response_schema(status)
        ).validate(data)

        return data

    def test_openapi_document(self):
        validate(self.spec)

        self.assertTrue(
            self.spec["openapi"].startswith("3.1.")
        )

        self.assertTrue(self.operation["requestBody"]["required"])

        self.assertEqual(
            set(self.operation["responses"]),
            {"200", "400", "403", "413", "415", "500"},
        )

        Draft202012Validator.check_schema(
            self.request_media["schema"]
        )

        for status in self.operation["responses"]:
            Draft202012Validator.check_schema(
                self.response_schema(status)
            )

    def test_fixture_comparison(self):
        payload = self.payload()

        Draft202012Validator(
            self.request_media["schema"]
        ).validate(payload)

        report = self.validate_response(
            self.exchange(json.dumps(payload)),
            200,
        )

        self.assertEqual(len(report["findings"]), 4)

    def test_documented_example(self):
        example = self.request_media["example"]

        Draft202012Validator(
            self.request_media["schema"]
        ).validate(example)

        report = self.validate_response(
            self.exchange(json.dumps(example)),
            200,
        )

        self.assertEqual(report["findings"], [])

    def test_error_responses(self):
        cases = [
            (b"{", {}, 400, "invalid_json"),
            (b"[]", {}, 400, "invalid_request"),
            (
                b'{"previous": {}, "current": {}}',
                {},
                400,
                "invalid_snapshot",
            ),
            (b"{}", {"Host": "example.com"}, 400, "invalid_host"),
            (
                b"{}",
                {"Origin": "https://example.com"},
                403,
                "origin_not_allowed",
            ),
            (
                b" " * (2 * 1024 * 1024 + 1),
                {},
                413,
                "request_too_large",
            ),
            (
                b"{}",
                {"Content-Type": "text/plain"},
                415,
                "unsupported_media_type",
            ),
            (
                b"{}",
                {"Content-Encoding": "gzip"},
                415,
                "unsupported_encoding",
            ),
        ]

        for body, headers, status, code in cases:
            with self.subTest(code=code):
                data = self.validate_response(
                    self.exchange(body, headers=headers),
                    status,
                )

                self.assertEqual(data["error"]["code"], code)

    def test_invalid_snapshot_safe_message_contract(self):
        for label in ("previous", "current"):
            with self.subTest(label=label):
                payload = self.payload()
                payload[label]["complete"] = False

                data = self.validate_response(
                    self.exchange(json.dumps(payload)),
                    400,
                )
                self.assertEqual(
                    data,
                    dict(error=dict(
                        code="invalid_snapshot",
                        message=f"Invalid {label} snapshot. Check the snapshot requirements.",
                    )),
                )

    def test_invalid_request_structure(self):
        payload = self.payload()
        payload["previous"] = [payload["previous"]]

        with self.assertRaises(ValidationError):
            Draft202012Validator(
                self.request_media["schema"]
            ).validate(payload)

        self.validate_response(
            self.exchange(json.dumps(payload)),
            400,
        )

    def test_contract_mismatch_detected(self):
        report = self.validate_response(
            self.exchange(json.dumps(self.payload())),
            200,
        )

        incorrect_schema = copy.deepcopy(
            self.response_schema(200)
        )

        incorrect_schema["properties"]["summary"]["type"] = "array"

        with self.assertRaises(ValidationError):
            Draft202012Validator(
                incorrect_schema
            ).validate(report)




    def test_finding_evidence_types(self):
        report = self.validate_response(
            self.exchange(json.dumps(self.payload())),
            200,
        )

        incorrect_report = copy.deepcopy(report)

        added = next(
            item for item in incorrect_report["findings"]
            if item["change_type"] == "added"
        )

        added["previous"] = "incorrect previous value"

        with self.assertRaises(ValidationError):
            Draft202012Validator(
                self.response_schema(200)
            ).validate(incorrect_report)

    def test_internal_error_schema(self):
        example = dict(error=dict(
            code="internal_error",
            message="An internal error occurred.",
        ))

        Draft202012Validator(
            self.response_schema(500)
        ).validate(example)


if __name__ == "__main__":
    unittest.main()
