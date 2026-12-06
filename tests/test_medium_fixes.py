# -*- coding: utf-8 -*-
from agent_runtime import (
    Claim,
    Evidence,
    EvidenceVerifier,
    RuntimePolicy,
    Status,
    StaticHumanGate,
    compute_digest,
    digest_matches,
    run_once,
)

CONTENT = "回购条款原文"
GOOD = compute_digest(CONTENT)
WRONG = compute_digest("别的内容")
EV = (Evidence("E-001", CONTENT, GOOD),)
VERIFIER = EvidenceVerifier()


def _claim(**kw):
    base = dict(claim_id="C-001", content="该交易实质为融资", evidence_ids=("E-001",))
    base.update(kw)
    return Claim(**base)


def test_substance_without_basis_is_not_accepted():
    r = run_once(
        _claim(substance="融资", substance_basis=(), substance_approved=True),
        EV,
        VERIFIER,
        StaticHumanGate(True),
    )
    assert r.status is not Status.ACCEPTED
    assert r.status is Status.NEEDS_HUMAN
    assert any("substance_basis" in x for x in r.reasons)


def test_substance_without_basis_not_approved_stays_pending():
    r = run_once(
        _claim(substance="融资", substance_basis=(), substance_approved=False),
        EV,
        VERIFIER,
        StaticHumanGate(True),
    )
    assert r.status is Status.NEEDS_HUMAN


def test_substance_with_basis_still_accepted():
    r = run_once(
        _claim(substance="融资", substance_basis=("REPO-1",), substance_approved=True),
        EV,
        VERIFIER,
        StaticHumanGate(True),
    )
    assert r.status is Status.ACCEPTED


def test_digest_mismatch_is_rejected():
    r = run_once(_claim(), (Evidence("E-001", CONTENT, WRONG),), VERIFIER, StaticHumanGate(True))
    assert r.status is Status.REJECTED
    assert any("digest" in x for x in r.reasons)


def test_digest_missing_is_rejected():
    r = run_once(_claim(), (Evidence("E-001", CONTENT, ""),), VERIFIER, StaticHumanGate(True))
    assert r.status is Status.REJECTED
    assert any("digest" in x for x in r.reasons)


def test_digest_matches_helper():
    assert digest_matches(CONTENT, GOOD) is True
    assert digest_matches(CONTENT, WRONG) is False
    # 摘要格式不完整（长度对不上）时无法比对，返回 None
    assert digest_matches(CONTENT, "sha256:abc") is None


def test_fail_closed_changes_failure_disposition():
    bad = _claim(evidence_ids=("E-999",))
    closed = run_once(bad, EV, VERIFIER, StaticHumanGate(True), RuntimePolicy(fail_closed=True))
    opened = run_once(bad, EV, VERIFIER, StaticHumanGate(True), RuntimePolicy(fail_closed=False))
    assert closed.status is Status.REJECTED
    assert opened.status is Status.NEEDS_HUMAN
    assert any("fail_closed" in x for x in opened.reasons)


def test_fail_closed_false_never_accepts_unverified_claim():
    bad = _claim(evidence_ids=("E-999",))
    r = run_once(bad, EV, VERIFIER, StaticHumanGate(True), RuntimePolicy(fail_closed=False))
    assert r.status is not Status.ACCEPTED
