"""Real Docker sandboxing for executing agent-generated code.

Isolation properties (see README > How It Works for the full rationale):
  - network_disabled=True        -- no outbound/inbound network from the container
  - a fresh container per run    -- no state leaks between tasks or attempts
  - files enter via `docker cp`, never a bind mount -- the container never
    gets a host path, so there is nothing for generated code to `os.walk`
    its way out through even if it tried
  - non-root user, --cap-drop ALL, --pids-limit, --memory limit
  - a hard wall-clock timeout enforced from the host side (docker exec is run
    in a thread with a timeout; a hung container is killed and removed)

None of this claims to be a hardened multi-tenant sandbox (see Limitations --
a sufficiently motivated malicious container escape is out of scope for a
weekend project). It does mean the sandbox actually has no filesystem or
network access to the host beyond the files we explicitly copy in, which is
the property this project needs: a coding agent's generated code should never
be able to touch this machine.
"""
from __future__ import annotations

import io
import tarfile
import time
from dataclasses import dataclass

import docker
from docker.errors import DockerException, NotFound

IMAGE_NAME = "solverate-sandbox:latest"
WORKDIR = "/workspace"


@dataclass
class SandboxResult:
    passed: bool
    exit_code: int
    stdout: str
    duration_sec: float
    timed_out: bool = False
    error: str | None = None


class SandboxUnavailableError(RuntimeError):
    """Raised when Docker itself isn't reachable (daemon not running, etc.)."""


class DockerSandbox:
    """Runs a set of in-memory files against pytest inside an isolated
    container built from sandbox/Dockerfile."""

    def __init__(self, image: str = IMAGE_NAME):
        self.image = image
        try:
            self._client = docker.from_env()
            self._client.ping()
        except DockerException as exc:
            raise SandboxUnavailableError(
                f"could not reach the Docker daemon: {exc}. "
                f"Start Docker Desktop / dockerd and retry."
            ) from exc

    def run_tests(self, files: dict[str, str], timeout_sec: int = 20) -> SandboxResult:
        """files: mapping of in-container relative path -> file contents.
        Must include at least one file pytest will discover as a test.
        """
        container = self._client.containers.create(
            self.image,
            command="sleep infinity",
            network_disabled=True,
            mem_limit="256m",
            pids_limit=64,
            cap_drop=["ALL"],
            security_opt=["no-new-privileges"],
            user="sandbox",
            working_dir=WORKDIR,
            detach=True,
        )
        t0 = time.time()
        try:
            container.start()
            self._copy_in(container, files)

            exec_result = self._exec_with_timeout(
                container,
                cmd=["python", "-m", "pytest", WORKDIR, "-q", "--tb=short"],
                timeout_sec=timeout_sec,
            )
            duration = time.time() - t0

            if exec_result is None:
                return SandboxResult(
                    passed=False,
                    exit_code=-1,
                    stdout="",
                    duration_sec=duration,
                    timed_out=True,
                    error=f"container exceeded {timeout_sec}s timeout",
                )

            exit_code, output = exec_result
            stdout = output.decode("utf-8", errors="replace")
            return SandboxResult(
                passed=(exit_code == 0),
                exit_code=exit_code,
                stdout=stdout,
                duration_sec=duration,
            )
        finally:
            try:
                container.kill()
            except (DockerException, NotFound):
                pass
            try:
                container.remove(force=True)
            except (DockerException, NotFound):
                pass

    def _copy_in(self, container, files: dict[str, str]) -> None:
        tar_stream = io.BytesIO()
        with tarfile.open(fileobj=tar_stream, mode="w") as tar:
            for rel_path, contents in files.items():
                data = contents.encode("utf-8")
                info = tarfile.TarInfo(name=rel_path)
                info.size = len(data)
                info.mode = 0o644
                tar.addfile(info, io.BytesIO(data))
        tar_stream.seek(0)
        container.put_archive(WORKDIR, tar_stream.read())

    def _exec_with_timeout(self, container, cmd: list[str], timeout_sec: int):
        """Runs `cmd` inside `container` and returns (exit_code, output),
        or None if it didn't finish within timeout_sec.

        docker-py's exec_run has no built-in timeout, so this drives it from
        a background thread and gives up (leaving cleanup to the caller,
        which always force-kills the container) if it runs too long.
        """
        import threading

        result: dict = {}

        def _target():
            try:
                exit_code, output = container.exec_run(cmd, user="sandbox")
                result["exit_code"] = exit_code
                result["output"] = output
            except DockerException as exc:  # pragma: no cover - defensive
                result["exit_code"] = -1
                result["output"] = str(exc).encode()

        thread = threading.Thread(target=_target, daemon=True)
        thread.start()
        thread.join(timeout=timeout_sec)
        if thread.is_alive():
            return None
        return result.get("exit_code", -1), result.get("output", b"")
