"""A resident Lean REPL: Mathlib is imported once, then each check runs in a fresh child environment.

One process, one request at a time (a lock). On timeout or crash the process is killed and restarted so a
bad proof can never wedge the service, and it is also recycled periodically to bound memory.
"""

import json
import queue
import subprocess
import threading


class ReplFailure(Exception):
    pass


class ReplTimeout(Exception):
    pass


class ReplWorker:
    RECYCLE_AFTER = 400

    def __init__(self, project_dir: str, repl_bin: str, imports: list[str], timeout_s: float = 30.0) -> None:
        self.project_dir, self.repl_bin, self.imports, self.timeout_s = project_dir, repl_bin, imports, timeout_s
        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._lines: queue.Queue[str | None] = queue.Queue()
        self._env = 0
        self._served = 0
        self.ready = False

    # -- process management ------------------------------------------------------------------------
    def start(self) -> None:
        with self._lock:
            self._spawn()

    def _spawn(self) -> None:
        self.ready = False
        self._kill()
        self._lines = queue.Queue()
        self._proc = subprocess.Popen(
            ["lake", "env", self.repl_bin],
            cwd=self.project_dir, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, bufsize=1,
        )
        threading.Thread(target=self._pump, args=(self._proc, self._lines), daemon=True).start()
        header = "\n".join(f"import {m}" for m in self.imports)
        response = self._exchange({"cmd": header}, timeout=max(self.timeout_s, 300.0))
        if "env" not in response:
            raise ReplFailure("could not initialise Lean environment")
        self._env, self._served, self.ready = response["env"], 0, True

    @staticmethod
    def _pump(proc: subprocess.Popen, out: "queue.Queue[str | None]") -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            out.put(line)
        out.put(None)  # process ended

    def _kill(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            self._proc.kill()
            self._proc.wait(timeout=5)
        self._proc = None

    # -- protocol -----------------------------------------------------------------------------------
    def _exchange(self, command: dict, timeout: float) -> dict:
        assert self._proc is not None and self._proc.stdin is not None
        try:
            self._proc.stdin.write(json.dumps(command) + "\n\n")
            self._proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise ReplFailure("lean process is not accepting input") from exc
        buffer: list[str] = []
        while True:
            try:
                line = self._lines.get(timeout=timeout)
            except queue.Empty:
                raise ReplTimeout() from None
            if line is None:
                raise ReplFailure("lean process exited")
            if line.strip() == "" and buffer:
                break
            if line.strip():
                buffer.append(line)
        try:
            return json.loads("".join(buffer))
        except ValueError as exc:
            raise ReplFailure("unparsable REPL reply") from exc

    def check(self, source: str) -> list[dict]:
        """Run Lean source in a fresh child of the imported environment; returns the REPL messages."""
        with self._lock:
            try:
                if self._proc is None or self._proc.poll() is not None or self._served >= self.RECYCLE_AFTER:
                    self._spawn()
                self._served += 1
                result = self._exchange({"cmd": source, "env": self._env}, self.timeout_s)
            except (ReplTimeout, ReplFailure):
                try:
                    self._spawn()  # recover so the next request works
                except Exception:  # noqa: BLE001
                    self.ready = False
                raise
            if result.get("sorries"):
                return [{"severity": "error", "data": "sorry used"}]
            return result.get("messages", [])
