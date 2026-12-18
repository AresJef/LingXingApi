# SDK 命名与类型规范手册

## 1. 总则与共享原语

命名词典和七区排序适用于新接与重构接口。未触及的老接口不批量改名或重排。先核对[权威层级与审批](../../AGENTS.md)，再从公开方法逐层追到参数模型、传输、原始响应和公开输出。下列类型名表示选型契约，采用前核实当前版本的实现。

发现高频复用的规则，主动列出调用方、共同语义和差异，提议共享原语。优先采用标准库、Pydantic 和原生 `pydantic_core` 能力，确认共享边界并获批后实施。接口特有转换留在业务层。高复用类型优先用原生 `core_schema` 或已有 Rust 依赖 `rsTimes`。改写 `core_schema` 时，须与原实现同时实测正常非空和空值或稀疏两种输入分布，两组性能均不得退化。

**分层行为等价铁律**。除已批准的安全收紧外，逐层核对 Python 和 JSON 输入接受域、转换与错误阶段、缺键和 null、默认值、别名、发送内容、输出类型和值及序列化。能 100% 等价才直接替换并附正反例等价单测。任一层无法等价就列最小反例、受影响接口及选项，交维护者确认，禁止自行折中。

数值守卫必须在整数转换前拒绝布尔值。先在内侧整数类型上施加 `Field(le=...)`，外包拒布尔守卫，最后再联合空值。写 `NonBoolInt | None` 或 `NonBoolNonNegativeInt | None`，严禁 `Annotated[int | None, guard]`。

## 2. 接口与方法命名词典

公开方法、参数与字段用 `snake_case`，模型用 `PascalCase`。查询按资源命名，集合用复数、条目用单数，写方法用动作加对象。沿用板块词根，发送键保留原拼写。同名同类型以语义、标识域和单位均相同为前提，禁止仅凭同名强转。

| 语义 | 公开名与边界 |
| --- | --- |
| 核心实体 | 店铺 `sid`、站点 `mid`、卖家 `seller_id`、仓库 `warehouse_id`、分类 `category_id`、品牌 `brand_id`、记录唯一标识摘要 `uid_md5`、记录索引 `uid_idx`、商品 `asin`、父商品 `parent_asin`、卖家商品编码 `msku`、本地商品编码 `lsku`、履约网络编码 `fnsku`。禁止裸 `sku`，不能判域先核实。 |
| 金额 | 总金额 `_amt`、单价 `_price`、成本或成本口径花费 `_cost`、单项收费 `_fee`、费用集合或合计 `_fees`。注明币种和含税口径。独立且无歧义的单一金额字段可保留 `amount`。 |
| 数量与比例 | 实物数量 `_qty`，记录或事件次数 `_count`。独立且无歧义的单一数量字段可保留 `quantity`。发生率 `_rate` 和比值 `_ratio` 用小数尺度，`_pct` 用百分数尺度（如 0.15 与 15）。写清分母与尺度，保留返回值。 |
| 日期时间 | 日期 `_date`，未指定时区的时间 `_time`，协调世界时 `_time_utc`，当地时间 `_time_loc`，中国时间 `_time_cn`，时间戳 `_time_ts` 并注明单位。停用 `_time_local`、`_time_cnt`。 |
| 标志与文本 | 状态用 `is_*`，拥有或存在用 `has_*`，禁裸形容词。币种符号用 `currency_symbol`，备注用 `note` 或 `_note`，停用 `currency_icon`、`remark`。 |

**受控停用名**。门禁直接读取下表，匹配区分大小写：`exact` 要求名称完全相等，`suffix` 要求名称以其结尾。新增、改名、转为公开、因换父类新暴露，或同名声明的类型、必填性、默认值、传参方式发生实质变更的接口参数与模型字段不得命中。仅调整格式、注释、文案、无关参数或原样移动文件的存量不受影响，发送键的原始拼写和字段别名不受限制。

| 匹配方式 | 停用名 |
| --- | --- |
| `exact` | `sku`, `skus`, `currency_icon`, `remark` |
| `suffix` | `_time_local`, `_time_cnt`, `_remark` |

## 3. 请求参数

- 整数 ID、分页、数量、天数等非状态位拒绝布尔值。有非负依据用 `NonBoolNonNegativeInt`，可有符号用 `NonBoolInt`。保留允许布尔输入的 0/1 状态位或枚举位用 `NonNegativeInt`，不据此增加枚举限制。
- 写接口浮点输入拒绝 `bool`、`NaN` 和正负无穷。确认非负用 `NonNegativeFloat`，允许负数用 `FiniteNumber`，契约允许字符串分支才用 `FiniteNumberOrStr`，字符串不得绕过非有限数检查。禁止擅加 `ge=0`。
- 禁用裸容器。公开方法按实际接受域逐层标注，如 `Sequence[Mapping[str, object]]`。仅接受具体列表或字典时写具体泛型，核实字符串、字节串与嵌套值边界，参数模型按真实转换结果声明。
- 禁止冗余 `alias == name`。先查 MRO，父类异名 alias 需显式覆写时保留同名 alias，如 `finance.Receivables.mids` 覆盖 `FinanceShare` 的 `countryCodes`。核对实际发送键和省略行为。

## 4. 响应模型与字段顺序

**零 None 三铁律**

1. 标量必填。允许显式 null 时按语义用 `fields.py` 的 `*OrNone2*` 转零或空串，否则拒绝 null。
2. 可返回 null 的列表用 `ListOrNone2Empty[T]`，明确元素类型。整个嵌套对象确有缺席语义时单独声明 `Model | None`。
3. 只有证实会缺键才给合理的同类型默认值或工厂，区分 SDK 补值和服务端原值。允许 null 不代表允许缺键。

日期字符串按已确认的解析与输出口径复用 `ResponseDateStr`，日期作字典键时仍检测归一化后的重键冲突，禁止静默覆盖。`CommaSeparatedList` 只共享空值处理、类型守卫和原样拆分，保留空段、空白、顺序及重复。清洗或元素转换由具体接口决定。

按以下七区排列，跳过空区。每个非空区在首字段前用独立的 `# 分区名` 节标题，标题前空一行。区内先基础项再派生项，子项在小计和总计前，比率紧随相关项。

1. 主键与联合索引
2. 店铺、站点、仓库与关联实体
3. 商品标识与描述属性
4. 业务状态、分类与标志
5. 业务日期与时间范围
6. 数量、金额、费用与派生指标
7. 备注、创建更新信息与其他辅助字段

