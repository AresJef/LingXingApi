---
name: lingxing-review-and-ship
description: 对领星 SDK 候选提交做独立盲审、干净克隆离线验收、分发包检查和授权同步。
---

# 按候选提交验收

先按 [AGENTS.md](../../../AGENTS.md) 核对平台约束、授权和隔离要求，再按[项目蓝图](../../../docs/project-blueprint.md)确认设计原则。

先固定候选完整 SHA、树、基线、文件范围和未提交状态。交由未参与实现的审查者独立盲审，先提供需求、边界、候选和复现入口，暂不展示作者结论。审查者只读查代码与证据，独立记录位置、触发条件、影响和复现结果，再对照作者自查。改动后重新绑定候选并复验。

## 在干净克隆复现

1. 用 `git clone --no-local --no-checkout <repo> <tmp>`，进入克隆后 `git checkout --detach <candidate-sha>`。核对 HEAD、完整 `.git` 对象库和索引、基线可达、工作树干净、无本地私有目录及凭据。archive 只能另测无 Git 消费场景。
2. 按[贡献指南](../../../docs/contributing.md)安装并激活当前树环境。离线运行 `ruff check src tests scripts`、`python -m mypy --config-file pyproject.toml`、`python -m pytest`、`python -B scripts/check_project_rules.py` 和 `python -B scripts/check_project_rules.py --baseline-ref <ref>`。纯文档或补空再分别加 `--docs-only` 或 `--example-gaps-only`。测试不得访问生产或依赖私有工具。
3. 在空输出目录下用缓存依赖离线执行 `uv build` 或 `python -m build`，再切换至未安装 SDK、SDK 依赖和 PyYAML 的独立纯 Python 解释器，运行 `python -I -B scripts/check_project_rules.py --check-dist dist`。按成员白名单检查 sdist 的 `src/lingxingapi/` 和 wheel 的 `lingxingapi/` 及必要构建、许可和元数据，禁止测试、治理、私有资产混入。`setup.cfg` 的限制见[贡献指南](../../../docs/contributing.md#审查与发布)。记录两包摘要。
4. 凡改动检查规则、数据模型或样本格式，合并前必须由主控在禁用钥匙串的离线环境下运行全量本地维护测试，零 `--ignore`、零失败、零跳过。同时核验唯一五键样本（`endpoint`、`source`、`arguments`、`request`、`response`）、手册附录 A、B、C 五列表、受控停用名增量门禁，并核对双包白名单只含 SDK 必要成员。
5. 记录执行者、时间、输入摘要、版本、命令、数量、退出码和最终状态。pytest 的 setup、call、teardown 与会话退出均须核实。只收集、零测试、跳过、xfail/xpass、取消或启动错误都不能证明相应契约通过。

## 每个接口与场景独立填写三维矩阵

| 维度 | 必核证据 | 结论 |
| --- | --- | --- |
| 功能 | 参数、别名、拒绝与零发送、完整传输、全部记录及分支、数量、序列化和失败路径 | 未验 |
| 格式 | 方法签名、用途、官方链接、示例输出、Field 与类型、基线差异 | 未验 |
| 来源覆盖 | 原文摘要、核验、脱敏、分页复读、真实非空及缺口，分开列合成、历史和官方示例 | 未验 |

每格只选一种状态。`PASS` 需要该范围证据完整且通过，`FAIL` 表示违反契约，`未验` 表示未执行或证据不足，`批准边界` 须列维护者批准的具体限制、依据与剩余缺口。真实非空覆盖须追溯到已核验的实采记录。失败修复后重验，不弱化断言。

## 同步远端与 L3

- 先锁定候选 `C` 和旧缓存 `O`（`git rev-parse --verify refs/remotes/origin/main`）。执行 `git fetch origin` 后核实远端 main 仍存在，`git ls-remote --exit-code origin refs/heads/main` 与更新缓存 `R` 一致，防止删除后残留旧引用。
- **先**执行 `git merge-base --is-ancestor O R`（O、R 替换为完整 SHA）。旧缓存缺失、远端缺失或删除、历史改写、查询失败一律硬停。通过后才用 `git rev-list --left-right --count C...R` 计算两侧独有提交。
- 左右均零表示相同，无需推送。仅左非零为纯领先，可准备快进。仅右非零为纯落后，先评估接入远端变更。两侧均非零为分叉，停止并提交整合方案。不得自动覆盖远端。
- 提交前扫描拟提交 blob。推前逐提交遍历 `R..C` 可达新增历史的变更，含中途删除或被替换的版本及合并差异。每条路径先拒绝禁入项，再按 blob SHA 去重扫描内容中的凭据、路径和设备信息，不能只看最终 diff。异常或不完整即停。
- 合并至 `main`、任意 `git push`、打 tag、发 GitHub Release、上传 TestPyPI、上传 PyPI 六类动作均须逐项取得维护者事前明确的 L3 授权，前一步许可不延伸到下一步。每项记录维护者授权原话，绑定双 SHA `(C, R)`（候选提交和已核实的远端基线，均用完整 SHA）、实际目标 `ref` 及适用的版本和拟发布包摘要。
- 每项执行前逐一复核上述记录与实际状态。推送前重核祖先关系，只允许已批准的快进。新建 tag 须确认拟建 `ref` 尚不存在且目标为 `C`，已有 tag 须核实其实际指向的提交为 `C`。任一项缺失、变化或无法确认，立即停止，重新验收并取得授权。执行后读回核对结果，推送后核对远端 SHA。
- [发布工作流](../../../.github/workflows/release.yml) 在 GitHub Release 发布（`published`）后触发。构建成功后无条件上传 TestPyPI，`github.ref` 以 `refs/tags` 开头时还会上传 PyPI。发布 GitHub Release 前必须核齐同一候选的 Release 授权及联动的 TestPyPI、PyPI 两项上传授权，缺一不发布。
