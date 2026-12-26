"""Portable checks; no sockets, model files, GPU, account or real data."""

import json
import tempfile
import unittest
from collections.abc import Callable
from contextlib import redirect_stderr
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from probe_runtime_contract import (
    FictionalOrder,
    checked_source,
    loopback_endpoint,
    main,
    probe,
)
from pydantic import BaseModel


@dataclass
class Request:
    instructions: str
    data: dict
    schema: type[BaseModel]
    name: str


class ContractDouble:
    """Test-only stand-in; actual MEP adapter checked separately at source pin."""

    def __init__(
        self, client: httpx.Client, endpoint: str, key: str, limit: int
    ) -> None:
        self.client, self.endpoint, self.key, self.limit = client, endpoint, key, limit

    def generate(self, model: str, request: Request) -> tuple[BaseModel, dict]:
        assert not self.key
        response = self.client.post(
            f"{self.endpoint}/chat/completions",
            json={
                "model": model,
                "messages": request.data,
                "response_format": {
                    "type": "json_schema",
                    "schema": request.schema.model_json_schema(),
                },
                "max_tokens": self.limit,
            },
        )
        response.raise_for_status()
        return request.schema.model_validate(response.json()), {}


class ProbeTests(unittest.TestCase):
    def run_probe(
        self, handler: Callable[[httpx.Request], httpx.Response]
    ) -> dict[str, str]:
        return probe(
            "http://127.0.0.1:8080/v1",
            "fixture",
            5,
            ContractDouble,
            Request,
            transport=httpx.MockTransport(handler),
        )

    def test_source_commit_and_clean_checkout(self) -> None:
        digest = "a" * 40
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp).resolve()
            (source / "app").mkdir()
            (source / "app" / "providers.py").write_text(
                "# fictional", encoding="utf-8"
            )
            outputs = [str(source), digest, ""]
            with patch(
                "probe_runtime_contract.subprocess.run",
                side_effect=[SimpleNamespace(stdout=s + "\n") for s in outputs],
            ):
                self.assertEqual(checked_source(source, digest), source)
            outputs[-1] = " M app/providers.py"
            with (
                patch(
                    "probe_runtime_contract.subprocess.run",
                    side_effect=[SimpleNamespace(stdout=s + "\n") for s in outputs],
                ),
                self.assertRaises(ValueError),
            ):
                checked_source(source, digest)

    def test_confirmation_required_before_source_or_network(self) -> None:
        args = [
            "probe",
            "--source",
            "unused",
            "--source-commit",
            "a" * 40,
            "--endpoint",
            "http://127.0.0.1:8080/v1",
            "--model",
            "fixture",
            "--report",
            "unused.json",
        ]
        with (
            patch("sys.argv", args),
            patch("probe_runtime_contract.checked_source") as source,
            patch("probe_runtime_contract.probe") as call,
            redirect_stderr(StringIO()),
            self.assertRaises(SystemExit) as exc,
        ):
            main()
        self.assertEqual(exc.exception.code, 2)
        source.assert_not_called()
        call.assert_not_called()

    def test_existing_report_prevents_call(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "source"
            source.mkdir()
            report = root / "report.json"
            report.write_text("previous evidence", encoding="utf-8")
            args = [
                "probe",
                "--source",
                str(source),
                "--source-commit",
                "a" * 40,
                "--endpoint",
                "http://127.0.0.1:8080/v1",
                "--model",
                "fixture",
                "--report",
                str(report),
                "--confirm-one-synthetic-call",
            ]
            with (
                patch("sys.argv", args),
                patch("probe_runtime_contract.checked_source", return_value=source),
                patch("probe_runtime_contract.probe") as call,
                redirect_stderr(StringIO()),
            ):
                result = main()
            self.assertEqual(result, 2)
            self.assertEqual(report.read_text(encoding="utf-8"), "previous evidence")
            call.assert_not_called()

    def test_strict_loopback(self) -> None:
        for valid in ("http://127.0.0.1:8080/v1", "http://[::1]:8080/v1"):
            self.assertEqual(loopback_endpoint(valid), valid)
        for value in (
            "https://example.invalid/v1",
            "http://localhost:8080/v1",
            "http://127.0.0.1:0/v1",
            "http://127.0.0.1:65536/v1",
            "http://127.0.0.1:8080/v1?x=1",
            "http://127.0.0.1:8080/v1/",
            "http://user@127.0.0.1:8080/v1",
            "http://127.0.0.1:8080/v1#x",
            "http://127.0.0.1:8080/v1\n",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                loopback_endpoint(value)

    def test_synthetic_schema_and_credential_free(self) -> None:
        calls = []

        def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            self.assertEqual(
                str(request.url), "http://127.0.0.1:8080/v1/chat/completions"
            )
            self.assertNotIn("authorization", request.headers)
            body = json.loads(request.content)
            self.assertEqual(
                body["response_format"]["schema"], FictionalOrder.model_json_schema()
            )
            self.assertEqual(
                body["messages"]["message"], "Pedido de prueba: 2 kg de tomates."
            )
            return httpx.Response(
                200, json={"sku": "P001", "quantity": 2, "unit": "kg"}
            )

        self.assertEqual(
            self.run_probe(handler),
            {"status": "PASS", "reason": "fictional_record_matched"},
        )
        self.assertEqual(len(calls), 1)

    def test_schema_refusal_and_no_raw_error(self) -> None:
        for body in (
            {"sku": "P001", "quantity": "2", "unit": "kg"},
            {
                "sku": "P001",
                "quantity": 2,
                "unit": "kg",
                "private": "should-not-return",
            },
            {"sku": "P002", "quantity": 2, "unit": "kg"},
        ):
            result = self.run_probe(
                lambda _request, body=body: httpx.Response(200, json=body)
            )
            self.assertEqual(result, {
                "status": "FAIL", "reason": "response_contract",
                "diagnostic": "schema_or_json_validation",
            })

    def test_sanitized_model_error_classification(self) -> None:
        class ModelError(ValueError):
            def __init__(self, code: str) -> None:
                self.code = code
                super().__init__("private-fixture-not-to-persist")

        for code, expected in (
            ("output_limit", "output_limit"),
            ("response_refused", "response_refused"),
            ("response_incomplete", "response_incomplete"),
            ("sensitive-fixture", "response_incomplete"),
        ):
            class FailingProvider(ContractDouble):
                def generate(self, model: str, request: Request):
                    raise ModelError(code)

            with self.subTest(code=code):
                result = probe(
                    "http://127.0.0.1:8080/v1", "fixture", 5,
                    FailingProvider, Request, response_error_class=ModelError,
                    transport=httpx.MockTransport(
                        lambda _request: self.fail("unexpected request")
                    ),
                )
                self.assertEqual(result, {
                    "status": "FAIL", "reason": "response_contract",
                    "diagnostic": expected,
                })
                self.assertNotIn("sensitive-fixture", json.dumps(result))
                self.assertNotIn("private-fixture", json.dumps(result))

    def test_bad_envelope_diagnostics(self) -> None:
        for error, expected in (
            (ValueError("private-fixture"), "unclassified_value_error"),
            (KeyError("private-fixture"), "invalid_response_shape"),
            (IndexError("private-fixture"), "invalid_response_shape"),
            (TypeError("private-fixture"), "invalid_response_shape"),
            (json.JSONDecodeError("private-fixture", "", 0), "invalid_response_json"),
        ):
            class FailingProvider(ContractDouble):
                def generate(self, model: str, request: Request):
                    raise error

            with self.subTest(expected=expected):
                result = probe(
                    "http://127.0.0.1:8080/v1", "fixture", 5,
                    FailingProvider, Request,
                    transport=httpx.MockTransport(
                        lambda _request: self.fail("unexpected request")
                    ),
                )
                self.assertEqual(result, {
                    "status": "FAIL", "reason": "response_contract",
                    "diagnostic": expected,
                })
                self.assertNotIn("private-fixture", json.dumps(result))

    def test_valid_schema_wrong_quantity(self) -> None:
        result = self.run_probe(
            lambda _request: httpx.Response(
                200, json={"sku": "P001", "quantity": 3, "unit": "kg"}
            )
        )
        self.assertEqual(
            result, {"status": "FAIL", "reason": "unexpected_fictional_record"}
        )

    def test_redirect_not_followed(self) -> None:
        calls = []

        def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.host)
            return httpx.Response(
                302, headers={"Location": "https://example.invalid/never"}
            )

        self.assertEqual(
            self.run_probe(handler), {"status": "FAIL", "reason": "http_status"}
        )
        self.assertEqual(calls, ["127.0.0.1"])

    def test_transport_error_is_redacted(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("sensitive-fixture", request=request)

        self.assertEqual(
            self.run_probe(handler), {"status": "FAIL", "reason": "transport_error"}
        )

    def test_proxy_inheritance_disabled(self) -> None:
        real_client = httpx.Client
        with patch("probe_runtime_contract.httpx.Client", wraps=real_client) as factory:
            self.run_probe(lambda _request: httpx.Response(400))
            self.assertFalse(factory.call_args.kwargs["trust_env"])
            self.assertFalse(factory.call_args.kwargs["follow_redirects"])


if __name__ == "__main__":
    unittest.main()
