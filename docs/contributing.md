# 在独立工作树验证改动

先读[协作规则](../AGENTS.md)，确认允许修改的接口和文件。在 feature worktree 根目录操作，保留已有修改。按[架构说明](architecture.md)确定入口、共享依赖和对应测试。

## 安装 Python 3.12 或更新版本

Orca 会等待初始化完成。手动搭建或重跑时执行下列命令。

```bash
./scripts/orca_setup.sh
source .venv/bin/activate
python -c "import lingxingapi, pytest; print(lingxingapi.__file__)"
```

[初始化脚本](../scripts/orca_setup.sh) 优先使用 uv，否则用 Python 3.12+ 的 `python3 -m venv` 和 pip 安装 `-e '.[test]'`。最后一行应指向本树的 `src/lingxingapi/__init__.py`。
若脚本拒绝已有环境，先核对 `.venv` 是否为软链、解释器能否运行及 `sys.prefix` 的物理路径。保留其他树的环境，在自己的工作树使用独立环境再运行脚本。

## 修改接口与说明

- [只读接入](../.agents/skills/lingxing-read-only-api/SKILL.md)先从公开入口核对实际发送内容。涉及业务变更先走[写入审批](../.agents/skills/lingxing-write-api/SKILL.md)，离线测试不得触发线上副作用。
- 按[模型与文档规则](../.agents/skills/lingxing-schema-and-docs/SKILL.md)核对原键、类型、必填与可空。Field 先写单行 description 和 examples，再保留其他配置。方法说明按中文用途、官方链接、参数、返回和两段示例编写。用同版模型的默认输出逐字段核对。
- 样本发布前完成[脱敏检查](../.agents/skills/lingxing-redaction/SKILL.md)。公开测试只使用审核后的副本，官方示例、合成数据与实采分别标明。

## 运行离线门禁

在已激活环境中运行。开始改动前用第一行保存基线。审查已有提交时，将 BASELINE 改为评审范围之前的完整提交 SHA。

```bash
BASELINE=$(git rev-parse HEAD)
python -m pytest
python -B scripts/check_project_rules.py
python -B scripts/check_project_rules.py --baseline-ref "$BASELINE"
```

纯文档改动在基线命令末尾加 `--docs-only`，仅回补示例空缺时加 `--example-gaps-only`。记录命令、退出码、测试数量和缺口。格式检查无法证明业务行为或来源覆盖。

## 审查与发布

从包含完整 Git 历史且无私有目录的干净克隆检出候选 SHA，重复安装与离线门禁。使用空的 dist 输出目录运行下面两步。没有 uv 时，可安装 build 后用 `python -m build` 替代第一步。

```bash
uv build
python -B scripts/check_project_rules.py --check-dist dist
```

核对 sdist 和 wheel 成员白名单，排除测试、治理和私有文件。按[复核与发布流程](../.agents/skills/lingxing-review-and-ship/SKILL.md)完成独立异构盲审，分列功能、格式和来源覆盖结论。合并 main、推送、打 tag 或发布 PyPI 前分别取得维护者明确授权。
