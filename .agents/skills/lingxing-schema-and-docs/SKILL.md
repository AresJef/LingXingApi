---
name: lingxing-schema-and-docs
description: 编写和复核领星 Parameter、Schema、validator、API docstring、字段映射与历史示例补空。
---

# 让读者能选对入口并预测结果

先按 [AGENTS.md](../../../AGENTS.md) 核对平台约束、授权和隔离要求，再按[项目蓝图](../../../docs/project-blueprint.md)确认设计原则。

从读者手里的对象和要完成的动作写起。首句说明用途，紧邻参数写清会改变结果的单位、日期口径、缺失行为、默认值和限制。相近方法点明差异。错误要说明触发条件、发生阶段和下一步。遮住输出，先按文案预测调用结果，再用同版公开入口和离线样本核对。

从实际 Parameter 和返回类型追到嵌套模型、容器、联合分支、业务父类和 validator。共享定义按接口上下文核对，引用不扩大改写权限。面向最终使用者以简体中文编写说明，逐项核对 `description`、`examples` 和 `api.py` 的 docstring 三方一致。

字段原语的选用规则以[命名与类型手册](../../references/sdk-conventions.md)为唯一依据。按手册核对命名、类型、分区、单文件样本和附录中的证据键。样本顶层只有唯一五键：`endpoint`、`source`、`arguments`、`request`、`response`。

## 官方对照与手册门禁

