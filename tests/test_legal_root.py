# -*- coding: utf-8 -*-
"""legal_dry_run.py 的规则库定位 + 内置示例数据可用性。

回归：此前 --legal-root 默认指向 domain-kb（另一个仓库），本仓既没有该目录、
也没有 submodule —— docs/LEGAL_DRY_RUN.md 里的 4 条命令全部 FileNotFoundError，
而测试全绿（因为它们只 import 函数、从不调用 main）。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))

from legal_dry_run import (  # noqa: E402
    BUNDLED_LEGAL_ROOT,
    load_rule,
    resolve_legal_root,
    run_dry,
)


def test_bundled_example_directory_exists():
    assert BUNDLED_LEGAL_ROOT.is_dir()


def test_resolve_legal_root_returns_an_existing_directory():
    resolved = resolve_legal_root()
    assert resolved.is_dir()
    assert resolved.name == "domain-kb"


def test_missing_legal_root_gives_actionable_error(tmp_path):
    with pytest.raises(SystemExit) as excinfo:
        resolve_legal_root(str(tmp_path / "nowhere"))
    message = str(excinfo.value)
    assert "domain-kb" in message
    assert "--legal-root" in message


def test_bundled_econ_law_rule_loads():
    rule = load_rule(BUNDLED_LEGAL_ROOT, "econ-law", "LAW-001")
    assert rule.rule_id == "LAW-001"
    assert rule.statement
    assert rule.status == "pending_review"


def test_bundled_tax_law_card_loads():
    rule = load_rule(BUNDLED_LEGAL_ROOT, "tax-law", "TAX2-HOUSE-001")
    assert rule.rule_id == "TAX2-HOUSE-001"
    assert rule.statement


def test_dry_run_over_bundled_example_is_accepted():
    rule = load_rule(BUNDLED_LEGAL_ROOT, "econ-law", "LAW-001")
    out = run_dry(rule, "approve")
    assert out["result"]["status"] == "accepted"
