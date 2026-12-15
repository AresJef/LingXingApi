# LingXingApi 协作入口

最高工程原则是让工程结构清晰、美观、精简、安全且易维护。删除冗余、过度防御和历史包袱，用成熟实现替代手搓的特殊写法，从根因解决问题，不打局部补丁。跨两个及以上接口或贯穿框架、门禁的共性规则，必须抽象为声明式原语、共享混入或注册机制，禁止堆叠局部特判或白名单。

先核对任务范围、HEAD、工作树和暂存区，保留已有修改。按实际 SDK 方法和业务副作用选流程。

## 3 条 SDK 不变式

1. 业务鉴权只发一个 `Authorization: Bearer <access_token>` 请求头。禁止 URL Query 双发或失败回退。`3001022`、`3001025` 属参数错误，不刷新、不重试。
2. `Sales.Orders` 查平台订单，`Source.Orders` 查源报表明细。两者时间口径、参数、模型与验证证据独立，不得混用。
3. `code=0` 且列表为空只说明本次成功返回空页，不能证明筛选生效、默认值或真实非空 Schema 已覆盖。

## 自治与审批

| 级别 | 可做什么 | 停止条件 |
| --- | --- | --- |
| L0 完全自治 | feature worktree 内编码、重构、测试、门禁、经本地工具离线复用已有原文、feature 分支提交、异构复核、干净克隆全量离线回归 | 不扩大任务文件与业务范围 |
| L1 限额自治 | 采集额度、间隔、限流与熔断以[只读流程](.agents/skills/lingxing-read-only-api/SKILL.md)为准 | 仅按 lingxing-redaction 固定规则脱敏，零泄漏自检全过才发布样本。额度耗尽或护栏不可用即停 |
| L2 合并审批 | 每个只读接口最多 1 次完整 Spec Gate，合并确认参数、模型、证据、脱敏和验收边界 | 修改 `base/`、`fields.py`、`utils.py`，破坏性改名，实采全空仅凭官方结构验收，脱敏遇未知结构或歧义，新增或修订特例、跨板块架构决策，均须维护者先明确决定 |
| L3 事前授权 | 写接口或有副作用的线上测试、合并至 `main`、任意 `git push`、打 tag、发 GitHub Release、上传 TestPyPI 或 PyPI | 每项永远须维护者事前明确授权，前一步许可不延伸到下一步。发布前核验与联动授权见[发布流程](.agents/skills/lingxing-review-and-ship/SKILL.md) |

## 按任务选 Skill

| 何时使用 | 入口 |
| --- | --- |
| 已有只读维护、首次接入、补采或回放 | [.agents/skills/lingxing-read-only-api/SKILL.md](.agents/skills/lingxing-read-only-api/SKILL.md) |
| 可能改变业务状态，含测试对象与恢复 | [.agents/skills/lingxing-write-api/SKILL.md](.agents/skills/lingxing-write-api/SKILL.md) |
| 参数、响应、类型、字段映射、示例及回补 | [.agents/skills/lingxing-schema-and-docs/SKILL.md](.agents/skills/lingxing-schema-and-docs/SKILL.md) |
| 生成或替换公开样本之前 | [.agents/skills/lingxing-redaction/SKILL.md](.agents/skills/lingxing-redaction/SKILL.md) |
| 复核、验收、远端同步或发布前 | [.agents/skills/lingxing-review-and-ship/SKILL.md](.agents/skills/lingxing-review-and-ship/SKILL.md) |

`.agents/references/` 存放专项规范。专用映射、忽略键或证据缺口先查 [approved-exceptions.md](.agents/references/approved-exceptions.md) 的适用范围。后续全仓命名与类型手册 `sdk-conventions.md` 等规范挂载到该目录后同为依据。

## 工作树与隐私

从 Orca 子 worktree 运行 `git rev-parse --git-common-dir`，相对输出按当前目录解析为物理路径。
确认它是主库的 `.git` 后，其父目录下的 `tools/` 是主库 gitignored 本地工具，区别于 SDK 的同名板块。
仅经授权的本地工具入口操作，核对加载的是当前树 SDK。工具缺失或归属不明时停用本地流程，公开离线检查仍可运行。
禁止 symlink、hardlink、复制或通过 `orca.yaml` 的 `sharedDirectories` 挂载本地工具。不得直接读取 `.env*` 或原始私有数据。
本机路径、设备名、凭据、认证信息、私有诊断与原始证据不得进入 Git、公开输出或分发包。

## 离线验收

按[架构说明](docs/architecture.md)定位代码，按[贡献指南](docs/contributing.md)初始化并激活本树环境。
运行 `ruff check src tests scripts`、`python -m pytest` 和 `python -B scripts/check_project_rules.py`。
用 `--baseline-ref <ref>` 对照基线，纯文档或仅补空分别加 `--docs-only` 或 `--example-gaps-only`。
执行 `uv build` 或 `python -m build` 后用无 SDK 依赖及 PyYAML 的独立解释器运行 `python -I -B scripts/check_project_rules.py --check-dist dist`。
逐项核对 sdist 与 wheel 成员白名单，禁止测试、治理及私有文件混入。记录实跑结果与未验范围。
