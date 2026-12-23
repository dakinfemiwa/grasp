"""Lean verification service: structured AST in, kernel verdict out. Stdlib only.

It NEVER accepts Lean source. Requests are validated ASTs (app.mathematics.wire); the Lean text is generated
here from fixed templates (app.mathematics.lean) and checked by a resident Lean REPL.
Policy: the only verdicts are VERIFIED (kernel accepted, no sorry, only standard axioms) and
UNVERIFIED / EXECUTION_ERROR / TIMEOUT. Lean never says DISPROVED.
"""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.mathematics.lean import THEOREM, UnsupportedForLean, lean_statement  # noqa: E402
from app.mathematics.wire import WireError, equation_from_wire  # noqa: E402
from repl_worker import ReplWorker, ReplFailure, ReplTimeout  # noqa: E402

CONTRACT_VERSION = 1
MAX_BODY = 64 * 1024
VERSION = os.environ.get("GRASP_LEAN_VERSION", "lean-4.37.1/mathlib-4.37.1")
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
worker = ReplWorker(
    project_dir=os.environ.get("LEAN_PROJECT_DIR", "/home/lean/project"),
    repl_bin=os.environ.get("LEAN_REPL_BIN", "/opt/repl/.lake/build/bin/repl"),
    imports=["Mathlib.Tactic.Linarith", "Mathlib.Data.Real.Basic"],
    timeout_s=float(os.environ.get("LEAN_PROOF_TIMEOUT_S", "30")),
)


def reply(status: str, code: str, detail: str = "", t0: float | None = None) -> dict:
    return {
        "status": status,
        "reason_code": code,
        "detail": detail,
        "verifier_version": VERSION,
        "kernel_checked": status == "VERIFIED",
        "latency_ms": round((time.perf_counter() - t0) * 1000, 1) if t0 else 0.0,
    }


def axioms_ok(text: str) -> bool:
    """`#print axioms` output: '... depends on axioms: [a, b]' or 'does not depend on any axioms'."""
    if "does not depend on any axioms" in text:
        return True
    if "depends on axioms:" not in text:
        return False
    listed = text.split("depends on axioms:", 1)[1].strip().strip("[]")
    names = {n.strip() for n in listed.split(",") if n.strip()}
    return "sorryAx" not in names and names <= ALLOWED_AXIOMS


def verify(payload: dict) -> tuple[int, dict]:
    t0 = time.perf_counter()
    if not isinstance(payload, dict) or payload.get("contract_version") != CONTRACT_VERSION:
        return 400, reply("EXECUTION_ERROR", "bad_contract_version", t0=t0)
    if payload.get("domain") != "real" or payload.get("claim") not in ("equivalent", "implies"):
        return 200, reply("UNVERIFIED", "unsupported_claim_or_domain", t0=t0)
    try:
        before, after = equation_from_wire(payload.get("before")), equation_from_wire(payload.get("after"))
        source = lean_statement(before, after, payload["claim"])
    except WireError as exc:
        return 400, reply("EXECUTION_ERROR", "invalid_payload", str(exc)[:200], t0)
    except UnsupportedForLean as exc:
        return 200, reply("UNVERIFIED", exc.code, t0=t0)
    try:
        messages = worker.check(source + f"\n#print axioms {THEOREM}\n")
    except ReplTimeout:
        return 200, reply("TIMEOUT", "lean_proof_timeout", t0=t0)
    except ReplFailure as exc:
        return 200, reply("EXECUTION_ERROR", "lean_worker_failed", str(exc)[:200], t0)
    errors = [m for m in messages if m.get("severity") == "error"]
    if errors:
        return 200, reply("UNVERIFIED", "proof_not_found", t0=t0)  # a failed search proves nothing
    info = " ".join(m.get("data", "") for m in messages if m.get("severity") == "info")
    if not axioms_ok(info):
        return 200, reply("EXECUTION_ERROR", "axiom_check_failed", t0=t0)
    return 200, reply("VERIFIED", "kernel_accepted", t0=t0)


class Handler(BaseHTTPRequestHandler):
    server_version = "grasp-lean"

    def log_message(self, fmt, *args):  # never log request bodies
        sys.stderr.write("%s %s\n" % (self.command, self.path))

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            self._send(200 if worker.ready else 503, {"status": "ok" if worker.ready else "starting", "version": VERSION})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        if self.path != "/verify":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            return self._send(413, reply("EXECUTION_ERROR", "bad_body_size"))
        try:
            payload = json.loads(self.rfile.read(length))
        except ValueError:
            return self._send(400, reply("EXECUTION_ERROR", "invalid_json"))
        code, body = verify(payload)
        self._send(code, body)


def main() -> None:
    worker.start()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()


if __name__ == "__main__":
    main()
