"""Integration tests: real Docker containers, no mocking.

These require a running Docker daemon (Docker Desktop locally, or the
docker-in-the-runner setup used by .github/workflows/ci.yml). They build the
sandbox image once per session and then exercise real isolation properties:
network access, host filesystem access, resource limits, and timeouts.
"""
from __future__ import annotations

import subprocess

import docker
import pytest

from solverate.sandbox import DockerSandbox, IMAGE_NAME, SandboxUnavailableError


@pytest.fixture(scope="module")
def sandbox_image():
    client = docker.from_env()
    try:
        client.images.get(IMAGE_NAME)
    except docker.errors.ImageNotFound:
        subprocess.run(
            ["docker", "build", "-t", IMAGE_NAME, "-f", "sandbox/Dockerfile", "."],
            check=True,
        )
    return IMAGE_NAME


@pytest.fixture()
def sandbox(sandbox_image):
    try:
        return DockerSandbox(image=sandbox_image)
    except SandboxUnavailableError as exc:
        pytest.skip(f"docker daemon unavailable: {exc}")


def test_passing_code_reports_passed(sandbox):
    files = {
        "solution.py": "def add(a, b):\n    return a + b\n",
        "tests/test_solution.py": "from solution import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    }
    result = sandbox.run_tests(files, timeout_sec=15)
    assert result.passed is True
    assert result.exit_code == 0
    assert "1 passed" in result.stdout


def test_failing_code_reports_failed_with_real_pytest_output(sandbox):
    files = {
        "solution.py": "def add(a, b):\n    return a - b\n",  # wrong on purpose
        "tests/test_solution.py": "from solution import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    }
    result = sandbox.run_tests(files, timeout_sec=15)
    assert result.passed is False
    assert result.exit_code != 0
    assert "assert" in result.stdout.lower() or "failed" in result.stdout.lower()


def test_network_is_actually_disabled(sandbox):
    files = {
        "tests/test_network.py": (
            "import socket\n\n"
            "def test_no_network():\n"
            "    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
            "    s.settimeout(3)\n"
            "    try:\n"
            "        s.connect(('8.8.8.8', 53))\n"
            "        assert False, 'connection should have been blocked'\n"
            "    except OSError:\n"
            "        pass\n"
        )
    }
    result = sandbox.run_tests(files, timeout_sec=15)
    assert result.passed is True, result.stdout


def test_host_filesystem_is_not_visible(sandbox):
    files = {
        "tests/test_fs.py": (
            "import os\n\n"
            "def test_no_host_paths():\n"
            "    assert not os.path.exists('/Users')\n"
            "    assert not os.path.exists('/Users/rajansharma')\n"
        )
    }
    result = sandbox.run_tests(files, timeout_sec=15)
    assert result.passed is True, result.stdout


def test_timeout_is_enforced(sandbox):
    files = {
        "tests/test_slow.py": (
            "import time\n\n"
            "def test_hangs():\n"
            "    time.sleep(30)\n"
        )
    }
    result = sandbox.run_tests(files, timeout_sec=3)
    assert result.timed_out is True
    assert result.passed is False


def test_containers_are_cleaned_up(sandbox, sandbox_image):
    client = docker.from_env()
    before = {c.id for c in client.containers.list(all=True)}

    files = {
        "solution.py": "def add(a, b):\n    return a + b\n",
        "tests/test_solution.py": "from solution import add\n\n\ndef test_add():\n    assert add(1, 1) == 2\n",
    }
    sandbox.run_tests(files, timeout_sec=15)

    after = {c.id for c in client.containers.list(all=True)}
    assert after - before == set(), "sandbox left a container running/lingering after run_tests"
