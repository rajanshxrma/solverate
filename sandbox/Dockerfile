# Minimal, isolated execution environment for running agent-generated code
# against real pytest test suites. Built once, reused (fresh container) per
# task attempt; see solverate/sandbox.py for how containers are created,
# populated, and torn down.
FROM python:3.11-slim

RUN pip install --no-cache-dir pytest==8.3.3 \
    && useradd --create-home --uid 1000 sandbox

WORKDIR /workspace
RUN chown sandbox:sandbox /workspace

USER sandbox
