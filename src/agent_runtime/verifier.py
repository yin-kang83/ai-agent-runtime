# -*- coding: utf-8 -*-
"""验证器：只做可解释的确定性检查，不猜。"""
from __future__ import annotations

from typing import Protocol

from .types import Claim, Decision, Evidence, Status


class Verifier(Protocol):
    def verify(self, claim: Claim, evidence: tuple[Evidence, ...]) -> Decision:
        ...


class EvidenceVerifier:
    """最小验证器：证据存在、id 对得上、substance 已批准。

    边界：
    - 只验证“claim 与 evidence 是否一致到可复核”，不验证 evidence 本身真实；
    - 不判断经济实质；
    - 缺证据/证据对不上 -> rejected；
    - substance 未批准 -> needs_human（requires_review=True）。
    """

    def verify(self, claim: Claim, evidence: tuple[Evidence, ...]) -> Decision:
        claim_errors = claim.validate()
        if claim_errors:
            if any("substance 未批准" in e for e in claim_errors):
                return Decision(Status.NEEDS_HUMAN, tuple(claim_errors), requires_review=True)
            return Decision(Status.REJECTED, tuple(claim_errors))

        known = {e.evidence_id: e for e in evidence}
        ev_errors: list[str] = []
        for ev in evidence:
            ev_errors.extend(ev.validate())
        if ev_errors:
            return Decision(Status.REJECTED, tuple(ev_errors))

        missing = [eid for eid in claim.evidence_ids if eid not in known]
        if missing:
            return Decision(Status.REJECTED, (f"缺少证据: {', '.join(missing)}",))

        # 说明：方法开头 claim.validate() 已经把「substance 未批准」报成错误并在此
        # 分支返回 NEEDS_HUMAN，走到这里的 substance 必然已批准 ——
        # 因此原先这里重复的 substance 判定是不可达死代码，已删除。
        return Decision(Status.ACCEPTED, ("evidence_present",))
