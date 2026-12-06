# -*- coding: utf-8 -*-
"""单轮运行：验证 → 人类门 → 接受/拒绝/转人工。"""
from __future__ import annotations

from .human import HumanGate
from .types import Claim, Evidence, RuntimePolicy, RunResult, Status
from .verifier import Verifier


def run_once(
    claim: Claim,
    evidence: tuple[Evidence, ...],
    verifier: Verifier,
    human_gate: HumanGate | None,
    policy: RuntimePolicy | None = None,
) -> RunResult:
    policy = policy or RuntimePolicy()

    if len(evidence) < policy.min_evidence:
        if policy.fail_closed:
            return RunResult(Status.REJECTED, 1, ("证据不足",))
        return RunResult(
            Status.NEEDS_HUMAN,
            1,
            ("证据不足", "fail_closed=False：证据不足，转人工复核"),
        )

    decision = verifier.verify(claim, evidence)
    evidence_used = tuple(e.evidence_id for e in evidence)

    if decision.status is Status.REJECTED:
        if policy.fail_closed:
            return RunResult(Status.REJECTED, 1, decision.reasons, evidence_used)
        return RunResult(
            Status.NEEDS_HUMAN,
            1,
            decision.reasons + ("fail_closed=False：校验未通过，转人工复核",),
            evidence_used,
        )

    # fail-closed：实质性结论必须给出论证基础，缺 substance_basis 时
    # 不因人工批准而自动放行，只做待复核。
    if claim.substance and not claim.has_substance_basis():
        reasons = decision.reasons
        if not any("substance_basis" in r for r in reasons):
            reasons = reasons + ("缺少 substance_basis，实质性结论需补充论证后复核",)
        return RunResult(Status.NEEDS_HUMAN, 1, reasons, evidence_used)

    if policy.require_human:
        if human_gate is None:
            return RunResult(Status.NEEDS_HUMAN, 1, ("需要人工批准",), evidence_used)
        if not human_gate.approve(claim, evidence):
            return RunResult(Status.REJECTED, 1, ("人工拒绝",), evidence_used)

    if decision.status is Status.NEEDS_HUMAN:
        return RunResult(
            Status.ACCEPTED if policy.require_human and human_gate is not None else Status.NEEDS_HUMAN,
            1,
            decision.reasons,
            evidence_used,
            human_approved=policy.require_human and human_gate is not None,
        )

    return RunResult(
        Status.ACCEPTED,
        1,
        decision.reasons,
        evidence_used,
        human_approved=policy.require_human and human_gate is not None,
    )
