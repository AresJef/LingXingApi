# LingXingApi

LingXingApi 是领星 ERP 的异步 Python 客户端。你可以按业务板块查询店铺、订单、广告和库存等数据，用返回模型的 `model_dump()` 查看结果。

## 安装

需要 Python 3.13 或更高版本。以下命令分别从 PyPI 和 GitHub 安装，任选一种。

```bash
python -m pip install lingxingapi
python -m pip install git+https://github.com/AresJef/LingXingApi.git
```

## 查询店铺

将示例中的两个占位值替换为从安全配置读取的应用凭据，切勿把真实密钥写进源码。示例会向领星发起真实查询。异步上下文退出时会自动关闭客户端。

```python
import asyncio

from lingxingapi import API


async def main() -> None:
    app_id = "your_app_id"
    app_secret = "your_app_secret"
    async with API(app_id, app_secret) as client:
        sellers = await client.basic.Sellers()
        print(sellers.model_dump())


if __name__ == "__main__":
    asyncio.run(main())
```

### 配置只读请求重试

默认的 `RetryConfig()` 不自动重试业务请求。限流、超时、连接错误、服务内部错误、其他 HTTP 错误、响应解析错误和未知错误分别计次，未指定的分类使用 `fallback`，默认重试次数均为 0。`Route(readonly=False)` 的写入和动作路由始终禁止自动业务重试，鉴权重发另计。

交互查询可传入 `retry=RetryConfig.recommended()`，采用有限次重试。长期后台任务可用 `retry=RetryConfig.persistent()`，遇到限流、超时、连接错误或服务内部错误时会无限重试。

如需只对限流重试，可在上例的 `main()` 中替换创建客户端和查询的部分。下例最多重试 3 次，等待上限从 2 秒逐次翻倍，封顶 8 秒。`jitter=True` 让实际等待时间在当次上限的一半到上限之间随机取值。

```python
from lingxingapi import RetryConfig, RetryRule

retry = RetryConfig(
    rate_limit=RetryRule(
        max_retries=3,
        wait_seconds=2.0,
        backoff_factor=2.0,
        max_wait_seconds=8.0,
        jitter=True,
    )
)
async with API(app_id, app_secret, retry=retry) as client:
    sellers = await client.basic.Sellers()
    print(sellers.model_dump())
```

### 通过 SSH 隧道连接（可选）

准备好 `AsyncSshSocksTunnelConfig` 实例 `config` 和已知主机文件。在异步函数中先启动隧道，再创建客户端。退出时会先关闭客户端，再停止隧道。

```python
from lingxingapi import AsyncSshSocksTunnel

async with AsyncSshSocksTunnel(config) as tunnel:
    async with API(app_id, app_secret, proxy_connector=tunnel.create_connector()) as client:
        sellers = await client.basic.Sellers()
        print(sellers.model_dump())
```

## 使用指南

### 用参数筛选领星数据

各方法的 `Examples` 包含可复制的 SDK 调用，以及返回结构示例。在 Python 中也可以用 `help(client.purchase.PurchasePlans)` 查看。调用前把示例中的店铺、账号、编号和日期换成自己的数据。

