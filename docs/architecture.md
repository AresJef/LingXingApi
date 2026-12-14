# 从公开方法追踪一次请求

从 [API 客户端](../src/lingxingapi/api.py) 的板块属性找到公开方法。先确认读者要查询的业务对象，再沿方法查看参数、路由和返回模型。同名方法可能来自不同报表。

| 入口 | 选择条件 | 返回内容 |
| --- | --- | --- |
| [Sales.Orders](../src/lingxingapi/sales/api.py) | 用 start_time、end_time 选时间范围，可用 sids、订单状态和履约渠道筛选 | 销售板块的平台订单列表 |
| [Source.Orders](../src/lingxingapi/source/api.py) | 用单个 sid、start_date、end_date 查源报表。按下单日期查时起日包含、止日不包含 | 亚马逊源订单商品明细 |

两者的时间口径、模型和验证证据独立，不能互换。

## 代码放在哪里

`src/lingxingapi/` 是发行包源码。十个业务板块为广告 `ads`、基础数据 `basic`、亚马逊物流 `fba`、财务 `finance`、商品 `product`、采购 `purchase`、销售 `sales`、源表 `source`、工具 `tools` 和仓库 `warehourse`。
保留 `warehourse/` 的历史拼写，改名会破坏现有导入路径。共享请求和模型基类在 `base/`，通用字段、转换和异常分别在 `fields.py`、`utils.py`、`errors.py`。

1. 板块的 `api.py` 定义公开方法，`route.py` 指定路由。`param.py` 的 Pydantic 模型继承或复用 [Parameter](../src/lingxingapi/base/param.py)，验证参数、转换值，再由 `model_dump_params()` 形成发送数据。查看实际请求才能确认发送键。
2. [BaseAPI](../src/lingxingapi/base/api.py) 共享客户端状态。每次业务发送前，`_request_with_sign` 的回调从同一次状态读取 token，将 app_key、timestamp、业务 Query 和 JSON 合并用于签名，原始 token 以 access_token 加入一次。头名与 Bearer 前缀不参与签名。
3. Query 保留 app_key、timestamp、sign，业务参数仍在原 Query 或 JSON 位置。复制业务头并保留版本头，业务鉴权仅发一个 `Authorization: Bearer <access_token>` 头。禁止 Query 双发或回退。3001022 和 3001025 属参数错误，不触发刷新或重试。获取及续约令牌端点沿用各自协议。
4. `schema.py` 中的响应 Schema 解析返回，处理嵌套记录、别名和计数。对照[共享响应模型](../src/lingxingapi/base/schema.py)查看缺省处理。`model_dump()` 展示公开字段，原始响应还须独立核对缺键、额外键和记录数量。

## 可选 SSH Tunnel

需要 SOCKS 代理时，用 [AsyncSshSocksTunnel](../src/lingxingapi/tunnel.py) 启动 SSH 隧道，启动成功后调用 `create_connector()`，把连接器传给客户端的 `proxy_connector`。使用结束先关闭客户端会话，再停止隧道。连接配置和私钥只留在受保护的本地环境。

## 公开测试与私有证据

`tests/` 用离线传输替身、已脱敏样本和单列的官方或合成样本验证契约。成功空页不能证明筛选生效、默认值或真实非空结构。按[特例台账](../.agents/references/approved-exceptions.md)判断局部例外。
仓库根的私有工具、原始请求响应、采集诊断与凭据不随 Git 或分发包交付。公开测试不依赖这些文件，也不访问领星服务。环境与检查命令见[贡献指南](contributing.md)。
