# LingXingApi 协作入口

LingXingApi 是领星 ERP 开放平台的异步 Python SDK。[项目蓝图](docs/project-blueprint.md)说明如何补强已有接口、扩展业务覆盖并持续适配官方变更。

## 九条工程原则

1. **结构清晰**。从公开方法能直接追到入参、路由与响应。
2. **共享复用**。跨两个及以上接口或贯穿框架、门禁的共性规则必须抽为声明式原语、共享混入或注册机制。
3. **单一真相源**。每项规则只定义一次，删除冗余。
4. **精准设防**。只拦有依据的错误，不猜测服务端限制。
5. **采用成熟实现**。优先使用标准库和框架原生能力。
6. **默认安全**。未明确允许的能力默认关闭，护栏失效即停。
7. **便于演进**。扩展点明确，契约可独立回归。
8. **清理历史包袱**。获批后移除旧机制，写清迁移办法。
9. **治理根因**。在共性问题的定义处修复，禁止堆叠局部特判或白名单。

适用依据和设计取舍见[工程原则详述](docs/project-blueprint.md#工程原则)。

## 四级权威层级

发生冲突时依次采用维护者明确裁决与[已批特例](.agents/references/sdk-conventions.md) > 实采非空证据 > 领星官方文档 > 亚马逊上游参考。

## 3 条 SDK 不变式

1. 业务鉴权只发一个 `Authorization: Bearer <access_token>` 请求头。禁止 URL Query 双发或失败回退。`3001022`、`3001025` 属参数错误，不刷新、不重试。
2. `Sales.Orders` 查平台订单，`Source.Orders` 查源报表明细。两者时间口径、参数、模型与验证证据独立，不得混用。
3. 响应通过成功判定后，`code=0` 且列表为空只说明本次成功返回空页，不能证明筛选生效、默认值或真实非空 Schema 已覆盖。官方文档和示例均不能替代真实非空证据。

## 自治与审批

| 级别 | 可做什么 | 停止条件 |
| --- | --- | --- |
| L0 完全自治 | feature worktree 内编码、重构、测试、门禁、经本地工具离线复用已有原文、feature 分支提交、独立复核、干净克隆全量离线回归 | 不扩大任务文件与业务范围 |
| L1 限额自治 | 采集额度、间隔、限流与熔断以[只读流程](.agents/skills/lingxing-read-only-api/SKILL.md)为准 | 仅按 lingxing-redaction 固定规则脱敏，零泄漏自检全过才发布样本。额度耗尽或护栏不可用即停 |
| L2 合并审批 | 每个只读接口最多 1 次完整 Spec Gate，合并确认参数、模型、证据、脱敏和验收边界 | 修改任何共享运行时底座（顶层 `api.py`、`base/`、`errors.py`、`fields.py`、`utils.py`、`tunnel.py` 等），官方破坏性变更、字段删改、接口废弃，破坏性改名，实采全空仅凭官方结构验收，脱敏遇未知结构或歧义，新增或修订特例、跨板块架构决策，均须维护者先明确决定 |
| L3 事前授权 | 写接口或有副作用的线上测试、合并至 `main`、任意 `git push`、打 tag、发 GitHub Release、上传 TestPyPI、上传 PyPI | 每项永远须维护者事前明确授权，前一步许可不延伸到下一步。发布 GitHub Release 前须核齐同一候选的 Release、TestPyPI 和 PyPI 三项授权。 |

## 按任务选 Skill

按实际 SDK 方法和业务副作用选流程。

| 何时使用 | 入口 |
| --- | --- |
| 已有只读维护、首次接入、补采或回放 | [lingxing-read-only-api](.agents/skills/lingxing-read-only-api/SKILL.md) |
| 可能改变业务状态，含测试对象与恢复 | [lingxing-write-api](.agents/skills/lingxing-write-api/SKILL.md) |
| 参数、响应、类型、字段映射、示例及回补 | [lingxing-schema-and-docs](.agents/skills/lingxing-schema-and-docs/SKILL.md) |
| 生成或替换公开样本之前 | [lingxing-redaction](.agents/skills/lingxing-redaction/SKILL.md) |
| 复核、验收、远端同步或发布前 | [lingxing-review-and-ship](.agents/skills/lingxing-review-and-ship/SKILL.md) |

`.agents/references/` 存放专项规范。专用映射、忽略键或证据缺口先查 [sdk-conventions.md](.agents/references/sdk-conventions.md) 的适用范围。

## 官方文档与规范手册

修改接口字段、请求参数、响应模型、业务公式或接口、字段文档说明，以及处理官方 API 变更或新接口接入时，必须先查下表两处。仅改网络传输、纯测试基础设施或打包配置时可不查。

| 要确认什么 | 去哪里查 |
| --- | --- |
| 官方定义、字段差异、未接入接口、特例 | 本地官方文档知识库：单页现查、字段差异对照（官方缺失、SDK 有而官方未列，标注获批忽略与漂移）、未接入接口盘点、纯离线特例查询（只列手册条目，不比对字段契约）。入口见[只读流程](.agents/skills/lingxing-read-only-api/SKILL.md#1-查官方定义) |
| 命名词典、受控停用名、类型与共享原语、七区排序、五键样本 | [规范手册](.agents/references/sdk-conventions.md)第 1 至 6 章 |
| 已批特例与忽略建模路径、存量待改、暂留技术债 | 手册附录 A、B、C，每项为五列表，改动前先查适用方法与路径 |

本地知识库工具不可用时静默降级，改查公开官方文档，不自行连接业务服务。亚马逊公开技术文档页可直接用网页工具查阅，遇登录墙、验证或受限页立即停步，请维护者提供脱敏材料。

## 工作树与隐私

在独立 feature 工作树核对任务范围、HEAD、工作树和暂存区，保留已有修改。
将 `git rev-parse --git-common-dir` 的结果按当前目录解析为物理路径，确认是主库的 `.git` 后才能定位主库本地工具。
仅经授权入口操作，先核实加载本树 SDK。工具缺失或归属不明时停用本地流程，保留公开离线检查。

本地开发凭据仅存本机系统钥匙串，按最小权限分域隔离，不入仓、不落明文 `.env`。不得直接读取凭据、`.env*` 或原始私有数据。
私有工具与数据同公开工作树、离线测试和分发包物理隔离，禁止软链、硬链、复制或通过 `sharedDirectories` 挂载。
本机路径、设备名、认证信息、私有诊断与原始证据不得进入 Git、公开输出或分发包。

## 离线验收

按[架构说明](docs/architecture.md)定位入口，按[贡献指南](docs/contributing.md)初始化环境、运行测试与[项目门禁](scripts/check_project_rules.py)、核验分发包。记录实跑结果与未验范围。
改动检查规则、数据模型或样本格式时，合并前须由主控在禁用钥匙串的离线环境运行全量本地维护测试，零忽略、零失败、零跳过。
