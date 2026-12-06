# ai-agent-runtime

确定性 Agent 运行时骨架：**Claim + Evidence → 校验 → 人工门 → 失败关闭 → 留痕**。
本仓库只实现运行时这一层，不做领域判断，也不调用 LLM。

> 本仓库属于 **Fin-Wiki / 晋明 公开框架与研究原型**，开源边界见 [BOUNDARY.md](BOUNDARY.md)。

## 安装

```bash
pip install -e ".[dev]"
```

## 三层分离

```text
模型层：读文档、提 Claim
运行时：验证、人类门、失败关闭、留痕
确定性层：计算、对账、DAG、底稿
```

本仓库只实现第二层。详见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 不变量

```text
1. 没有 Evidence，不产生 ACCEPTED
2. 没有 HumanGate，不产生 ACCEPTED
3. substance 未批准，只能是 NEEDS_HUMAN
4. 人工拒绝，直接 REJECTED
5. 达到 max_rounds，必须停
6. 生成者 ≠ 最终批准者
7. 验证失败不静默跳过
```

失败语义只有三种：**REJECTED / NEEDS_HUMAN / ACCEPTED**，没有「差不多通过」。
详见 [docs/BOUNDARIES.md](docs/BOUNDARIES.md)。

## 快速开始

```python
import hashlib

from agent_runtime import (
    Claim,
    Evidence,
    EvidenceVerifier,
    RuntimePolicy,
    StaticHumanGate,
    run_once,
)

content = "租赁准则第 14 条"
digest = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()

claim = Claim(
    claim_id="CLAIM-LAW-001",
    content="租赁负债按现值初始计量",
    evidence_ids=("EVID-LAW-001",),
    metadata=(("domain", "econ-law"),),
)
evidence = (
    Evidence(
        evidence_id="EVID-LAW-001",
        content=content,
        digest=digest,
    ),
)

result = run_once(
    claim, evidence, EvidenceVerifier(), StaticHumanGate(True), RuntimePolicy()
)
print(result.status.value)          # accepted
print(list(result.evidence_used))    # ['EVID-LAW-001']
```

## 法律领域端到端干跑

```bash
cd ai-agent-runtime
export PYTHONPATH="$PWD/src"      # PowerShell: $env:PYTHONPATH = (Get-Location).Path + '/src'

python examples/legal_dry_run.py --domain econ-law --rule-id LAW-001 --human approve
python examples/legal_dry_run.py --domain tax-law --rule-id TAX2-HOUSE-001 --human approve
python examples/legal_dry_run.py --domain econ-law --rule-id LAW-001 --human deny
python examples/legal_dry_run.py --domain econ-law --rule-id LAW-001 --human none
```

规则库按 **当前目录/domain-kb → 上一级目录/domain-kb → 仓库内置 examples/domain-kb**
依次查找；仓库内置的是**合成示例数据**（未经核实），只为让这条链路开箱可跑。
详见 [docs/LEGAL_DRY_RUN.md](docs/LEGAL_DRY_RUN.md)。

## 测试

```bash
python -m pytest -q
```

## 许可

见 [LICENSE](LICENSE)。学术引用见 BOUNDARY.md 中的引用说明。

