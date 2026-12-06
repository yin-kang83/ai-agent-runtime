# -*- coding: utf-8 -*-
"""运行时核心类型。"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from enum import Enum


class Status(str, Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    NEEDS_HUMAN = "needs_human"


DIGEST_RE = re.compile(r"^(?P<algo>[a-z0-9]+):(?P<hex>[0-9a-fA-F]+)$")
DIGEST_HEX_LEN = {
    "md5": 32,
    "sha1": 40,
    "sha224": 56,
    "sha256": 64,
    "sha384": 96,
    "sha512": 128,
}


def compute_digest(content: str, algo: str = "sha256") -> str:
    """按算法计算证据内容的摘要，格式为 algo:hex。"""
    return f"{algo}:{hashlib.new(algo, content.encode('utf-8')).hexdigest()}"


def digest_matches(content: str, digest: str) -> bool | None:
    """比对证据内容与摘要。

    True 表示一致；False 表示不一致（必须拒绝该证据）；
    None 表示摘要格式不完整或算法不支持、无法比对，由调用方按自身策略处理。
    """
    text = (digest or "").strip().lower()
    m = DIGEST_RE.match(text)
    if not m:
        return None
    if DIGEST_HEX_LEN.get(m.group("algo")) != len(m.group("hex")):
        return None
    try:
        return compute_digest(content, m.group("algo")) == text
    except ValueError:
        return None


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    content: str
    digest: str = ""

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.evidence_id:
            errors.append("evidence_id 为空")
        if not self.content.strip():
            errors.append(f"{self.evidence_id}: content 为空")
        if not self.digest.strip():
            errors.append(f"{self.evidence_id}: digest 为空（证据必须带摘要）")
        elif digest_matches(self.content, self.digest) is False:
            errors.append(f"{self.evidence_id}: digest 校验失败（摘要与内容不一致）")
        return errors


@dataclass(frozen=True)
class Claim:
    claim_id: str
    content: str
    evidence_ids: tuple[str, ...] = ()
    legal_form: str | None = None
    substance: str | None = None
    substance_basis: tuple[str, ...] = ()
    substance_approved: bool = False
    metadata: tuple[tuple[str, str], ...] = ()

    def has_substance_basis(self) -> bool:
        """实质性结论是否给出了论证基础。

        没有 substance 的结论不需要论证基础；有 substance 就必须给出
        非空的 substance_basis，否则属于"无论证的实质性结论"。
        """
        if not self.substance:
            return True
        return any(basis.strip() for basis in self.substance_basis)

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.claim_id:
            errors.append("claim_id 为空")
        if not self.content.strip():
            errors.append(f"{self.claim_id}: content 为空")
        if not self.evidence_ids:
            errors.append(f"{self.claim_id}: evidence_ids 为空")
        if self.substance and not self.substance_approved:
            errors.append(f"{self.claim_id}: substance 未批准")
        if self.substance and not self.has_substance_basis():
            errors.append(f"{self.claim_id}: substance 缺少 substance_basis")
        return errors


@dataclass(frozen=True)
class Decision:
    status: Status
    reasons: tuple[str, ...] = ()
    requires_review: bool = False


@dataclass(frozen=True)
class RuntimePolicy:
    """运行策略。

    fail_closed=True（默认，fail-closed 纪律）：校验不通过一律拒绝。
    fail_closed=False：校验不通过不直接拒绝，降级为 needs_human 交人工复核。
    两种取值都不会让未经校验的结论变成 accepted。
    """

    max_rounds: int = 3
    require_human: bool = True
    min_evidence: int = 1
    fail_closed: bool = True

    def __post_init__(self) -> None:
        if self.max_rounds < 1:
            raise ValueError("max_rounds 必须 >= 1")
        if self.min_evidence < 0:
            raise ValueError("min_evidence 必须 >= 0")


@dataclass(frozen=True)
class RunResult:
    status: Status
    rounds: int
    reasons: tuple[str, ...] = ()
    evidence_used: tuple[str, ...] = ()
    human_approved: bool = False
    history: tuple[dict, ...] = field(default_factory=tuple)
