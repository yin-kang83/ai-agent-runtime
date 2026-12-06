# -*- coding: utf-8 -*-
"""LOW 级缺陷回归测试。

L1：Decision.requires_review 必须在运行时被透出（RunResult.requires_review），
    调用方才能区分「因为需要复核」和「其他原因导致的 needs_human」。
L2：EvidenceVerifier.verify() 末尾不可达的重复检查已删除，判定语义保持不变。
"""
from __future__ import annotations

import inspect

from agent_runtime import (
    Claim,
    Decision,
    Evidence,
    EvidenceVerifier,
    RunResult,
    RuntimePolicy,
    Status,
    StaticHumanGate,
    run_loop,
    run_once,
)

CONTENT = "回购条款原文"
EV = (Evidence("E-001", CONTENT),)
VERIFIER = EvidenceVerifier()


def _claim(**kw):
    base = dict(claim_id="C-001", content="该交易实质为融资", evidence_ids=("E-001",))
    base.update(kw)
    return Claim(**base)


class ReviewVerifier:
    """固定返回 requires_review=True 的 verifier（模拟领域校验器）。"""

    def verify(self, claim, evidence):
        return Decision(Status.NEEDS_HUMAN, ("需要复核",), requires_review=True)


class RejectVerifier:
    """固定返回 rejected 且不需要复核的 verifier。"""

    def verify(self, claim, evidence):
        return Decision(Status.REJECTED, ("不通过",), requires_review=False)


# ---------- L1：requires_review 透出到运行时结果 ----------


def test_run_result_defaults_to_no_review():
    assert RunResult(Status.ACCEPTED, 1).requires_review is False


def test_run_once_surfaces_requires_review():
    r = run_once(_claim(), EV, ReviewVerifier(), None)
    assert r.status is Status.NEEDS_HUMAN
    assert r.requires_review is True


def test_run_once_surfaces_requires_review_from_evidence_verifier():
    r = run_once(_claim(substance="融资", substance_approved=False), EV, VERIFIER, None)
    assert r.status is Status.NEEDS_HUMAN
    assert r.requires_review is True


def test_needs_human_for_other_reason_is_not_marked_as_review():
    # 策略要求人工批准（决策本身 ACCEPTED）-> needs_human，但不是「需要复核」
    r = run_once(_claim(), EV, VERIFIER, None, RuntimePolicy(require_human=True))
    assert r.status is Status.NEEDS_HUMAN
    assert r.requires_review is False


def test_rejected_decision_is_not_marked_as_review():
    r = run_once(_claim(), EV, RejectVerifier(), StaticHumanGate(True))
    assert r.status is Status.REJECTED
    assert r.requires_review is False


def test_run_loop_surfaces_requires_review():
    r = run_loop(lambda n: _claim(claim_id=f"C-{n}"), EV, ReviewVerifier(), None)
    assert r.requires_review is True


def test_review_flag_does_not_change_status_decision():
    accepted = run_once(_claim(), EV, VERIFIER, StaticHumanGate(True))
    assert accepted.status is Status.ACCEPTED
    assert accepted.requires_review is False


def test_review_flag_survives_human_approval():
    """决策要求复核 + 人工批准放行：状态仍是 accepted，但复核信号不丢。"""
    r = run_once(_claim(), EV, ReviewVerifier(), StaticHumanGate(True))
    assert r.status is Status.ACCEPTED
    assert r.requires_review is True


# ---------- L2：删除不可达的重复检查，语义不变 ----------


def test_substance_unapproved_is_needs_human_not_rejected():
    d = VERIFIER.verify(_claim(substance="融资", substance_approved=False), EV)
    assert d.status is Status.NEEDS_HUMAN
    assert d.status is not Status.REJECTED
    assert d.requires_review is True
    # 原因来自 claim.validate()（方法开头那段分支），不是被删掉的重复分支
    assert d.reasons == ("C-001: substance 未批准",)


def test_runtime_semantics_after_dead_code_removal():
    unapproved = run_once(_claim(substance="融资", substance_approved=False), EV, VERIFIER, None)
    assert unapproved.status is Status.NEEDS_HUMAN
    assert unapproved.requires_review is True


def test_duplicate_substance_check_removed_from_verifier():
    source = inspect.getsource(EvidenceVerifier.verify)
    # 末尾那段重复判定已删除；可达分支（claim.validate() 开头那段）仍然保留
    assert '("substance 未批准",)' not in source
    assert "substance 未批准" in source
