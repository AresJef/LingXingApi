# 从公开方法追踪一次请求

从 [API 客户端](../src/lingxingapi/api.py) 的板块属性找到公开方法。先确认读者要查询的业务对象，再沿方法查看参数、路由和返回模型。同名方法可能来自不同报表。

| 入口 | 选择条件 | 返回内容 |
| --- | --- | --- |
| [Sales.Orders](../src/lingxingapi/sales/api.py) | 用 start_time、end_time 选时间范围，可用 sids、订单状态和履约渠道筛选 | 销售板块的平台订单列表 |
| [Source.Orders](../src/lingxingapi/source/api.py) | 用单个 sid、start_date、end_date 查源报表。按下单日期查时起日包含、止日不包含 | 亚马逊源订单商品明细 |

## v3.0.0 的客户端与传输层

平台约束以 [AGENTS.md](../AGENTS.md) 的 3 条 SDK 不变式为准。

`src/lingxingapi/` 下的十个业务板块是广告 `ads`、基础数据 `basic`、亚马逊物流 `fba`、财务 `finance`、商品 `product`、采购 `purchase`、销售 `sales`、源表 `source`、工具 `tools` 和仓库 `warehouse`。

顶层 `API` 通过组合持有各板块，独占客户端生命周期。每个客户端只创建一个 [`_Transport`](../src/lingxingapi/base/api.py)，由它独占 `_ClientState`、`_Credentials`、不可变的 `RetryConfig` 和会话配置。`API` 和板块基类 `BaseAPI` 都用只读属性 `_state` 委托访问同一状态。除状态访问外，`BaseAPI` 只转交 `_request_with_sign` 并提供静态方法 `_validate_params`。退出顶层上下文或调用 `API.close()` 后，已取得的板块也无法继续发送请求。

## 从入参到返回值

1. 板块 `api.py` 的方法通过 `_validate_params` 校验 `param.py` 的 [Parameter](../src/lingxingapi/base/param.py) 模型。模型复用 [fields.py](../src/lingxingapi/fields.py) 中的列表、日期等声明式参数原语，由 `model_dump_params()` 生成发送数据。核对实际 Query、JSON 和版本头才能确认传输内容。
2. 板块 `route.py` 用不可变的 [Route(str)](../src/lingxingapi/base/route.py) 声明策略。默认按 Fail-Closed 处理，`readonly` 和 `allow_code1` 默认关闭，`business_error_codes` 默认为空集。普通字符串不继承策略，共享层无需反向导入板块。
3. 每次发送前，传输层用当次令牌、时间戳、应用标识和业务参数计算签名。只读路由按限流、服务端错误和网络错误分别计次，鉴权重发另计。[utils.py](../src/lingxingapi/utils.py) 只提供 `md5_encrypt`、`generate_sign`、`now_ts`、`DEFAULT_DATE`、`parse_datetime`。
4. 无状态函数 `parse_response_data(url, res_data, extract_data=False)` 解析响应字节，按路由策略判断返回码，按需提取 `data`。接受成功码 1 还要求 `success` 为真。异常类型见 [errors.py](../src/lingxingapi/errors.py)。
5. 板块 `schema.py` 复用响应原语和[共享响应模型](../src/lingxingapi/base/schema.py)。v3.0.0 由 `BaseResponse.message` 统一用 `AliasChoices("message", "msg")` 接受两种输入键。`FlattenDataMixin` 在校验前复制外层映射，按配置提取嵌套列表并决定是否提升总数，不改写原始输入。核对 `model_dump()` 时另查原始记录的缺键、额外键和数量。

## 可选 SSH 隧道

需要 SOCKS 代理时，用 [AsyncSshSocksTunnel](../src/lingxingapi/tunnel.py) 启动 SSH 隧道，启动成功后调用 `create_connector()`，把连接器传给客户端的 `proxy_connector`。使用结束先关闭客户端会话，再停止隧道。默认启用 `verify_host_key=True`，已知主机文件不可用时停止连接。默认健康检查只用 HTTPS，且 `allow_redirects=False`。自定义地址请同样选用 HTTPS。连接配置和私钥只留在受保护的本地环境。

## 公开测试与私有证据

`tests/` 用离线传输替身、已脱敏样本和单列的官方或合成样本验证契约。[特例台账](../.agents/references/approved-exceptions.md)中“不改共享 base、局部兼容 `msg`”是 v2 的历史决定，v3.0.0 统一读取消息后，原始样本和证据键仍按各接口既有契约核验，不扩大特例范围。`RenameSellers` 专用契约已迁至 [tests/basic_contract.py](../tests/basic_contract.py)。

仓库根的私有工具、原始请求响应、采集诊断与凭据不随 Git 或分发包交付。公开测试不依赖这些文件，也不访问领星服务。环境与检查命令见[贡献指南](contributing.md)。
