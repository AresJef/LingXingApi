## An async API client for LingXing (领星) ERP

Created to be used in a project, this package is published to github for ease of management and installation across different modules.

## Development

安装测试依赖后，从仓库根目录运行：

```bash
python -m pip install -e '.[test]'
python -m pytest
```

测试使用仓库中的脱敏或合成样本，不需要领星凭证，也不会调用领星接口。

## Installation

Install from `PyPi`

```bash
pip install lingxingapi
```

Install from `github`

```bash
pip install git+https://github.com/AresJef/LingXingApi.git
```

## Requirements

- Python 3.12 or higher.

## Example

```python
from lingxingapi import API

# Context Manager
async def test(self, app_id: str, app_secret: str) -> None:
    async with API(app_id, app_secret) as api:
        sellers = await api.basic.Sellers()

# Close Manually
async def test(self, app_id: str, app_secret: str) -> None:
    api = API(app_id, app_secret)
    sellers = await api.basic.Sellers()
    await api.close()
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

## Acknowledgements

LingXingApi is based on several open-source repositories.

- [aiohttp](https://github.com/aio-libs/aiohttp)
- [`rsTimes>=1.1.1`](https://github.com/AresJef/rsTimes) (imported as `rstimes`)
- [numpy](https://github.com/numpy/numpy)
- [orjson](https://github.com/ijl/orjson)
- [pydantic](https://github.com/pydantic/pydantic)
