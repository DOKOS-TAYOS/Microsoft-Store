"""One opt-in fictional, keyless request to a separately provisioned runtime.

This is a private review helper, not a model installer or an offline/egress
attestation. The local process may forward requests. The operator must first
ensure the separate runtime is offline and the selected model is already local.
No model output, endpoint, model name, paths or exception text is persisted.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, ValidationError


class FictionalOrder(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    sku: Literal["P001"]
    quantity: int
    unit: Literal["kg"]


def loopback_endpoint(value: str) -> str:
    """Narrow probe boundary: explicit literal loopback, port and /v1."""
    if not re.fullmatch(r"http://(?:127\.0\.0\.1|\[::1\]):[0-9]{1,5}/v1", value):
        raise ValueError("Expected http://127.0.0.1:PORT/v1 or http://[::1]:PORT/v1")
    port = urlsplit(value).port
    if port is None or not 1 <= port <= 65535:
        raise ValueError("Expected a valid explicit port")
    return value


def checked_source(source: Path, expected_commit: str) -> Path:
    """Use only an explicitly selected clean upstream source checkout."""
    if not re.fullmatch(r"[0-9a-f]{40}", expected_commit):
        raise ValueError("Expected exact source commit SHA")
    source = source.resolve(strict=True)
    for args, expected in (
        (["rev-parse", "--show-toplevel"], source),
        (["rev-parse", "HEAD"], expected_commit),
        (["status", "--porcelain", "--untracked-files=all", "--ignored"], ""),
    ):
        run = subprocess.run(
            ["git", "-C", str(source), *args],
            capture_output=True,
            check=True,
            text=True,
            timeout=30,
        )
        value = run.stdout.strip()
        if isinstance(expected, Path):
            if Path(value).resolve() != expected:
                raise ValueError("Source must be the repository root")
        elif value != expected:
            raise ValueError("Source commit or clean checkout does not match")
    if not (source / "app" / "providers.py").is_file():
        raise ValueError("MEP provider source missing")
    return source


def probe(
    endpoint: str,
    model: str,
    timeout: int,
    provider_class: type,
    request_class: type,
    *,
    transport: httpx.BaseTransport | None = None,
    response_error_class: type[ValueError] | None = None,
) -> dict[str, str]:
    """Issue one bounded synthetic request through the selected source adapter."""
    endpoint = loopback_endpoint(endpoint)
    if (
        not model
        or model != model.strip()
        or len(model) > 200
        or not 5 <= timeout <= 600
    ):
        raise ValueError(
            "Specify the explicit pre-provisioned model and a bounded timeout"
        )
    request = request_class(
        instructions="Extract the single fictional order from the provided message. Return only the requested structured record.",
        data={
            "message": "Pedido de prueba: 2 kg de tomates.",
            "catalog": [{"sku": "P001", "name": "tomates", "unit": "kg"}],
        },
        schema=FictionalOrder,
        name="fictional_order",
    )
    # Neither the environment proxy nor cross-origin redirects can be used.
    # This cannot constrain a separate local process's own network access.
    try:
        with httpx.Client(
            timeout=httpx.Timeout(timeout, connect=5),
            trust_env=False,
            follow_redirects=False,
            transport=transport,
        ) as client:
            provider = provider_class(client, endpoint, "", 512)
            result, _usage = provider.generate(model, request)
            if not isinstance(result, FictionalOrder) or result.quantity != 2:
                return {"status": "FAIL", "reason": "unexpected_fictional_record"}
    except httpx.HTTPStatusError:
        return {"status": "FAIL", "reason": "http_status"}
    except httpx.RequestError:
        return {"status": "FAIL", "reason": "transport_error"}
    except (ValidationError, ValueError, KeyError, IndexError, TypeError) as exc:
        # Only closed, non-payload diagnostic labels. Never retain exception
        # messages, model text, response JSON, headers or validation locations.
        if response_error_class is not None and isinstance(exc, response_error_class):
            code = getattr(exc, "code", None)
            diagnostic = (
                code if code in ("output_limit", "response_refused", "response_incomplete")
                else "response_incomplete"
            )
        elif isinstance(exc, ValidationError):
            diagnostic = "schema_or_json_validation"
        elif isinstance(exc, json.JSONDecodeError):
            diagnostic = "invalid_response_json"
        elif isinstance(exc, (KeyError, IndexError, TypeError)):
            diagnostic = "invalid_response_shape"
        else:
            diagnostic = "unclassified_value_error"
        return {"status": "FAIL", "reason": "response_contract", "diagnostic": diagnostic}
    return {"status": "PASS", "reason": "fictional_record_matched"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument(
        "--report",
        type=Path,
        required=True,
        help="New report path outside the source checkout",
    )
    parser.add_argument(
        "--confirm-one-synthetic-call",
        action="store_true",
        help="I have independently provisioned an offline local runtime and authorize one fictional request; a forwarding runtime could send it remotely or charge me",
    )
    args = parser.parse_args()
    if not args.confirm_one_synthetic_call:
        parser.error(
            "Explicit one-call authorization is required; confirm the runtime is offline first"
        )
    try:
        source = checked_source(args.source, args.source_commit)
        endpoint = loopback_endpoint(args.endpoint)
        report = args.report.resolve()
        if report == source or source in report.parents or report.exists():
            raise ValueError("Use a new report outside the source checkout")
        # Do not silently use an unrelated installed app package. Import only
        # from the checked source in a fresh CLI process.
        sys.dont_write_bytecode = True  # Preserve the pristine checkout for the freeze.
        sys.path.insert(0, str(source))
        from app import providers

        if Path(providers.__file__).resolve() != source / "app" / "providers.py":
            raise ValueError("Provider adapter does not come from selected source")
        # Reserve the evidence file before the one explicitly authorized call.
        with report.open("x", encoding="utf-8", newline="\n") as stream:
            result = probe(
                endpoint,
                args.model,
                args.timeout,
                providers.LlamaCppProvider,
                providers.StructuredRequest,
                response_error_class=providers.ModelResponseError,
            )
            json.dump(
                {
                    "schema": "mep-private-runtime-smoke/v1",
                    "source_commit": args.source_commit,
                    "scope": "one fictional keyless schema request via literal loopback; not egress, license, real-model quality or Store clearance",
                    **result,
                },
                stream,
                indent=2,
            )
            stream.write("\n")
    except Exception:  # noqa: BLE001 - prevent exception payload disclosure at CLI boundary
        # Exception messages can contain endpoint/model/path or response data.
        print(
            "Probe refused or could not complete; no private exception text recorded.",
            file=sys.stderr,
        )
        return 2
    print(f"Fictional runtime contract: {result['status']} ({result['reason']}).")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