用全部可用实采逐行反算公式。精确相等用 `=`，近似用 `≈` 并说明误差，条件成立才相等时写出条件及例外。保留原符号，避免重复计入，禁止用推算值覆盖返回值。

## 5. 错误与空值契约

遵循[三条 SDK 不变式](../../AGENTS.md#3-条-sdk-不变式)，分别核对 Bearer 单头及参数错误、平台订单与源报表的边界、成功空页的证明范围。按[架构说明](../../docs/architecture.md)判定成功并读取消息。写后响应解析失败时业务可能已经生效，禁止据此重发，先核实业务结果。

- SDK 业务异常（`BaseApiError` 及其子类）的 `data` 快照仅将忽略大小写后精确匹配认证凭据键的值替换为 `***`，保留其他业务数据供排障。每次读取返回深拷贝，只有异常文本中的数据展示会截断。`FlattenDataMixin` 缺键时退出异常处理上下文，清理引用原始数据的局部变量后抛出 `ResponseDataError`，沿用同一快照规则。业务数据仍可能需要保密，调用方不得将异常原文或 `data` 整段写入公开日志。
- OAuth 令牌端点异常不得附带令牌响应原文。
- 维护侧的公开样本、文档示例和私有诊断均不得泄露认证信息、原始私有输入或响应、局部变量。

## 6. 文档、示例与公开样本

用简体中文面向使用者说明用途、单位、默认值、限制和错误处理，禁用内部流程术语。以下对照表说明模型字段的微格式要求。

| 规则 | 留、改、废及判据 |
| --- | --- |
| 字段文档 | 留。公开实例字段用 `Field`，私有字段和 `ClassVar` 除外。 |
| 冗余元数据 | 废。禁止另加 `sdk_doc`、`unit`、`source_declaration`、`ordinal`。 |
| 参数顺序 | 留。先 `description` 再 `examples`，其后才是配置。每个字段均须提供示例。 |
| 说明 | 留。使用非空、单行连续的静态字符串，禁止实际换行和字面换行标记。 |
| 例值 | 留。`examples` 用静态列表，恰含一个可序列化为标准 JSON 的典型值。 |
| 缩略 | 留。示例中每层非空列表只保留一个完整代表元素，对象列表展开换行。 |
| 排版 | 留。`Field(` 后换行，关键字参数各占一行，相对字段缩进四个空格。 |
| 分界线 | 留。有配置时在文档与配置间独立写 `# - - - - - - - - - -`，无配置时不写。 |
| 格式化开关 | 留。完成区域禁用 `fmt` 开关，也不得受外层关闭格式化影响。 |
| 句末标点 | 改。推荐句末用句号「。」，不作硬门禁。 |

按[模型与文档规则](../skills/lingxing-schema-and-docs/SKILL.md)比对公开调用、字段说明与默认 `model_dump()`。

新接或重构接口每个场景发布一份自包含的精炼 JSON。顶层必含五键。`endpoint` 标识对应的 SDK 接口，`source` 标识样本来源类别，须核查不含私有路径或原文。`arguments` 记录公开 Python 入参，`request` 记录转换、省略和别名处理后实际发送的业务参数及位置，`response` 保留完整脱敏响应，含外层、空值、全部记录和忽略建模的键。去除凭据、认证头、私有诊断和外部文件依赖。文档可缩略，样本不可截断。旧清单仅供旧测试使用。发布只按[脱敏流程](../skills/lingxing-redaction/SKILL.md)执行。

## 7. 豁免准入与变更治理

逐接口列明方向、字段路径、触发条件、证据、影响及专用检查，经维护者明确审批后登记。不得跨接口类推或扩大豁免。变更时同步更新契约、示例和回归，条件消失时一并退役。附录 B、C 不授予新豁免，既有决定仅在列明范围内有效。历史采集范围不授予新请求额度，原始验收证据仅存本地非公开档案。

附录 A、B、C 均用唯一的五列表，门禁逐行校验，格式不符即阻断，不兼容旧两列表头。`编号` 全局唯一且稳定，删除后不重排。`适用方法` 为英文逗号分隔的完整 `module.Method`，每项都须是当前树真实存在的公开方法，禁止通配符、短名、类名和前缀。`忽略建模路径` 无忽略项填 `—`，仅附录 A 可填路径，用英文逗号分隔，每项以 `request.` 或 `response.` 标明方向，`*` 只匹配单层数组下标，不得以 `*` 结尾。同一方法的同一路径只能授权一次。有条件放行和缺键补值不属于忽略建模，不得写入该列。另行强校验本身不授予忽略建模许可；经明确批准不接入模型的键可按精确路径登记，专用契约继续强校验。每个附录至少有一行数据，表体为空即阻断。

## 附录 A 正式批准特例

| 编号 | 适用方法 | 忽略建模路径 | 边界 | 决定及证据 |
| --- | --- | --- | --- | --- |
| A01 | finance.IncomeStatementSellers, finance.IncomeStatementAsins, finance.IncomeStatementParentAsins, finance.IncomeStatementMskus, finance.IncomeStatementLskus | — | IncomeStatementSellers 入参 | query_dimension 名称保持，Parameter 默认 None；交易状态先 strip 再将 DisbursedAndSettled 映射 DisbursedAndPreSettled，币种沿原三字符验证后大写，不加白名单。IncomeStatement 继承这三项行为，四个产品维度接口仅同步相应SDK说明，不推广店铺实测。店铺日期闭区间、日差31天、同月整月、汇总、整页定位、币种与筛选边界按已确认说明记录，均不新增本地限制；不改响应Schema、共享base或正式数据链。 |
| A02 | finance.IncomeStatementSellers, finance.IncomeStatementAsins, finance.IncomeStatementParentAsins, finance.IncomeStatementMskus, finance.IncomeStatementLskus | — | IncomeStatement.platformFee | 共享字段公开名由 fba_selling_fees 改为 selling_fees，保留 float、必填性、platformFee 输入别名、字段位置及原金额；不保留旧公开字段，不新增渠道拆分字段。表示 FBA 与 FBM 订单的销售佣金合计，不含 FBA 履约费及销售佣金退款；五个查询维度共用此决定。 |
| A03 | finance.IncomeStatementSellers, finance.IncomeStatementAsins, finance.IncomeStatementParentAsins, finance.IncomeStatementMskus, finance.IncomeStatementLskus | — | IncomeStatement 退货费用 | sharedFbaCustomerReturnFee 公开为 fba_customer_return_processing_fees_alloc，说明为买家退货按件处理费（分摊）；sharedFbaTransactionCustomerReturnFee 公开为 fba_customer_return_logistics_fees_alloc，说明为买家退货物流相关费用（分摊）。五查询共用，保留原类型、必填性、别名、值与位置；不保留旧公开字段、不附加未确认的 Amazon FeeType 映射。既定公式组成及前项的候选性质保持，仅同步字段引用。 |
| A04 | finance.IncomeStatementSellers, finance.IncomeStatementAsins, finance.IncomeStatementParentAsins, finance.IncomeStatementMskus, finance.IncomeStatementLskus | — | IncomeStatement MCF 用语与公式展示 | 本资源共享及查询模型的字段 description 首次提及 MCF 时统一写“亚马逊多渠道配送（MCF）”，不扩大费用或数量含义。fba_transaction_fees 同样保持单行 description，源码排版可折行，不在字符串中加换行；近似式、原符号、五项组成、两项候选说明及重复计入提醒保持。字段名、alias、类型、默认、顺序与数值处理保持。 |
| A05 | finance.IncomeStatementSellers, finance.IncomeStatementAsins, finance.IncomeStatementParentAsins, finance.IncomeStatementMskus, finance.IncomeStatementLskus | response.data.records.*.otherFbaTransactionFees | IncomeStatement 共享支出字段 | Sellers、Asins、ParentAsins、Mskus、Lskus 共用的 `IncomeStatement` 直接定义六个必填无默认 float：platform_expenses、platform_other_fees、agl_inbound_fees_alloc、send_inbound_fees_alloc、fba_mcf_preferred_fees_alloc、fba_storage_reservation_fees_alloc，保留对应原始输入别名；不使用店铺专有字段或排序钩子。仅输入 `data.records.*.otherFbaTransactionFees` 永久明确忽略建模，不作为公开属性/输出键，不加入公式，原始响应完整保留；不扩展为其他字段的忽略许可。不改变其它既有字段、默认值及未定公式，不因异常币种记录的 null 擅自补零。仓储预留费后续已确认计入 totalStorageFee 的22个金额子项，文档按当前 SDK 名称及原符号求和，不加入数量、单列入库配置费或国际入库运输费，不重算；该小节子项在前、小计在后。上述决定不代表五个接口已完成正式接入。SEND 现公开名为 send_inbound_fees_alloc，保留 sharedFbaSendFee 与必填 float，不提供旧公开字段。 |
| A06 | finance.AdsCampaignInvoices | — | AdsCampaignInvoices 正式接入与脱敏 | 用户另行授权完整接入并明确同意身份脱敏：复用202份已存成功响应，不新增请求；2份拒绝和2次无正文未知只留私有诊断。响应仅 data.*.invoice_id/campaign_id/campaign_name/items.* 及既有全局元信息替换，请求sid/invoice_id/search_value同步采用本接口批内稳定映射，保留关联及搜索所需格式、CSV重复/顺序/空段、items顺序；不跨接口统一身份。金额、数量（含CPC -1/-3及vCPM -1）、币种、类型、origin及line_number原值保持，不新增约束。五份历史请求保留当时wire，不伪装为当前参数行为；SBV非空未覆盖。 |
| A07 | finance.AdsCampaignInvoices | — | AdsCampaignInvoices 字段命名与顺序 | 保留 event_count 与 cost_per_event 及 cost_event_count/cost_per_unit 输入别名；currency_icon 公开名改为 currency_symbol，allocation_amt 改为 other_allocation_amt，原输入别名保持，不保留旧公开属性或输出键。字段顺序为 invoice_id、campaign_id、campaign_name、ad_type、source、items、currency_symbol、price_type、event_count、cost_per_event、cost_amt、other_allocation_amt。说明迁入面向使用者的单行 description，类型、必填性、默认、转换及数值原值不变；不新增枚举、精度、金额公式校验、唯一性或 line_number 字段。后续用户已批准在 AdsCampaignInvoices 类 docstring 写明按同店铺同发票完整活动明细核对的三条汇总公式及发票总额公式；后一条说明通常成立、极少数历史记录可能不满足，不重算或强制校验金额。 AdsCampaignInvoice 类 docstring 另说明活动费用与计费事件数量、平均每次事件费用相关，但计算结果可能存在差异，以接口返回的活动费用为准，不承诺乘积等式。此修改不代表完整接口接入。 |
| A08 | finance.AdsCampaignInvoices | response.data.*.line_number | AdsCampaignInvoices 发票归属 | 仅条目 AdsCampaignInvoice 新增必填、无默认 invoice_id: str，原样保留该广告活动费用所属的发票编号；不新增去空白、格式、非空或唯一性约束。同步字段说明、脱敏示例及公开输出示例；其余字段、入参、共享base和正式数据链不变。用户已明确不加入 data[*].line_number；仅本接口该原始字段列入已批准忽略清单，不作为公开属性或输出键，原始响应仍完整保留，独立结构核对仅豁免该一键，不推广到其他字段或接口，也不据当前全0推断业务含义。 |
| A09 | finance.AdsCampaignInvoices | — | AdsCampaignInvoices 入参 | 仅本参数模型将ads_type标量或列表逐项strip，再将不区分大小写的SP/SB/SBV/SD映射为官方全称；保留未知非空字符串、顺序、重复、空列表、None省略及既有非法输入边界，公开类型说明单字符串或字符串列表。search_field先strip再将campaign_name映射ads_campaign，仍用search_type发送，其他非空值不新增枚举限制；search_value沿既有strip，配对仅说明，不强制校验。offset/length说明整页定位、固定页长递增、None省略后的默认0/20及length=0空页，不增加对齐或上限。sid保持原入口、验证和说明；invoice_id必填、不接受None，支持原字符串CSV及字符串列表，列表逐项strip后英文逗号拼接，保留顺序/重复、不限100条，空列表及去空白后的空元素或非字符串元素拒绝；原字符串仅保留既有整体strip，不新增分段校验。不改共享base、响应Schema、正式工具登记和数据链。本接口五项使用边界仅补充说明，保留msku非正式Literal、全部字段别名和运行行为。 |
| A10 | finance.AdsInvoiceDetail | — | AdsInvoiceDetail 响应字段 | 仅详情公开字段 currency_icon 改为 currency_symbol，输入仍用 currency_icon；不保留旧公开属性或输出键。payment_method、billing_start_date、billing_end_date 使用 StrOrNone2Blank，显式 null 转空字符串、缺键拒绝且无默认，日期保留 from_date/to_date 别名；billing_address 原类型和 address 别名保持。九字段说明按已确认含义迁入单行 description，删除旧字段说明、保留分区；不新增付款方式枚举、日期格式或账期结束日包含性规则。详情 data 保持必填、无默认，类型为 AdsInvoiceDetailData \| None；仅原始 code、total 均为精确整数0，且 data 恰含九个已知原始键、全部显式 null 时，复制输入并归一化为 data=None、response_count=0、total_count=0。不能仅凭 total=0 判空；正常单对象及部分可空字段保持原解析，直接 data=null、data 缺键、占位缺/多业务键及其他 code/total 不新增接受。字段及无匹配阶段不改 AdsInvoices 列表或共享 base；后续用户另行授权完整接入，固定复用347份已存详情响应（339正常、8无匹配），不追加请求。正式响应脱敏只替换data.invoice_id及既有全局根元信息，请求sid/invoice_id使用本批稳定映射，保留编号字符外形、首尾截取/大小写/内部空格对照、双向错配和复读关系；sid=0及全部null保留。address非空仍无来源，已结束的300次地址采样预算不扩增；历史SDK拒绝与当前接受分开记录。 |
| A11 | finance.AdsInvoices | — | AdsInvoices 响应 | 条目改名为AdsInvoice，列表响应保留AdsInvoices；新增必填无默认currency_symbol: str，对应currency_icon并保留原字符；allocation_amt改为other_allocation_amt，对应other_allocation_fee，不保留旧公开属性/输出键。原字段必填性、默认及输入别名保持；后续仅列表条目payment_method、billing_start_date、billing_end_date改为StrOrNone2Blank，显式null转空字符串，缺键仍拒绝、无默认，日期保留from_date/to_date别名，其余类型与行为不变。仅本模型对显式code=0、total=0且data=null复制输入并转为空列表；data缺键、其他code/total或非法data不放宽，共享base不改。按发票编号→店铺/国家→状态/付款方式→开票/账期→币种→花费/税费/调整/总额排序；不增加金额平衡、重算、精度、日期、时区、枚举或msg规则。description/examples使用同一核验真实行；仅sid/store_name/invoice_id按本次批准替换，编号保留字符格式，其余业务原值与完整响应数量保持，根request_id/response_time沿既有全局示例规则。该Schema阶段本身不表示正式链完成；用户后续另行批准完整正式接入及批量脱敏：响应sid/store_name/invoice_id和请求对应sids/search_value按本接口批内稳定替换，保留已验证前缀/子串关系；站点、日期、分页、广告类型、状态、币种、金额及其他业务值保持。正式集合复用74份已存响应，127份补充证据不混入；旧短代码数组请求不伪装成新参数行为，两份null历史SDK失败仍单列历史事实，不新增请求。 |
| A12 | finance.AdsInvoices | — | AdsInvoices 入参 | 仅本参数模型将ads_type标量或列表逐项strip，再将不区分大小写的SP/SB/SBV/SD映射为官方全称；保留顺序、重复、空列表、None省略及未知非空字符串，不新增枚举限制。search_field先strip再将campaign_name映射ads_campaign，search_value沿既有strip；配对仅说明，不新增强制校验。offset/length说明整页定位、固定页长递增、None省略后的默认0/20与0非默认，不增加对齐/上限。mids/sids分别筛选站点/店铺且组合取交集，保留复数wire键及原ID验证；日期筛选开票日期，原宽松解析、时区及跨度行为不变。不改AdsCampaignInvoices、共享helper或响应Schema/data=null；响应差异留待独立决定。保留SBV及其原全称映射，只补充视频发票可能出现在SB结果的使用边界；按campaign_id关联发票活动与创意VIDEO类型核对，不推定所有视频均归SB或SB可保证全覆盖。 |
| A13 | finance.UserFeeTypes | — | UserFeeTypes | 真实外层恰为code/msg/data，专用契约仅豁免其余根元信息缺失，并核对SDK生成值及完整业务字段；不伪称服务器返回元信息。仅data.*.id/name/fpoft_id按显式配置脱敏，sort=0保留。 |
| A14 | finance.LedgerValuation | — | LedgerValuation 入参 | 日期类型整数 1/2 与字符串 "1"/"2" 分别规范化为 "01"/"02"，原 "01"/"02" 保持；仅本字段明确拒绝 bool/float，其他值沿原 NonEmptyStr 验证，不新增枚举限制。字符串按用户后续批准先 strip 再补零，带首尾空白的 1/2 也统一为 01/02；不改共享 base、未知整数的既有拒绝或其他参数。transaction_types 保持 None 可选且省略；length 保持 None 省略，文档说明服务端默认分页大小回显 10000，不表示长度上限；offset 说明整页表现并建议固定页长递增，不增加对齐限制或版本请求头。该入参阶段仅修改入参及说明；后续响应与正式接入按下一行的独立授权完成。 |
| A15 | finance.LedgerValuation | — | LedgerValuation 响应 | 原22字段保留类型、必填性和wire映射；六结存成本公开名为 purchase/logistics/other_unit_price 及对应 _amt，source_reference 对应 origin_account，source_update_time 对应 source_data_time，disposition 保持；旧公开名不保留，请求 source_numbers 不改。补齐32字段：serial_number 为必填 str；settlement_date/sales_platform 为 StrOrNone2Blank，缺键或 null 输出空字符串；balance_qty_chg 对应 change_quantity 为 int、缺键默认0；其余6项 _unit_price_chg/_amt_chg 对应原 change_* 为 float、缺键默认0.0，显式 null 仍拒绝。补零为 SDK 默认，不表示源数据真实零，原文缺键保留；变动单价为本次变动采用单价，不是两个单价之差。按流水标识→店铺/仓库/商品/属性→动作/单据→业务日期→本次变动→结存→数据更新排序；description、examples 与同一脱敏真实行核对，不新增时区、币种、公式或枚举限制。已另行授权完整正式接入和按Ledger原则最小身份脱敏，复用48份固定主采，28份版本/日期类型响应仅作补充证据，不新增采集。 |
| A16 | finance.LedgerSummary | — | LedgerSummary | 公开 uid→uid_md5；lost/found/damaged/disposed_events 分别改为 lost/found/damaged/disposed_qty；other/unknown_events 改为 other/unknown_event_qty。原输入别名、25字段必填性及数量有符号转换保持，旧公开属性/输出键不保留。summary_date 使用 rstimes.parse_str 与项目 DEFAULT_DATE 输出 YYYY-MM-DD，年月补1日、完整日期保留实际日，不新增严格格式或枚举限制。期末仓内库存按期初与有符号变动相加，在途数量独立列示，不新增强制平衡校验；transfer_net、transfer_in_transit、received、customer_shipment、customer_returned、seller_removal 已批准追加 _qty，opening_balance/closing_balance 保留。已按用户确认顺序列示：联合索引→卖家/库存位置→商品标识→库存状况→期初→入库/客户发货退回/移除→调拨净变动及紧邻的在途→库存调整→期末，summary_date 最后；公式仍排除在途，字段定义和数值保持。用户已另行授权完整接入，复用既有45份原文，当前工具入口只离线导入，不增加请求。显式脱敏仅 traceId 及 data.records.* 下 uniqueMd5/sellerId/asin/msku/fnsku/title，并同步请求对应身份数组；本接口批内完整字符串同值同映射、不同值不合并，保留类型、长度、字符类别、分隔位置、空标题和其余19业务字段，不跨接口共享或解析标题子串。traceId 沿实采完整50字符外形，不按普通36字符UUID截断。固定请求/分页/复读、5根键/11分页键/25业务键及原字节pass完整核验；非空orders/countId/maxLimit仍无来源，不作结构已覆盖声明。 |
| A17 | finance.LedgerDetail | — | LedgerDetail | 明细公开字段 uid→uid_md5、qty→quantity，原 uniqueMd5/quantity 输入别名保持；uid_idx 不变，旧公开属性与输出键不再保留。17字段的必填性、类型与转换不变；数量保留符号，disposition_code 为库存类别，disposition 为具体状况；不改 LedgerSummary 的运行行为。原文5个根键、11个分页键和17个记录键完整核验；success及9个技术分页辅助项保留完整原文且逐项检查，不新增公开业务字段，不放宽未知字段或共享基类。分页说明既有按offset与length确定整页的表现，建议固定length并按其倍数递增offset；不增加精确行偏移换算、额外包装或本地对齐限制，不将有限观察写成普遍服务端公式。 显式脱敏仅traceId及data.records.*下uniqueMd5/referenceId/sellerId/asin/msku/fnsku/title；用户明确保留fulfillmentCenter，其余业务字段和JSON类型保持，同批对应请求身份及reference子串/前导零关系保持，不推广跨接口映射。 |
| A18 | finance.ShipmentSettlements | — | ShipmentSettlements.message | 原文保留 msg，公开输出仍为 message，不新增 msg 字段，不扩大实际原文或分页契约，不改变请求层错误判断。 |
| A19 | finance.ShipmentSettlements | — | ShipmentSettlements 原文包装 | 仅本接口成功原文为code=1、success=true及msg/traceId/data，专用契约完整核验11个分页键、44个记录键、全部记录和两层公开输出；9个技术分页辅助键保留于raw/pass/fixture且逐项核对，不增加业务模型字段，未知键仍阻断。空页可current=0或total非零，不能以页号回显替代offset及完整data复读。显式脱敏限21个叶子路径，按本接口身份及字符外形命名空间保持本批关联，原空值/占位符和业务值保留；不扩展共享基类或其他接口。 |
| A20 | finance.Settlements | — | Settlements | 仅本接口当前原文根为code/msg/data，SDK外层默认元信息与完整展平结果分别核对；包装current不作为请求offset的回显，已观察空页size=0/pages=0且total可非零，按本接口专用契约核验。显式脱敏及既有空值/月份键转换限本接口；不放宽其他接口、未知字段或缺键。 |
| A21 | finance.Receivables | — | Receivables | 仅本接口的mids请求别名为mids，不修改FinanceShare的countryCodes；received_state表示成功转账金额与到账金额是否相符，不等同是否收款。结算年月输出为当月1日；完整核对7个原始根键、21个记录键及派生response_count，空页不证明元素覆盖。显式业务脱敏限data.*.sid/storeName/remark，并保持本批查询sids与响应sid关联；金额、日期、状态、原null/空串/0保留。金额公开名使用 income_amt/refund_amt/expense_amt/other_amt/credit_card_deduction_amt/other_item_amt，opening_balance/ending_balance 及原3个transfer_*_amt保持，所有原始输入别名保留；排序新增 income_amt/refund_amt/expense_amt/other_amt 到既有原字段的映射，兼容 income/refund/spend/other，不新增可排序业务项；未知非空名称仍原样交给服务端，不保证排序有效。不推广为其他接口规则。 |
| A22 | finance.Settlements | response.data.records.*.customerCountryCode | Settlements.customerCountryCode | 仅输入 `data.records.*.customerCountryCode` 明确忽略建模，不新增字段或改变模型extra配置；有值、空字符串、null或缺键均不影响该字段的忽略，默认输出不包含它。完整原始数据保留，此批准不扩展到其他字段、接口或未知结构；后续本接口专用契约沿用此精确路径决定。 |
| A23 | ads.SpCampaignHourData, ads.SpPlacementHourData, ads.SpAdGroupHourData, ads.SpProductHourData, ads.SpKeywordHourData, ads.SpTargetHourData, ads.SbCampaignHourData, ads.SbPlacementHourData, ads.SbAdGroupHourData, ads.SbTargetingHourData, ads.SdCampaignHourData, ads.SdAdGroupHourData, ads.SdProductHourData, ads.SdTargetHourData | — | 小时报告 | 仅已批准接口的检查视图可排除精确顶层next_token=null，原文保留，其他值/位置/缺键仍严格；指定小时复读使用完整行多重集，保留重复次数及行内列表顺序。限 SP、SB、SD 对应专用契约。 |
| A24 | fba.Shipments | response.data.list.*.item_list.*.zid | Shipments | 仅新增必填无默认 `Shipment.is_awd: IntOrNone2Zero`、`Shipment.remark: StrOrNone2Blank`、`ShipmentItem.asin: StrOrNone2Blank`；显式null沿既有helper转换，缺键仍拒绝。仅原始 `data.list.*.item_list.*.zid` 忽略建模，raw及显式脱敏fixture保留该键；不新增zid/parent_id，不改变Account映射。 |
| A25 | fba.ShipmentDetails | — | ShipmentDetails | 必填无默认 `shipper_contact: ShipmentDetailShipperContact`，三个子字段 `shipper_name/shipper_email/shipper_phone: StrOrNone2Blank` 对应 shipperName/email/phoneNumber；显式null转空串、缺键及整个对象null拒绝，非空值按本接口精确叶子脱敏，raw保留。保留原计划/货件ID方式和互斥的shipment_confirmation_id单号方式。本次只离线导入既有11份响应，不追加请求；拒绝诊断只保留私有raw。 |
| A26 | fba.ShipmentBoxes | — | ShipmentBoxes | 新增shipment_confirmation_id单号方式并保留原三参数调用；原inbound_plan_id与shipment_ids须成对提供，依据本接口实测两种标识不可混传。响应模型保留boxName等既有别名及全部商品继承映射；localBoxId作为业务序列保留。仅离线导入本批已存3份响应，混传拒绝仅保留私有raw；精确敏感叶子使用既有FBA身份与保格式脱敏机制，箱名独立分组。 |
| A27 | fba.ShipmentTransports | — | ShipmentTransports | 用户批准新增必填无默认的`ShipmentTransport.transport_alias: StrOrNone2Blank`，validation_alias为alphaAliasName；显式null转空串、缺键拒绝，其余五字段及查询参数行为保持。官方将该字段列为可选，SDK必填是本接口明确批准的策略，不称官方要求。只复用已存1份原文，精确身份叶子脱敏，承运名称/别名/运输类型/解决方案原值保留。 |
| A28 | fba.ShipmentReceiptRecords | response.data.*.new_source | ShipmentReceiptRecords | 日期与货件号至少一种，允许同时提供；保留原日期位置参数，未提供日期时货件号不能为空。`received_time_local: StrOrNone2Blank`对应received_date_locale，null转空串、缺键拒绝；`uid_idx: int`对应unique_index，紧接uid_md5，两者共同组成唯一索引，缺键/null拒绝、无默认。仅输入data.*.new_source忽略建模，原文与fixture保留；返回sid仅为入参回显，不能据此确认货件实际归属。不改任何时间原值或推断时区。只复用已存3份成功响应（1空、2份同记录对照），不新增请求；覆盖限声明窗口，分页等缺口保留。 |
| A29 | fba.ShipFromAddresses | response.data.*.type | ShipFromAddresses | 仅输入`data.*.type`明确忽略建模；不新增address_type，其他位置/接口及未知字段仍阻断。完整raw、脱敏样本和fixture保留type的实际类型和值，既有18字段/查询行为保持。仅离线复用已存8次只读响应；空响应保留私有覆盖诊断，7份完整非空响应进入pass/fixture，不放宽空列表覆盖。 |
| A30 | basic.RenameSellers | response.total | RenameSellers | 成功/失败独立场景，保留已批准total和空明细边界；固定失败一次POST，不能混入只读采集或把其他错误当预期失败。[契约](../../tests/basic_contract.py) |
| A31 | basic.EditExchangeRate | — | EditExchangeRate | 专用成功允许整数total=0；失败严格限定整数code=100、message=未知异常、error_details=[操作失败]、data=null、整数total=0，其余复用完整Schema；通用checker不放行非零码，SDK仍抛InternalServerError，不称修改成功。 |
| A32 | fba.StaPlans | — | StaPlans | length无本地上限，保留既有非负整数转换；statuses与date_type限制仍在，服务端length上限仍为200；不改共享helper/base。 |
| A33 | ads.AdsOperationLogs | — | AdsOperationLogs | 公开方法显式V2、工具复用公开调用；可选 next_token 与 offset 可同时发送，响应继承 ResponseV1Token；已批准的旧核验视图不再移除游标，现有原文及脱敏样本均保留；未经批准不发布真实非空游标。已接受分页warning仍保留failed检查/原始证据，不表示分页通过，其余失败继续阻止发布。 |
| A34 | fba.PlacementOptionBoxes | — | PlacementOptionBoxes | 保留既有total→box_qty的名称、类型、别名及原值，商品数量按quantityInBox独立统计；volumeUnit原样保留，不套用尺寸单位或换算。单窗口不证明total全局含义。 |
| A35 | fba.PlacementOptions | — | PlacementOptions.shipmentName | 仅 `PlacementOptionShipment.shipment_name: StrOrNone2Blank` 对应 `shipmentName`，显式null转空字符串、缺键拒绝、不添加默认值；其他模型同名字段不变。官方说明仅ACCEPTED时有数据，真实OFFERED/null原文保留，SDK输出按既有helper转换。 |
| A36 | fba.StaPlans, fba.PackingGroups, fba.PlacementOptions, fba.ShipmentDetails, fba.ShipmentBoxes | — | FBA外层时间副本 | 仅 StaPlans、PackingGroups、PlacementOptions、ShipmentDetails、ShipmentBoxes 的外层 `responseTime` 与 `response_time` 不要求值完全相等；前四接口的独立字符串检查保留，ShipmentBoxes 沿既有 ResponseV2 `Optional[str]` 类型及空值生成时间的时钟检查，不借取消等值收紧或放宽原类型域。其他副本、全部业务检查、SDK/base 及 camel `responseTime` 的实际优先级不改，不推广其他接口或字段。保留原差异原文，复用同一响应复验。 |
| A37 | fba.StaPlans, fba.StaPlanDetail, fba.PackingGroups, fba.PackingGroupBoxes, fba.PlacementOptions, fba.PlacementOptionBoxes, fba.ShipmentBoxes, fba.ShipmentDetails, fba.ShipmentTransports, fba.Shipments | — | FBA包装/详情 | 原始分页/上下文包装与SDK展平结果分别完整核验；拒绝对照或成功诊断能否公开只按各接口决定，不推广缺键/空结构豁免。 |
| A38 | tools.MonitorKeywords | response.data.*.is_parent | Tools.MonitorKeywords | 单整数 `mid` 按原键发送，实测窗口接受但不筛选站点。配对样本 146 条均为 `is_parent=0` 且邮编和城市非空。仅原始条目保留 `is_parent`，不加入公开模型，不推断含义。`is_parent=1`、空邮编、显式 null 或缺键未获真实覆盖，不放宽字段契约。见 [tests/test_tools_monitor_keywords.py](../../tests/test_tools_monitor_keywords.py)。 |
| A39 | finance.IncomeStatementSellers | response.data.records.*.salesTotal, response.data.records.*.totalFbaAndFbmAmount, response.data.records.*.totalFbaAndFbmQuantity, response.data.records.*.mcFbaFulfillmentFees, response.data.records.*.sharedOtherFbaTransactionFees, response.data.records.*.sharedOtherTransactionFees | IncomeStatementSellers 忽略建模 | 维护者已批准这六个原始键忽略建模，与 A05 的 otherFbaTransactionFees 合计七个，不作为公开属性或输出键。原始响应、通过样本和 fixture 完整保留。专用契约要求记录键集恰含这些键，不校验其值。不扩展到其他接口或其他键。见 `tests/finance_income_statement_sellers_contract.py`。 |
| A40 | finance.IncomeStatementAsins, finance.IncomeStatementParentAsins, finance.IncomeStatementLskus | response.data.records.*.totalFbaAndFbmAmount, response.data.records.*.totalFbaAndFbmQuantity | IncomeStatement 三个产品维度的合计键 | 维护者已批准 totalFbaAndFbmAmount 与 totalFbaAndFbmQuantity 无需映射，忽略建模，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约要求这两键存在，不校验其值。不扩展到其他接口或其他键。见 `tests/finance_income_statement_asins_contract.py`、`tests/finance_income_statement_parent_asins_contract.py`、`tests/finance_income_statement_lskus_contract.py`。 |
| A41 | finance.IncomeStatementMskus | response.data.records.*.totalFbaAndFbmAmount, response.data.records.*.totalFbaAndFbmQuantity, response.data.records.*.reportDateMonth | IncomeStatementMskus 忽略建模 | 维护者已批准这三个原始键忽略建模，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约要求这三键存在，不校验其值。不扩展到其他接口或其他键。见 `tests/finance_income_statement_mskus_contract.py`。 |
| A42 | finance.Transactions | response.data.records.*.level1Index, response.data.records.*.level2Index, response.data.records.*.groupBeginDate, response.data.records.*.groupEndDate, response.data.records.*.taxWithholdingPeriodStartDate, response.data.records.*.taxWithholdingPeriodEndDate | Transactions 忽略建模 | 维护者已批准这六个原始键仅在明细输入层忽略建模，不作为公开属性或输出键。完整原文和 fixture 保留。专用契约允许记录含有这些键，不要求存在，不校验其值。不扩展到其他接口或其他键。见 `tests/finance_transactions_contract.py`。 |
| A43 | ads.SpCampaigns | response.data.*.tags | SpCampaigns 忽略建模 | 维护者已批准原始键 tags 忽略建模，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约不校验该键的值，缺键与任意值均可。不扩展到其他接口或其他键。见 `tests/sp_campaigns_contract.py`。 |
| A44 | ads.SdCampaigns | response.data.*.tags | SdCampaigns 忽略建模 | 维护者已批准仅 SdCampaigns 的严格检查视图豁免原始键 tags，不加默认值，不建元素模型。原始响应与 fixture 完整保留。专用契约不校验该键的值，缺键与任意值均可。不扩展到其他接口或其他键。见 `tests/sd_entities_contract.py`。 |
| A45 | ads.SbCampaigns | response.data.*.creative, response.data.*.landing_page, response.data.*.tags | SbCampaigns 忽略建模 | 维护者已明确决定忽略这三个原始键，对应内容由 ads.SbCreatives 提供，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约不校验这些键的值，缺键与任意值均可。不扩展到其他接口或其他键。见 `tests/sb_entities_contract.py`。 |
| A46 | ads.SbKeywords | response.data.*.target_id, response.data.*.expression, response.data.*.target_bid, response.data.*.target_state, response.data.*.resolved_expression | SbKeywords 忽略建模 | 维护者已批准这五个原始键忽略建模，不再施加恒为 null 的条件，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约不校验这些键的值，缺键与任意值均可。不扩展到其他接口或其他键。见 `tests/sb_entities_contract.py`。 |
| A47 | ads.SbTargets | response.data.*.keyword_id, response.data.*.keyword_text, response.data.*.keyword_bid, response.data.*.keyword_state, response.data.*.match_type | SbTargets 忽略建模 | 维护者已批准这五个原始键忽略建模，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约不校验这些键的值，缺键与任意值均可。不扩展到其他接口或其他键。见 `tests/sb_entities_contract.py`。 |
| A48 | ads.SbCreatives | response.data.*.creative_id, response.data.*.creative.brandLogoCrop, response.data.*.creative.customImageCrop, response.data.*.creative.customImages.*.crop | SbCreatives 忽略建模 | 维护者已批准忽略这四处精确路径的任何值，不新增裁剪模型。其中顶层 creative_id 为已作废的原字段，公开 creative_id 读取 ad_creative_id。原始响应与 fixture 完整保留。不扩展到其他接口或其他键。见 `tests/sb_entities_contract.py`。 |
| A49 | ads.SbTargetQueryReports | response.data.*.country | SbTargetQueryReports 忽略建模 | 维护者已批准不加入 country_code，仅 SbTargetQueryReports 的检查视图忽略 data.*.country 的任何值，不扩展到其他路径或接口。原始响应与 fixture 完整保留。见 `tests/sb_reports_contract.py`。 |
| A50 | product.Products | response.data.*.br_invoice_list, response.data.*.supplier_quote.*.quote_cg_delivery | Products 忽略建模 | 维护者已批准仅这两处不映射，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约不要求这些键存在，不校验其值。不扩展到其他接口或其他键。见 `tests/products_contract.py`。 |
| A51 | product.ProductDetails | response.data.*.br_invoice_list, response.data.*.bg_tax_rate, response.data.*.category_full_name, response.data.*.qc_standard, response.data.*.spec_pack_list, response.data.*.declaration.merchant_pid, response.data.*.declaration.ns_pid, response.data.*.declaration.s_pid, response.data.*.supplier_quote.*.quote_cg_delivery | ProductDetails 忽略建模 | 维护者已批准这九处精确路径忽略建模，不作为公开属性或输出键，其中 quote_cg_delivery 与 A50 一致。原始响应与 fixture 完整保留。专用契约要求商品与申报对象上的八个键存在，不要求 quote_cg_delivery 存在，均不校验其值。不扩展到其他接口或其他键。见 `tests/product_details_contract.py`。 |
| A52 | purchase.Suppliers | response.data.*.payment_account_group.*.md5, response.data.*.payment_account_group.*.creatorDto, response.data.*.customer_supplier_id | Suppliers 忽略建模 | 维护者已确认 payment_account_group 内的 md5、creatorDto 不入公开 Schema，customer_supplier_id 已停用不输出。原始响应与 fixture 完整保留。专用契约允许账户对象含有 md5、creatorDto，要求行内存在 customer_supplier_id，均不校验其值。不扩展到其他接口或其他键。见 `tests/suppliers_contract.py`。 |
| A53 | finance.IncomeStatementAsins, finance.IncomeStatementParentAsins, finance.IncomeStatementLskus, finance.IncomeStatementMskus | response.data.records.*.isDisplayDetail | IncomeStatement 产品维度 isDisplayDetail | 维护者已批准 isDisplayDetail 不接入公开模型，不作为公开属性或输出键，原始响应与 fixture 完整保留。各专用契约保留对应的类型强校验，不降级：Asins 与 ParentAsins 须为布尔值，Lskus 须为整数，Mskus 须为 null。不扩展到其他接口或其他键。见 `tests/finance_income_statement_asins_contract.py`、`tests/finance_income_statement_parent_asins_contract.py`、`tests/finance_income_statement_lskus_contract.py`、`tests/finance_income_statement_mskus_contract.py`。 |
| A54 | product.AuxiliaryMaterials | response.data.*.is_aux | AuxiliaryMaterials is_aux | 维护者已批准仅 AuxiliaryMaterials 响应的 is_aux 忽略建模，不作为公开属性或输出键，原始响应与 fixture 完整保留。专用契约保留该键必须存在且为整数的强校验，不降级。不扩展到其他接口或其他键。见 `tests/auxiliary_materials_contract.py`。 |
| A55 | source.FbaShipments | response.data.*.estimated_arrival_time | source.FbaShipments estimated_arrival_time | 维护者已批准 estimated_arrival_time 不接入，不作为已有日期字段的别名，不作为公开属性或输出键。原始响应与 fixture 完整保留。专用契约保留该键必须存在且为字符串的强校验，不降级。不扩展到其他接口或其他键。见 `tests/support/source_fba_shipments.py`。 |
| A56 | source.FbaInventoryHealth | response.data.list.*.inv_age_0_to_30_days_quantity, response.data.list.*.inv_age_31_to_60_days_quantity, response.data.list.*.inv_age_61_to_90_days_quantity, response.data.list.*.inv_age_91_to_180_days_quantity, response.data.list.*.inv_age_181_to_270_days_quantity, response.data.list.*.inv_age_331_to_365_days_quantity, response.data.list.*.inv_age_365_plus_days_quantity | source.FbaInventoryHealth 库龄数量键 | 维护者已批准这七个原始键不接入，不作为公开属性或输出键，原始响应与 fixture 完整保留。专用契约保留这七个键必须存在，且逐行与对应去掉 _quantity 后缀的已建模旧键取值相等的跨键强校验，不降级。不扩展到其他接口或其他键。见 `tests/support/source_inventory_health.py`。 |
| A57 | source.FbaRemovalShipments | response.data.*.uuid, response.data.*.uuid_num | source.FbaRemovalShipments uuid 与 uuid_num | 维护者已确认旧键 uuid、uuid_num 不接入，不作为公开属性或输出键，当前公开字段 uuid、uuid_seq 读取新的原始键 uuid_new、uuid_num_new。原始响应与 fixture 完整保留。专用契约保留 uuid 必须存在且为字符串、uuid_num 必须存在且为整数的强校验，不降级。不扩展到其他接口或其他键。见 `tests/support/source_fba_removal_shipments.py`。 |

## 附录 B 已知存量待改

| 编号 | 适用方法 | 忽略建模路径 | 边界 | 决定及证据 |
| --- | --- | --- | --- | --- |
| B01 | ads.AdsOperationLogs, ads.DspReports, ads.Portfolios, ads.SbAdGroupReports, ads.SbAdGroups, ads.SbAsinAttributionReports, ads.SbCampaignReports, ads.SbCampaigns, ads.SbCostAllocationReports, ads.SbCreativeReports, ads.SbCreatives, ads.SbKeywordPlacementReports, ads.SbKeywordQueryReports, ads.SbKeywordReports, ads.SbKeywords, ads.SbNegativeKeywords, ads.SbNegativeTargets, ads.SbPlacementReports, ads.SbTargetQueryReports, ads.SbTargetReports, ads.SbTargets, ads.SdAdGroupReports, ads.SdAdGroups, ads.SdCampaignReports, ads.SdCampaigns, ads.SdMatchedTargetReports, ads.SdNegativeTargets, ads.SdProductReports, ads.SdProducts, ads.SdTargetReports, ads.SdTargets, ads.SpAdGroupReports, ads.SpAdGroups, ads.SpCampaignReports, ads.SpCampaigns, ads.SpKeywordQueryReports, ads.SpKeywordReports, ads.SpKeywords, ads.SpNegativeKeywords, ads.SpNegativeTargets, ads.SpPlacementReports, ads.SpProductReports, ads.SpProducts, ads.SpTargetQueryReports, ads.SpTargetReports, ads.SpTargets | — | Ads 响应字段与游标 | ResponseV1Token 的非空分页游标原样保留。不扩展其他接口的正式采样覆盖。 新增返回 `ResponseV1Token`（含子类）的接口时，须同步核对本行适用方法列表。 |
| B02 | fba.Shipments, fba.ShipmentReceiptRecords | — | 存量命名 | 如 Shipment.remark、ShipmentReceiptRecords 的 received_time_local，保留附录 A 的既有契约，重构时逐接口审批迁移。 |

## 附录 C 暂留技术债与官方形态缺口

| 编号 | 适用方法 | 忽略建模路径 | 边界 | 决定及证据 |
| --- | --- | --- | --- | --- |
| C01 | tools.MonitorAsins | — | Tools.MonitorAsins | 真实脱敏样本保留 `category_list=[]`，映射为 `asin_categories`。仅独立离线测试按官方形态验证含必填 `category_name` 的对象列表，不接受字符串列表、空对象或 null，不据此声明真实非空分类覆盖。见 [tests/test_tools_monitor_asins.py](../../tests/test_tools_monitor_asins.py)。 |
| C02 | tools.ProductAlerts, tools.InventoryAlerts | — | Tools.ProductAlerts 与 Tools.InventoryAlerts | 实采全为空页。分别用官方形态 `product_alerts_official.json` 和 `inventory_alerts_official.json` 离线验收 21 和 15 个条目字段，真实非空结构仍未验。两者继承 `PageOffsetAndLength`，不重声明 offset/length，负数拒绝，0 保留，不新增页长上限。可选参数 None 省略。status → show_status，alert_model_ids → model_id_list。商品预警的 sids、search_field、search_value 保持原键。库存预警的 product_types → product_type_list，mode_id_list 不是公开别名。见 [tests/test_tools_product_alerts.py](../../tests/test_tools_product_alerts.py) 和 [tests/test_tools_inventory_alerts.py](../../tests/test_tools_inventory_alerts.py)。 |
| C03 | warehouse.AwdInventory | — | warehouse.AwdInventory | `operator_names`（`asin_principal_list`）已有非空字符串元素样本。补全裸列表注解时暂用 `list[object]` 保持接受域，收窄为 `list[str]` 须另行确认。 |
