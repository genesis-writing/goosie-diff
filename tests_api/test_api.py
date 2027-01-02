import copy
import http.client
import json
import socket
import threading
import time
import unittest
from importlib.metadata import version
from pathlib import Path

import uvicorn

from goosie_diff.api import app
from goosie_diff.compare import compare_interfaces
from goosie_diff.report import build_report

ROOT = Path(__file__).resolve().parents[1]


class APITests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.server = uvicorn.Server(uvicorn.Config(
            app,
            host="127.0.0.1",
            port=0,
            access_log=False,
            proxy_headers=False,
            ws="none",
            log_level="warning",
        ))

        cls.listener = socket.socket()
        try:
            cls.listener.bind(("127.0.0.1", 0))
            cls.listener.listen(128)
            cls.port = cls.listener.getsockname()[1]
        except OSError:
            cls.listener.close()
            raise

        cls.addClassCleanup(cls.stop_server)

        cls.thread = threading.Thread(
            target=cls.server.run,
            kwargs={"sockets": [cls.listener]},
            daemon=True,
        )
        cls.thread.start()

        deadline = time.monotonic() + 10
        while not cls.server.started:
            if not cls.thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("Test server failed to start.")
            time.sleep(0.05)

        cls.previous = json.loads(
            (ROOT / "examples/previous.json").read_text(encoding="utf-8")
        )
        cls.current = json.loads(
            (ROOT / "examples/modified.json").read_text(encoding="utf-8")
        )

    @classmethod
    def stop_server(cls):
        cls.server.should_exit = True
        thread = getattr(cls, "thread", None)

        if thread is not None and thread.is_alive():
            thread.join(timeout=5)

        cls.listener.close()

        if thread is not None and thread.is_alive():
            raise RuntimeError("Test server did not stop cleanly.")

    def payload(self):
        return {
            "previous": copy.deepcopy(self.previous),
            "current": copy.deepcopy(self.current),
        }

    def request(
        self, body, method="POST", path="/compare",
        content_type="application/json", extra_headers=None
    ):
        headers = {"Content-Type": content_type}
        headers.update(extra_headers or {})

        connection = http.client.HTTPConnection(
            "127.0.0.1", self.port, timeout=10
        )

        try:
            connection.request(
                method, path, body=body, headers=headers
            )
            response = connection.getresponse()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_openapi_metadata(self):
        status, spec = self.request(None, method="GET", path="/openapi.json")

        self.assertEqual(status, 200)
        self.assertEqual(spec["info"]["title"], "Goosie Diff")
        self.assertEqual(spec["info"]["version"], version("goosie-diff"))

    def test_response_cache_control(self):
        body = json.dumps(self.payload())
        cases = (
            ("POST", "/compare", body, {}, 200, None),
            ("GET", "/openapi.json", None, {}, 200, None),
            (
                "POST", "/compare", body,
                {"Host": "example.com"}, 400, "invalid_host",
            ),
            (
                "GET", "/openapi.json", None,
                {"Host": "example.com"}, 400, "invalid_host",
            ),
            (
                "POST", "/compare", body,
                {"Origin": "https://example.com"}, 403, "origin_not_allowed",
            ),
            (
                "GET", "/openapi.json", None,
                {"Origin": "https://example.com"}, 403, "origin_not_allowed",
            ),
        )

        for method, path, payload, headers, expected_status, code in cases:
            with self.subTest(method=method, path=path, headers=headers):
                status, data = self.request(
                    payload, method=method, path=path, extra_headers=headers
                )
                self.assertEqual(status, expected_status)
                if code is not None:
                    self.assertEqual(data["error"]["code"], code)

    def test_valid_comparison(self):
        status, report = self.request(json.dumps(self.payload()))

        expected = build_report(compare_interfaces(
            self.previous["tools"], self.current["tools"]
        ))

        self.assertEqual(status, 200)
        self.assertEqual(report, expected)
        self.assertEqual(len(report["findings"]), 4)

    def test_identical_snapshots(self):
        payload = self.payload()
        payload["current"] = payload["previous"]

        status, report = self.request(json.dumps(payload))

        self.assertEqual(status, 200)
        self.assertEqual(report["findings"], [])

    def test_deterministic_response(self):
        body = json.dumps(self.payload())
        self.assertEqual(self.request(body), self.request(body))

    def test_malformed_json(self):
        self.assertEqual(self.request(b"{")[0], 400)

    def test_duplicate_json_keys(self):
        body = b'{"previous": {}, "previous": {}, "current": {}}'
        status, report = self.request(body)

        self.assertEqual(status, 400)
        self.assertEqual(report["error"]["code"], "invalid_json")

    def test_incomplete_snapshot(self):
        payload = self.payload()
        payload["previous"]["complete"] = False

        self.assertEqual(
            self.request(json.dumps(payload))[0], 400
        )

    def test_duplicate_tool_names(self):
        payload = self.payload()
        tools = payload["previous"]["tools"]
        tools.append(copy.deepcopy(tools[0]))

        self.assertEqual(
            self.request(json.dumps(payload))[0], 400
        )

    def test_invalid_numbers(self):
        for number in ("NaN", "Infinity", "1e400"):
            with self.subTest(number=number):
                body = ('{"previous": ' + number + ', "current": {}}')
                self.assertEqual(self.request(body)[0], 400)

    def test_invalid_utf8(self):
        self.assertEqual(self.request(b"\xff")[0], 400)

    def test_unsupported_method(self):
        self.assertEqual(self.request(b"", method="GET")[0], 405)

    def test_unknown_endpoint(self):
        self.assertEqual(self.request(b"", path="/unknown")[0], 404)

    def test_oversized_request(self):
        body = b" " * (2 * 1024 * 1024 + 1)
        self.assertEqual(self.request(body)[0], 413)

    def test_unsupported_media_type(self):
        self.assertEqual(
            self.request(b"{}", content_type="text/plain")[0],
            415,
        )

    def test_external_browser_origin(self):
        status, _ = self.request(
            json.dumps(self.payload()),
            extra_headers={"Origin": "https://example.com"},
        )
        self.assertEqual(status, 403)

    def test_invalid_host(self):
        status, _ = self.request(
            json.dumps(self.payload()),
            extra_headers={"Host": "example.com"},
        )
        self.assertEqual(status, 400)



    def test_pagination_cursor(self):
        payload = self.payload()
        payload["previous"]["nextCursor"] = None

        status, report = self.request(json.dumps(payload))
        self.assertEqual(status, 400)
        self.assertEqual(report["error"]["code"], "invalid_snapshot")

    def test_invalid_tool_description(self):
        payload = self.payload()
        payload["previous"]["tools"][0]["description"] = 123

        self.assertEqual(
            self.request(json.dumps(payload))[0], 400
        )

    def test_invalid_schema_type(self):
        payload = self.payload()
        payload["previous"]["tools"][0]["inputSchema"]["type"] = "array"

        self.assertEqual(
            self.request(json.dumps(payload))[0], 400
        )

    def test_invalid_request_wrapper(self):
        status, report = self.request("[]")
        self.assertEqual(status, 400)
        self.assertEqual(report["error"]["code"], "invalid_request")

    def test_not_found_error_format(self):
        status, report = self.request(b"", path="/unknown")
        self.assertEqual(status, 404)
        self.assertEqual(report["error"]["code"], "not_found")

    def test_method_error_format(self):
        status, report = self.request(b"", method="GET")
        self.assertEqual(status, 405)
        self.assertEqual(report["error"]["code"], "method_not_allowed")

    def test_invalid_host_on_unknown_route(self):
        status, _ = self.request(
            b"",
            path="/unknown",
            extra_headers=dict(Host="example.com"),
        )
        self.assertEqual(status, 400)



    def test_nested_duplicate_json_keys(self):
        body = (
            b'{"previous":{"complete":true,"tools":[],"tools":[]},'
            b'"current":{"complete":true,"tools":[]}}'
        )

        status, report = self.request(body)

        self.assertEqual(status, 400)
        self.assertEqual(report["error"]["code"], "invalid_json")

    def test_excessive_nesting(self):
        body = b"[" * 10000 + b"0" + b"]" * 10000
        status, report = self.request(body)

        self.assertEqual(status, 400)
        self.assertEqual(report["error"]["code"], "invalid_json")

    def test_invalid_snapshot_messages_omit_tool_metadata(self):
        marker = "synthetic_private_tool"
        tool = {"name": marker, "inputSchema": {"type": "object"}}
        cases = {
            "duplicate": [tool, copy.deepcopy(tool)],
            "missing_schema": [{"name": marker}],
            "wrong_schema_type": [
                {"name": marker, "inputSchema": {"type": "array"}},
            ],
            "wrong_description_type": [{**tool, "description": 123}],
        }

        for label in ("previous", "current"):
            for case, tools in cases.items():
                with self.subTest(label=label, case=case):
                    payload = self.payload()
                    payload[label]["tools"] = copy.deepcopy(tools)
                    status, report = self.request(json.dumps(payload))

                    self.assertEqual(status, 400)
                    self.assertEqual(
                        report,
                        dict(error=dict(
                            code="invalid_snapshot",
                            message=f"Invalid {label} snapshot. Check the snapshot requirements.",
                        )),
                    )
                    self.assertNotIn(marker, json.dumps(report))

    def test_validator_value_error_omits_exception_details(self):
        from unittest.mock import patch

        private_detail = (
            "Traceback: /fictional/internal.py:17 synthetic private detail"
        )
        # Let the first validation succeed to exercise the second label too.
        for label, earlier_results in (("previous", []), ("current", [[]])):
            with self.subTest(label=label):
                with patch(
                    "goosie_diff.api.validate_snapshot",
                    side_effect=[*earlier_results, ValueError(private_detail)],
                ):
                    status, report = self.request(json.dumps(self.payload()))

                self.assertEqual(status, 400)
                self.assertEqual(
                    report,
                    dict(error=dict(
                        code="invalid_snapshot",
                        message=f"Invalid {label} snapshot. Check the snapshot requirements.",
                    )),
                )
                self.assertNotIn("Traceback", json.dumps(report))
                self.assertNotIn("/fictional/internal.py", json.dumps(report))
                self.assertNotIn("synthetic private detail", json.dumps(report))

    def test_unexpected_validator_error_omits_exception_details(self):
        from unittest.mock import patch

        with patch(
            "goosie_diff.api.validate_snapshot",
            side_effect=RuntimeError("synthetic private detail"),
        ):
            status, report = self.request(json.dumps(self.payload()))

        self.assertEqual(status, 500)
        self.assertEqual(
            report,
            dict(error=dict(
                code="internal_error",
                message="An internal error occurred.",
            )),
        )

    def test_unexpected_internal_error(self):
        from unittest.mock import patch

        with patch(
            "goosie_diff.api.build_report",
            side_effect=RuntimeError("synthetic private detail"),
        ):
            status, report = self.request(json.dumps(self.payload()))

        self.assertEqual(status, 500)

        self.assertEqual(
            report,
            dict(error=dict(
                code="internal_error",
                message="An internal error occurred.",
            )),
        )


if __name__ == "__main__":
    unittest.main()
