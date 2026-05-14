"""Resolve a CompilerBackend from settings."""

from __future__ import annotations

import os

from workflows.dsa_question_generation.compiler.base import CompilerBackend


def get_default_compiler() -> CompilerBackend:
    backend = os.environ.get("COMPILER_BACKEND", "noop").strip().lower()
    if backend in {"nxt", "nxt_backend"}:
        from workflows.dsa_question_generation.compiler.nxt_backend import NxtBackend
        return NxtBackend()
    if backend in {"judge0", "judge0_backend"}:
        from workflows.dsa_question_generation.compiler.judge0_backend import Judge0Backend
        return Judge0Backend()
    from workflows.dsa_question_generation.compiler.noop_backend import NoopBackend
    return NoopBackend()