| 要查什么 | 看哪个方法的示例 |
| --- | --- |
| 本地 SKU 与更新时间、产品分类 | [商品](src/lingxingapi/product/api.py)：`Products`、`ProductCategories` |
| 采购方主体、采购计划状态 | [采购](src/lingxingapi/purchase/api.py)：`Purchasers`、`PurchasePlans` |
| 入库计划、货件、箱子和入库记录 | [FBA](src/lingxingapi/fba/api.py)：`StaPlans`、`Shipments`、`ShipmentDetails`、`ShipmentBoxes`、`ShipmentReceiptRecords` |
| 按别名查发货地址 | [FBA](src/lingxingapi/fba/api.py)：`ShipFromAddresses` |
| 按修改时间同步交易、按编号查账单或发票 | [财务](src/lingxingapi/finance/api.py)：`Transactions`、`Settlements`、`AdsInvoices` |
| FBA 结算、库存状况、应收到账状态 | [财务](src/lingxingapi/finance/api.py)：`ShipmentSettlements`、`LedgerDetail`、`Receivables` |
| 按店铺、子 ASIN、父 ASIN、卖家 SKU、本地 SKU 查利润 | [财务](src/lingxingapi/finance/api.py)：`IncomeStatementSellers`、`IncomeStatementAsins`、`IncomeStatementParentAsins`、`IncomeStatementMskus`、`IncomeStatementLskus` |
| 按活动查 SP 否定投放、按类型查 SB 投放 | [广告](src/lingxingapi/ads/api.py)：`SpNegativeKeywords`、`SpNegativeTargets`、`SbKeywords`、`SbTargets` |
| 广告续页 | [用游标读取下一页广告数据](#用游标读取下一页广告数据) |

### 用游标读取下一页广告数据

先按广告账号和筛选条件取第一页。下一页沿用同一组条件，把上一页的 `next_token` 原样传回同一个接口，不再传 `offset`。没有非空游标时停止；不要自己构造游标，也不要拿另一个查询的游标来用。

下面用广告组合查询演示前两页。把 `profile_id` 换成 `AdProfiles` 返回的广告账号 ID。

```python
filters = {"profile_id": 90000000000009, "state": "enabled", "length": 2}
first_page = await client.ads.Portfolios(**filters, offset=0)
if first_page.next_token:
    second_page = await client.ads.Portfolios(
        **filters,
        next_token=first_page.next_token,
    )
    print(second_page.model_dump())
```

其他支持游标且在参数说明中注明「按游标定位」的广告列表和报表，也可以用同样的方法续页。

`AdsOperationLogs` 单独处理：SDK 允许同时传入 `next_token` 和 `offset`，两者都会发送。不要把其他广告接口的「游标优先」当作操作日志的服务端规则。

## v3.0.0 迁移说明

1. 将导入路径 `lingxingapi.warehourse` 改为 `lingxingapi.warehouse`，通过 `client.warehouse` 访问仓库板块。
2. 将导入和异常捕获中的 `errors.ReponseError` 改为 `errors.ResponseError`。代理协议或认证被拒时捕获新增的 `ApiProxyError`。`errors.py` 不再重导出第三方异常。如需使用，请从 `aiohttp` 导入 `ClientPayloadError`、`ClientConnectionError`，从 `aiohttp_socks` 导入 `ProxyConnectionError`、`ProxyTimeoutError`。

   构造 `BaseApiError` 时，`message` 之后的 `url`、`err_code`、`data` 只能按关键字传入。四个同名属性均只读，每次读取 `BaseApiError.data` 都会得到脱敏快照的深拷贝。快照仅将忽略大小写后精确匹配认证凭据键的值替换为 `***`，保留其他业务数据供排障。只有异常文本中的数据展示会截断。业务数据仍可能需要保密，请勿将异常原文或 `data` 整段写入公开日志。OAuth 令牌端点异常不附带令牌响应原文。

3. `API` 只接受六个参数。只有 `app_id` 和 `app_secret` 可以按位置传入，`timeout`、`retry`、`max_tcp_connections`、`proxy_connector` 必须按关键字传入。旧的 12 个 `ignore_*` 参数已删除。改用不可变的 `RetryConfig` 和 `RetryRule`，分别配置七类业务错误、兜底规则 `fallback` 和鉴权规则 `auth`，也可选用 `recommended()` 或 `persistent()` 预设。业务规则支持 `max_retries=-1` 无限重试，此时 `wait_seconds` 必须为正，启用指数退避时还须指定 `max_wait_seconds`。
4. 鉴权重发由 `auth`（`RetryRule`）控制。令牌过期（`2001003`）、令牌失效（`2001005`，如多个服务共享账号导致旧令牌失效）触发令牌更新，签名过期（`2001007`）触发重签。三者共享重发额度，默认最多 2 次，上限 10 次，写接口也适用。

   写入必须单发时，创建客户端请传入 `retry=RetryConfig(auth=RetryRule(max_retries=0))`。无缓存令牌时，首次业务发送前仍需请求 OAuth 令牌。当前写路由全部使用 `POST`，不受 `aiohttp` 在本 SDK 的只读 `GET` 请求遇到 keep-alive 断连时可能执行的内部重发影响。

5. 子板块不再暴露 `close()`、`__aenter__`、`__aexit__`、`_AccessToken` 或内部凭据。统一由顶层客户端管理会话。执行 `await client.close()` 后无法重新打开，需要继续调用时请新建 `API` 实例。
6. `AsyncSshSocksTunnelConfig` 默认启用 `verify_host_key=True`。请提前配置已知主机文件，文件缺失或主机密钥校验失败时连接会中止。默认健康检查地址全部使用 HTTPS，检查时禁止跳转。自定义地址也请使用 HTTPS。
7. 自定义接入代码请将 `BaseAPI._handle_response_data` 改为调用 `lingxingapi.base.api` 的无状态函数 `parse_response_data(url, res_data, extract_data=False)`，传入响应字节。`utils.py` 已移除未使用的函数和外网 TCP 探活逻辑，请清理相关引用。
8. 最低支持的 Python 版本提升至 3.13。运行时依赖显式加入 `multidict`，移除对 `numpy` 和 `typing-extensions` 的直接依赖。如果应用本身使用后两者，请在应用中自行声明。
9. 本次收紧的非状态位整数参数仅限标量，包括分页参数（`offset`、`length`、`page`）、标量 `sid` 和部分业务 ID、数量字段。这些字段不再接受 `True` 或 `False`。合法整数和数字字符串的转换规则不变。以 0/1 表示的开关和枚举位仍兼容布尔值，例如 `finance.Receivables` 的对账和到账状态。

   使用 `list[int]` 或 `list[NonNegativeInt]` 校验的列表和可变参数仍会将 `True` 和 `False` 分别转为 `1` 和 `0`。请在调用前排除布尔值。受影响的参数包括 `sales.RemoveListingGlobalTag(*tag_id)`、写接口 `purchase.CreatePurchasePlan` 明细中的 `responsible_staff_ids`、`tools.ProductAlerts` 的 `sids` 和 `alert_model_ids`，以及 `tools.InventoryAlerts` 的 `alert_model_ids` 和 `product_types`。

   写接口及其他业务数值参数（`NonNegativeFloat`、`FiniteNumber`、`FiniteNumberOrStr`）拒绝布尔值、`NaN`、正负无穷大及表示这些非有限数的字符串。原先允许负数或字符串数值的字段仍支持相应用法。

10. `ads` 响应模型中，15 处字符串字段的默认值从 `None` 改为 `""`，10 处可空列表字段改用 `ListOrNone2Empty[...]`，默认返回 `[]`，收到 `null` 也返回 `[]`。请相应调整原有的 `is None` 判断。`video_creatives` 的每个元素须为 `dict[str, object]`。
11. 使用 `FlattenDataMixin` 的响应若缺少 `data`、`data` 不是映射或缺少指定的展平键，SDK 会清理引用原始数据的局部变量后抛出 `ResponseDataError`。其 `data` 沿用第 2 条的快照规则，仅遮蔽认证凭据键对应的值。当 `data` 为 `{"list": null}`（展平键为 `list`）或展平键对应单个对象时，`FlattenDataMixin` 仍会提取该值，交给具体响应模型校验。是否接受单个对象、是否将 `null` 转为空列表以及是否接受空列表，均取决于该模型的定义。`sales.Listing.b2b_discounts`、`purchase.Supplier.purchase_staff_ids` 以及 `warehouse` 的 `SellerInventoryItem` 和 `SellerInventoryBinItem` 不再静默忽略误传的 `False`、`0` 或其他非法类型。

    `sales` 的 `EditListingPrice.failure_detail` 和五个促销响应（`PromotionCoupons`、`PromotionDeals`、`PromotionActivities`、`PromotionDiscounts`、`PromotionOnListings`）的列表字段统一使用 `ListOrNone2Empty[...]`。传入 `{}`、`""` 或 `0` 会抛出 Pydantic `ValidationError`。`failure_detail` 的元素校验遵循外层 `strict=True`，错误路径包含列表索引，例如 `("failure_detail", 0, "sid")`。

12. 财务利润表模型 `IncomeStatementAsin`、`IncomeStatementMsku` 和 `IncomeStatementLsku` 的逗号分隔字段仍将 `null` 和空字符串转为 `[]`。收到除 `null` 外的非字符串输入时，请改为捕获 Pydantic `ValidationError`，原先的 `AttributeError` 不再抛出。
13. 以下六个参数类不再继承原父类。字段顺序、必填字段、校验行为和发送报文保持一致。原先针对父类的 `issubclass` 和 `isinstance` 判断将返回 `False`，请改用具体参数类判断。

    | 板块 | 参数类 | 原父类 |
    | --- | --- | --- |
    | `source` | `FbaRemovalOrders`、`FbaRemovalShipments` | `Orders` |
    | `product` | `EditLocalProductSupplierQuote` | `EditProductSupplierQuote` |
    | `finance` | `LedgerSummary` | `LedgerDetail` |
    | `fba` | `ShipmentDetails`、`ShipmentBoxes` | `StaID` |

    `fba.ShipmentTransports` 仍继承 `StaID`。

14. `lingxingapi` 全包已通过 `mypy` 静态类型检查。源码分发包（sdist）和 `py3-none-any` wheel 均在包根提供 PEP 561 `py.typed` 标记。部分公开接口的字典参数已采用只读容器注解，支持预先声明的变量，涉及 `product`、`sales` 等板块的写接口和 `sales` 的部分 `*args` 查询方法。

    - 单项字典和 `*args` 中的每个字典使用 `Mapping[str, object]`，可传入 `dict`。对于 `*args` 签名，请逐项传入或用 `*items` 解包列表，不能把整个列表作为一项传入。
    - 双层嵌套字典使用 `Mapping[str, Mapping[str, object]]`，可传入 `dict[str, dict[...]]`。
    - 已采用只读序列注解的纯字典批量参数使用 `Sequence[Mapping[str, object]]`，可传入 `list[dict[...]]`。

    以下六个写接口参数仍使用 `list`。由于 `list` 不协变，元素类型为子类型的列表不能直接替代指定类型的列表，请按方法签名声明变量。

    - `product.EditProduct` 的 `spu_attributes`、`product.EditSpuProduct` 的 `auxiliary_materials` 和 `attr_skcs` 均为 `list[dict[str, object]] | None`。
    - `purchase.EditSupplier` 的 `payment_accounts`、`purchase.CreatePurchasePlan` 的 `items` 和 `custom_fields` 使用 `list[dict[str, object] | <Model>]`，其中 `<Model>` 为各参数对应的模型。`payment_accounts` 和 `custom_fields` 也接受 `None`。

    运行时能否接受空序列取决于校验方式。

    - 经批量校验器处理的参数拒绝空和非空的 `bytes`、`bytearray`、`memoryview`、`range` 和 `array`。其中，支持单个或多个字典的参数也拒绝字符串，例如 `product.EditProduct` 的 `combo_items`、`product_images`、`supplier_quotes` 和 `product.EditSpuProduct` 的 `items`。`product.EditProductGlobalAttribute` 的 `attr_values` 仍接受单个字符串或字符串与字典混合的序列。`product.EditProductBrands` 和 `product.EditProductCategories` 仍可逐项传入字符串或字典。这三个方法将每个字符串视为一项，不按字符拆分。
    - `product.EditProduct` 的 `additional_box_specs`、`auxiliary_materials`、`custom_fields` 和上述六个保留 `list` 签名的参数直接由 Pydantic 按 `list[Model]` 校验。它们拒绝空和非空的字符串、`bytes`、`bytearray`，也拒绝非空的 `memoryview`、`range` 和 `array`。请勿误传 `memoryview(b"")`、`range(0)` 或 `array("B")` 等空序列，SDK 会将它们作为空列表 `[]` 提交。

15. 以下响应模型的属性名和序列化输出键已更名。请同步更新属性访问和字典取值。接口原始响应键、类型和返回值保持不变。

    | 响应模型 | 旧字段 | 新字段 |
    | --- | --- | --- |
    | `fba.Shipment` | `remark` | `note` |
    | `fba.ShipmentReceiptRecord` | `received_time_local` | `received_time_loc` |
    | `finance.Transaction` | `create_time_cnt` | `create_time_cn` |
    | `finance.Transaction` | `update_time_cnt` | `update_time_cn` |
    | `finance.ShipmentSettlement` | `update_time_cnt` | `update_time_cn` |
    | `source.FbaReturnOrder` | `update_time_cnt` | `update_time_cn` |
    | `tools.ProductAlert` | `skus` | `items` |
    | `warehouse.WarehouseBin` | `skus` | `items` |
    | `fba.PlacementOptionExpirationOffsetRules` | `fixed_offset` | `is_fixed_offset` |
    | `ads.Portfolio` | `in_budget` | `is_in_budget` |
    | `ads.SpCampaign` | `premium_bid_adjustment` | `has_premium_bid_adjustment` |
    | `ads.SbCampaign` | `bid_optimization` | `is_bid_optimization_enabled` |
    | `ads.SbCreativeConfig` | `consent_to_translate` | `has_translation_consent` |
    | `product.AuxiliaryQuote` | `can_view_purchase_cost` | `has_purchase_cost_permission` |
    | `source.FbaInventoryItem` | `mfn_listing_exists` | `has_mfn_listing` |
    | `source.FbaInventoryItem` | `afn_listing_exists` | `has_afn_listing` |

## 开发与测试

在仓库根目录激活独立虚拟环境后执行以下命令。测试使用脱敏或合成样本，无需领星凭据，也不会调用领星服务。完整流程见[贡献指南](docs/contributing.md)。

```bash
python -m pip install -e '.[test]'
ruff check src tests scripts
python -m mypy --config-file pyproject.toml
python -m pytest
python -B scripts/check_project_rules.py
```

## 致谢

感谢以下开源项目为本库提供支持。

- 网络与代理依赖 `aiohttp`、`aiohttp-socks`、`asyncssh` 和 `multidict`。
- 数据处理、加密与校验依赖 `orjson`、`pycryptodome`、`pydantic` 和 `rsTimes>=1.1.1`（导入名为 `rstimes`）。
