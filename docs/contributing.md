# 在独立工作树验证改动

先遵守 [AGENTS.md](../AGENTS.md) 与[项目蓝图](project-blueprint.md)中的工程原则，确认允许修改的接口和文件。在 feature worktree 根目录操作，保留已有修改。按[架构说明](architecture.md)确定入口、共享依赖和对应测试。

## 安装 Python 3.13 或更新版本

构建、依赖与测试配置统一维护在 [pyproject.toml](../pyproject.toml)，源码树不另设 `setup.cfg` 或 `requirements.txt`。Orca 会等待初始化完成。手动搭建或重跑时执行下列命令。

```bash
./scripts/orca_setup.sh
source .venv/bin/activate
python -I -c "import lingxingapi, mypy, mypy.version, pytest, yaml; print(mypy.version.__version__, lingxingapi.__file__)"
```

[初始化脚本](../scripts/orca_setup.sh) 优先使用 uv，否则用 Python 3.13+ 的 `python3 -m venv` 和 pip 安装 `-e '.[test]'`。脚本核验本树环境、SDK 来源和 mypy、pytest、PyYAML 的导入。确认输出包含 mypy 版本，且 SDK 路径指向本树的 `src/lingxingapi/__init__.py`。
若脚本拒绝已有环境，先核对 `.venv` 是否为软链、解释器能否运行及 `sys.prefix` 的物理路径。保留其他树的环境，在自己的工作树使用独立环境再运行脚本。

## 修改接口与说明

- [只读接入](../.agents/skills/lingxing-read-only-api/SKILL.md)先从公开入口核对实际发送内容。涉及业务变更先走[写入审批](../.agents/skills/lingxing-write-api/SKILL.md)，离线测试不得触发线上副作用。
- 按[模型与文档规则](../.agents/skills/lingxing-schema-and-docs/SKILL.md)核对原键、类型、必填与可空。Field 先写单行 description 和 examples，再保留其他配置。方法说明按中文用途、官方链接、参数、返回和两段示例编写。用同版模型的默认输出逐字段核对。
- 样本发布前完成[脱敏检查](../.agents/skills/lingxing-redaction/SKILL.md)。公开测试只使用审核后的副本，官方示例、合成数据与实采分别标明。

## 运行离线门禁

在已激活环境中运行。开始改动前用第一行保存基线。审查已有提交时，将 BASELINE 改为评审范围之前的完整提交 SHA。

```bash
BASELINE=$(git rev-parse HEAD)
ruff check src tests scripts
python -m mypy --config-file pyproject.toml
python -m pytest
python -B scripts/check_project_rules.py
python -B scripts/check_project_rules.py --baseline-ref "$BASELINE"
```

纯文档改动在基线命令末尾加 `--docs-only`，仅回补示例空缺时加 `--example-gaps-only`。记录命令、退出码、测试数量和缺口。格式检查无法证明业务行为或来源覆盖。

## 按需对比离线热路径

在已激活的本树环境中采集基线，切换版本并核对 SDK 来源后用相同参数复测。

```bash
python -B scripts/bench_sdk_hotpaths.py --output ../baseline.json
python -B scripts/bench_sdk_hotpaths.py --compare ../baseline.json --max-regression-pct 15 --fail-on-regression
```

默认每批 15000 条，预热 2 轮后测 7 轮。两次都加 `--quick` 可快速自检。按 Python 和 JSON 路径比较批次中位耗时，正百分比表示变慢。结合每批拒绝数判断输入行为是否改变。脚本不在 pytest 默认收集范围内，也不随分发包发布。

## 审查与发布

从包含完整 Git 历史且无私有目录的干净克隆检出候选 SHA，核对基线可达。用预缓存依赖离线初始化并重复以上门禁，基线仍用评审范围之前的 SHA。确保 `dist/` 为空，用 `uv build` 构建两包，也可用 `python -m build`。离线时启用 uv 离线模式或为 pip 指定本地包源并禁用索引，缺依赖时停止。

构建后切换到独立的纯 Python 解释器。可在仓外用 `python -m venv --without-pip` 加目标目录创建新环境并激活，确认没有安装 SDK、其依赖或 PyYAML。`-I` 本身不会排除当前环境已安装的包。回到克隆根目录执行下列命令。

```bash
python -I -B scripts/check_project_rules.py --check-dist dist
```

逐项核对 sdist 和 wheel 成员白名单。仅允许 sdist 根级由构建器生成的 `setup.cfg` 包含 `[egg_info]` 配置，wheel 禁止夹带 `setup.cfg`。两包都排除测试、治理和私有文件。按[复核与发布流程](../.agents/skills/lingxing-review-and-ship/SKILL.md)完成独立盲审，分列功能、格式和来源覆盖结论。每项 L3 动作单独取得维护者事前明确授权。
