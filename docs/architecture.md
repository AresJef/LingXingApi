# 从公开方法追踪一次请求

从 [API 客户端](../src/lingxingapi/api.py) 的板块属性找到公开方法。先确认读者要查询的业务对象，再沿方法查看参数、路由和返回模型。同名方法可能来自不同报表。

| 入口 | 选择条件 | 返回内容 |
| --- | --- | --- |
| [Sales.Orders](../src/lingxingapi/sales/api.py) | 用 start_time、end_time 选时间范围，可用 sids、订单状态和履约渠道筛选 | 销售板块的平台订单列表 |
| [Source.Orders](../src/lingxingapi/source/api.py) | 用单个 sid、start_date、end_date 查源报表。按下单日期查时起日包含、止日不包含 | 亚马逊源订单商品明细 |

## v3.0.0 的客户端与传输层

平台约束以 [AGENTS.md](../AGENTS.md) 的 3 条 SDK 不变式为准。

新增板块在[顶层 api.py](../src/lingxingapi/api.py) 的只读注册表 `API_MODULES` 登记板块名和 API 类。在同一文件中显式构造板块实例并提供同名强类型只读属性，重复访问返回同一实例。

顶层 `API` 通过组合持有各板块，独占客户端生命周期。每个客户端只创建一个 [`_Transport`](../src/lingxingapi/base/api.py)，由它独占 `_ClientState`、`_Credentials` 和会话配置，并持有不可变的 `RetryConfig`。`API` 和板块基类 `BaseAPI` 都用只读属性 `_state` 委托访问同一状态。除状态访问外，`BaseAPI` 只转交 `_request_with_sign` 并提供静态方法 `_validate_params`。

`_ClientState` 随事件循环维护会话、令牌锁和关闭事件。`API.close()` 拒绝跨活动事件循环调用，在所属循环中会立即唤醒等待退避结束的请求。退出顶层上下文或调用 `API.close()` 后，已取得的板块也无法继续发送请求。

## 板块职责与请求链路

板块的 `__init__.py` 标识 Python 包，`api.py` 定义板块 API 类、公开方法与调用说明。例如，顶层客户端用 `from lingxingapi.sales.api import SalesAPI` 导入销售板块类。其余三个文件分别定义入参、路由和响应。

1. 板块 `api.py` 的方法通过 `_validate_params` 校验 `param.py` 的 [Parameter](../src/lingxingapi/base/param.py) 模型。模型复用 [fields.py](../src/lingxingapi/fields.py) 中的列表、日期等声明式参数原语，由 `model_dump_params()` 生成发送数据。核对实际 Query、JSON 和版本头才能确认传输内容。
2. 板块 `route.py` 用不可变的 [Route(str)](../src/lingxingapi/base/route.py) 声明策略。默认按 Fail-Closed 处理，`readonly` 和 `allow_code1` 默认关闭，`business_error_codes` 默认为空集。普通字符串不继承策略，共享层无需反向导入板块。
3. 首次调用没有缓存令牌时，`_UpdateToken` 先获取 OAuth 令牌。令牌请求在 `token_lock` 内仅对限流、超时、连接错误和服务内部错误按配置重试，每类最多 3 次，每次发送都重建 `FormData`。每次业务发送前，传输层用当次令牌、时间戳、应用标识和业务参数计算签名。[utils.py](../src/lingxingapi/utils.py) 只提供 `md5_encrypt`、`generate_sign`、`now_ts`、`DEFAULT_DATE`、`parse_datetime`。
4. 无状态函数 `parse_response_data(url, res_data, extract_data=False)` 解析响应字节，按路由策略判断返回码，按需提取 `data`。接受成功码 1 还要求 `success is True`。

   - **业务重试**。只读路由按 `rate_limit`、`timeout`、`connection`、`server_error`、`http_error`、`response_error`、`unknown_error` 分别计次。未指定的分类使用 `fallback`，默认均重试 0 次，可启用指数退避和抖动。写入、动作路由和普通 `str` 路径禁止自动业务重试。当前写路由均为 `POST`，`aiohttp` 默认的 keep-alive 断连内部重发在本 SDK 中只涉及只读 `GET`。
   - **鉴权重发**。令牌过期（`2001003`）、令牌失效（`2001005`）触发令牌更新，签名过期（`2001007`）触发重签。三者共享 `auth` 额度，默认最多重发 2 次，写请求也适用。业务单发须传 `retry=RetryConfig(auth=RetryRule(max_retries=0))`。`3001022` 和 `3001025` 是参数错误，不刷新、不重试。
   - **异常**。HTTP 408 归入 `ApiTimeoutError`，代理协议或认证失败的 `aiohttp_socks.ProxyError` 映射为不重试的 `ApiProxyError`。[errors.py](../src/lingxingapi/errors.py) 不再重导出第三方异常。`BaseApiError` 提供 `message`、`url`、`err_code`、`data` 四个只读属性。业务错误码保留整数或字符串原值，令牌端点的错误码统一为整数。每次读取 `data` 都返回脱敏快照的深拷贝。

5. 板块 `schema.py` 复用响应原语和[共享响应模型](../src/lingxingapi/base/schema.py)。v3.0.0 由 `BaseResponse.message` 读取 `message` 或 `msg`。`FlattenDataMixin` 在校验前复制外层映射，按配置提取嵌套列表并决定是否提升总数，不改写原始输入。核对 `model_dump()` 时另查原始记录的缺键、额外键和数量。

## 可选 SSH 隧道

需要 SOCKS 代理时，用 [AsyncSshSocksTunnel](../src/lingxingapi/tunnel.py) 启动 SSH 隧道，启动成功后调用 `create_connector()`，把连接器传给客户端的 `proxy_connector`。使用结束先关闭客户端会话，再停止隧道。默认启用 `verify_host_key=True`，已知主机文件不可用时停止连接。

默认健康检查全部使用 HTTPS，所有探针均禁止跳转。自定义地址仍兼容 HTTP，明文传输可能泄露探测内容或使结果被篡改，**强烈建议使用 HTTPS**。

## 公开测试与私有证据

`tests/` 用离线传输替身、已脱敏样本和单列的官方或合成样本验证契约。接口差异按[特例台账](../.agents/references/approved-exceptions.md)逐项核验。

公开测试不访问领星服务，也不依赖私有工具、原始请求响应、采集诊断或凭据。环境与检查命令见[贡献指南](contributing.md)。
