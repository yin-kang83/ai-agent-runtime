# -*- coding: utf-8 -*-
"""AI Agent Runtime."""
from .human import DenyAllGate, HumanGate, StaticHumanGate
from .loop import run_loop
from .runtime import run_once
from .types import (
    Claim,
    Decision,
    Evidence,
    RunResult,
    RuntimePolicy,
    Status,
    compute_digest,
    digest_matches,
)
from .verifier import EvidenceVerifier, Verifier

__version__ = "0.1.0"
__all__ = [
    "Claim",
    "Decision",
    "Evidence",
    "RunResult",
    "RuntimePolicy",
    "Status",
    "compute_digest",
    "digest_matches",
    "HumanGate",
    "DenyAllGate",
    "StaticHumanGate",
    "Verifier",
    "EvidenceVerifier",
    "run_once",
    "run_loop",
]