- 改字段、参数、公式或说明前，按[只读流程第 1 步](../lingxing-read-only-api/SKILL.md#1-查官方定义)先查本地官方文档知识库。字段差异对照双向比对官方页面与当前树 SDK 契约，分列官方有而 SDK 缺失与 SDK 有而官方未列，标注获批忽略路径及已被建模的漂移，类型与含义并排由人判断。纯离线特例查询只列适用的附录条目和获批忽略路径，不比对字段契约，命中不代表路径仍未建模。仅能离线查手册时，须另行对照当前树或标明未验。亚马逊公开技术文档页可直接用网页工具查阅，遇登录墙、验证或受限页立即停步，请维护者提供脱敏材料。
- [手册第 2 章](../../references/sdk-conventions.md#2-接口与方法命名词典)的受控停用名由门禁直接读取，对新增、改名、转为公开或实质变更的参数与字段增量拦截，不保留旧公开名。需要保留发送键原拼写时用别名，不用停用名作公开名。
- 附录 A、B、C 均为唯一五列表（编号、适用方法、忽略建模路径、边界、决定及证据），门禁逐行校验。新增特例须经维护者明确批准，仅附录 A 可登记忽略建模路径，附录 B、C 不授予新豁免。编号全局唯一，删除后不重排，适用方法须是当前树真实存在的公开方法。条件消失时同步更新契约、示例和回归，并将对应条目退役，不留悬空行。
- 涉及检查规则、数据模型或样本格式的改动，合并前须由主控在禁用钥匙串的离线环境运行全量本地私有测试，零联网、零忽略、零失败、零跳过。

## 字段与类型

- 逐字段对照旧说明与可靠来源，保留准确信息，纠正未证实说法。Schema/Parameter 的 `Field.description` 单行，既无实际换行也无字面 `\n`。迁完删除字段上方旧重复说明，保留分区、实现原因、validator 说明、参数分隔线、输出示例注释和既有元数据。
- `Field` 先 `description`，再 `examples`。有其他原参数才另起一行 `# - - - - - - - - - -`，其后保留原配置。不擅加 title、default、约束或 sdk_doc、unit、source_declaration、ordinal 等冗余元数据。
- 全仓统一使用 `from __future__ import annotations`，放在可选模块 docstring 后、其他导入前。禁用编码头、`Optional`、`typing_extensions` 和 `# fmt: off`。前向引用直接写类型名，运行时别名、Literal 和数据字符串保留语义。核对 `typing.get_type_hints`、模型重建与序列化结果。
- 十个板块统一执行 `validator_cls` 规则。Pydantic validator 的首个 `cls` 不加类型注解，其余参数和返回值完整注解。字段、常量、函数和方法明确类型，含容器元素、键值与 `-> None`。未知输入优先用 object 再验证。
- 参数校验统一走静态方法 `BaseAPI._validate_params`。按传输格式和空值语义优先复用 `fields.py` 的 `NonBoolNonNegativeInt`、`NonBoolInt`、`NonNegativeFloat`、`FiniteNumber`、`FiniteNumberOrStr`、`AllowEmptyNonNegativeIntList`、`NonNegativeIntList`、`IntList`、`CsvNonNegativeInts`、`NonEmptyStrList`、`CsvNonEmptyStrs`、`RawStrList`、`DateStr`、`MonthStr`、`DateTimeStr`。
- 响应按契约选 `ResponseDateStr`、`CommaSeparatedList`、`IntOrNone2Zero`、`FloatOrNone2Zero`、`StrOrNone2Blank`、`ListOrNone2Empty`。需要保留 null 时才声明可空，避免机械套用 `X | None`。嵌套列表用 `FlattenDataMixin` 非变异展平。

## API 方法 docstring

参数类、字段、validator 和方法只讲含义、使用规则、返回行为及必要限制和错误，保留状态影响、None 拒绝、非零业务码抛错等说明。内部采集次数、开发记录、样本覆盖和验收结论另存。按以下顺序写，保留 Markdown 和 Google 风格段落。

1. 用一句中文说明调用能得到什么。
2. 写 `## Docs`，下一行用 `领星接口文档: 板块.[接口](官方链接)`，核对真实板块、接口名和链接，不改纯 reST。
3. `Args` 按实际业务参数名、类型和含义写，无业务参数则省略。测试固定值不当作 SDK 默认。即便发送名不同，方法参数说明一律不加原参数尾注，清理时仅删尾注。Parameter 字段和响应说明仍按原名规则。
4. `Returns` 写实际声明的 `模块.schema.模型名` 和一句返回含义，共用模型沿用 `base.schema`。不重复属性访问或 dump 说明，不虚构 Raises。
5. `Examples` 只用简短操作说明和两个 `.. code-block:: python`。每个指令后空一行，代码多缩进一级，段落间空行。第一段用实际 await 调用并 `print(result.model_dump())`，第二段展示公开模型字典。每个字段的准确注释独占上一行。短简单列表可单行，对象或长内容合理分行，不设任意长度阈值。

## 核对发送与返回

- 区分大小写比较 SDK 公开名和实际 wire 名。完全相同去掉冗余原名，不同补准确原名。响应核对别名、生成器、validator、实态和官方说明。请求沿转换、序列化和传输位置核实，不能把 `validation_alias` 直接当发送键。展平写明完整路径，兼容别名、多来源和派生值分别解释，不伪造一一映射。
- 以当前 Schema 及完整校验链判断合法输入。不前置精确 Python 类型过滤，不强设 `strict=False`，不把 Literal 提示升级成运行时枚举。保持 required、default/default_factory、别名、约束与转换。nullable 不等于允许缺键。
- 独立核对每条记录的缺键、额外键、实际嵌套分支、映射、序列化和数量。可空不放宽完整 data 复读，解析成功不能排除忽略字段。元数据修改用同一冻结样本比对逐字段类型、值、dump、JSON 和两种 by_alias 下的验证及序列化 Schema，仅允许目标 description/examples 差异。
- 沿用业务命名。不擅加严格月份格式或枚举限制。逐接口核对日期时间 helper，发现不安全后缀拼接先报位置、触发输入和后果，待明确决定再处理。

## 示例取值与缩略

- 从核验脱敏来源经真实模型默认 `model_dump()` 取得公开字段和精确输出类型，不拿 wire JSON 代替，不为示例改验证或序列化模式。`Field.examples` 外层列表只装一个典型字段值，保留自然嵌套，须可 JSON 序列化，不写成 default，不解析或截断不透明 JSON 字符串。
- docstring 和模型 examples 内每层非空列表只展示首个完整代表项，递归保留对象字段和说明，空列表仍空。旧合法尾省略号可留，不新增到真实数据或 Field.examples。单项展示与约束冲突时报告准确路径，勿造非法值。raw/pass/fixture 与运行输出保持完整，response_count、total_count、嵌套数量及汇总保留原值和含义。
- 查完整 fixture 与合格补充证据，避免只看首条。优先有信息的非空值。data 子树可有据组合不同合格记录，保持 ID、枚举、表达式、数量和明细一致。广告指标必须整行取自连贯真实记录，禁止拼造或改数。根 request_id、response_time 按[脱敏流程](../lingxing-redaction/SKILL.md)处理，其他外层业务字段与计数保持。
- 静态示例逐字段留来源路径、对象路径和当时 SHA256。合法重采、虚构 ID 重分配或重排不强制重写。当前真实 fixture 另验完整契约，不为文档误报放宽 Schema。

## 示例空缺与历史回补

1. 逐接口、逐路径查空列表、空串、null 和未实例化嵌套结构。0 和 False 有效。保留已有可靠来源的示例。
2. 按[只读限额](../lingxing-read-only-api/SKILL.md)规划不同有效对象、有依据的参数、必要轮次和间隔复读。不得为文档扩大联网、自动重试成功空、修改 SDK 重试或沿用历史专项预算。有真实非空证据则追加完整 raw → pass → 显式脱敏 fixture 链，补示例和验证。仍空则保留空并记录实际范围及未覆盖原因。
3. 获明确授权后才从 Git 原版 docstring 回补缺失、空列表、空串或 null。只填空，不覆盖已有值或关联身份，沿用新命名与映射，不恢复忽略或移除字段。仍须每层单项并适配当前模型，不兼容就报告。
4. 逐路径留原版来源、SHA、映射和脱敏依据。历史回补不改 raw/pass/fixture，不计新增实采覆盖。真实、合成、历史和未验分别记录，组合示例不冒充同一实采记录。
